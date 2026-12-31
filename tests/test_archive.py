"""Exercise only disposable fixtures, never the user's personal archive."""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from datetime import datetime
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

from scripts import archive, blog, demo, encryption, paths, public, serve, setup_env
from scripts.paths import ROOT, SECTIONS, hugo, safe_path, settings
from scripts.public import SAMPLES, SAMPLE_TAGS, app_files, checked_files
from scripts.setup_env import asset_name


class AppTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "Example Archive"
        for file in checked_files(app_files()):
            destination = self.root / file.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(file, destination)
        self.vault = self.root / "vault"
        self.cache = self.root / ".local"
        self.defaults = json.loads((self.root / "config.example.json").read_text(encoding="utf-8"))

    def make(self, *args, success=True, **overrides):
        env = dict(demo.build_environment(), HUGO=hugo(), GIT_ALLOW_PROTOCOL="file",
                   BASE_URL="https://example.org/LifeArchive/", GOPROXY="off")
        # Run the public entry point without inheriting the parent Make invocation.
        for name in ("MAKEFLAGS", "MFLAGS", "MAKEOVERRIDES", "PORT", "ENTRY", "FILE"):
            env.pop(name, None)
        env.update(overrides)
        result = subprocess.run(["make", *args], cwd=self.root, env=env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def test_platforms_and_paths(self):
        self.assertEqual(asset_name("Windows", "AMD64"), "windows-amd64.zip")
        self.assertEqual(asset_name("Darwin", "arm64"), "darwin-universal.pkg")
        self.assertEqual(asset_name("Linux", "aarch64"), "linux-arm64.tar.gz")
        for path in ["../outside", "/outside", "content/C:/bad", "inbox/..\\outside", "evidence/CON"]:
            with self.assertRaises(SystemExit):
                safe_path(path)
        self.assertIn("Unsupported file path", self.make("new", "ENTRY=life/con", success=False).stderr)

    def test_make_rejects_unexpected_options_before_running(self):
        for target, option in (("fmt", "FIEL=one.md"), ("fmt", "name=README.md"), ("fmt", "ENTRY=life/example"),
                               ("dev", "PROT=4321"), ("export", "PORT=4321"), ("check", "FILE=one.md")):
            with self.subTest(target=target, option=option):
                result = self.make("-n", target, option, success=False)
                self.assertIn(f"Unknown option for 'make {target}'", result.stderr)
                self.assertIn(option.split("=")[0], result.stderr)
        result = self.make("-n", "fmt", "README.md", success=False)
        self.assertIn("Unknown command", result.stderr)
        result = self.make("fmt", "FILE=", success=False)
        self.assertIn("FILE must name", result.stderr)
        self.assertFalse(self.cache.exists())

    def test_make_checks_the_port_before_launch(self):
        for target in ("start", "dev", "notes", "offline", "demo"):
            for value in ("", "65536"):
                with self.subTest(target=target, port=value):
                    result = self.make(target, f"PORT={value}", HUGO="unused-hugo", success=False)
                    self.assertIn("Use a decimal port from 1 to 65535", result.stderr)
                    self.assertFalse(self.vault.exists())
                    self.assertFalse(self.cache.exists())

    def test_incomplete_tool_install_retries_venv_before_pip(self):
        folder = self.cache / "markdown"
        python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        python.parent.mkdir(parents=True)
        python.touch()
        with patch.object(setup_env, "CACHE", self.cache), patch.object(subprocess, "run") as run:
            for _ in range(2):
                self.assertEqual(setup_env.tool_python("markdown", "requirements-dev.txt"), python)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args_list[0].args[0][1:], ["-m", "venv", folder])
            self.assertEqual(run.call_args_list[1].args[0][:4], [python, "-m", "pip", "install"])

    @unittest.skipUnless((ROOT / ".git").exists() and shutil.which("git"), "Requires a Git checkout")
    def test_repository_contains_only_public_files(self):
        def git_paths(*args):
            output = subprocess.check_output(["git", *args, "-z"], cwd=ROOT, encoding="utf-8")
            return set(output.split("\0")) - {""}

        approved = {path.relative_to(ROOT).as_posix() for path in checked_files(app_files())}
        # ls-files also lists tracked files that were removed from the working tree.
        files = git_paths("ls-files", "--cached", "--others", "--exclude-standard")
        self.assertEqual({name for name in files if os.path.lexists(ROOT / name)}, approved)
        # A staged addition can still be committed after its working copy is removed.
        staged = git_paths("diff", "--cached", "--name-only", "--diff-filter=d")
        self.assertEqual(staged - approved, set())

    def test_demo_refreshes_only_approved_markdown(self):
        site = self.cache / "preview"
        guide = Path("demo/content/guide/index.zh.md")
        draft = guide.with_name("draft.md")
        with patch.object(public, "ROOT", self.root), patch.object(demo, "ROOT", self.root):
            demo.sync_inputs(site)
            (self.root / guide).write_bytes(b"Updated instructions")
            (self.root / draft).write_bytes(b"Private draft")
            demo.sync_inputs(site, markdown_only=True)
            self.assertEqual((site / guide).read_bytes(), b"Updated instructions")
            self.assertFalse((site / draft).exists())
            (self.root / guide).unlink()
            demo.sync_inputs(site, markdown_only=True)
            self.assertFalse((site / guide).exists())

    def test_configuration_guides(self):
        self.vault.mkdir()
        config = self.vault / "config.json"
        for lang in ("zh", "en"):
            guide = self.root / f"demo/content/configuration/index.{lang}.md"
            examples = re.findall(r"```json\n(.*?)\n```", guide.read_text(encoding="utf-8"), re.S)
            defaults, source = map(json.loads, examples)
            self.assertEqual(defaults, self.defaults)
            defaults["blog"] = source
            config.write_text(json.dumps(defaults), encoding="utf-8")
            self.assertEqual(settings(self.vault), defaults)
        defaults["blog"]["repository"] = "https://example.org"
        config.write_text(json.dumps(defaults), encoding="utf-8")
        self.assertIn("GitHub HTTPS", self.make("setup", success=False).stderr)
        self.assertEqual(settings(self.vault, check_blog=False), defaults)
        config.write_text("{", encoding="utf-8")
        self.assertIn("Invalid vault/config.json", self.make("setup", success=False).stderr)

    def test_preview_overrides_port_and_language(self):
        self.defaults.update(name="My journal", languages=["en"])
        with patch.object(serve, "write_config", return_value="preview.yaml") as write, \
                patch.object(serve.subprocess, "run") as run:
            serve.serve("notes", self.defaults, 4321)
        config = write.call_args.args[1]
        self.assertIn("ws://127.0.0.1:4321", config)
        self.assertIn('title: "My journal"', config)
        self.assertIn("defaultContentLanguage: en", config)
        self.assertIn('disableLanguages: ["zh"]', config)
        self.assertIn("http://127.0.0.1:4321/", run.call_args.args[0])
        self.assertEqual(self.defaults["server"]["port"], 1313)

    def test_private_round_trip(self):
        vault = self.root / "vault"
        for directory in ("content/projects/example", "inbox", "evidence"):
            folder = vault / directory
            folder.mkdir(parents=True)
            (folder / "entry.md").write_text("private fixture", encoding="utf-8")
        for name in ("record.tmp", "draft~", ".env.example"):
            (vault / "evidence" / name).write_bytes(b"original attachment")
        self.make("export")
        backup = next((self.root / "dist").glob("*export*.zip")).rename(self.root / "notes $1.zip")
        (self.root / "notes .zip").write_bytes(b"wrong file")
        self.make("import", f"FILE={backup}", success=False)
        vault.rename(self.root / "original")
        result = self.make("import", FILE=str(backup), success=False)
        self.assertIn("Specify a backup", result.stderr)
        vault.mkdir()
        shutil.copy(self.root / "config.example.json", vault / "config.json")
        self.make("import", f"FILE={backup}")
        for original in (self.root / "original").rglob("*"):
            if original.is_file():
                self.assertEqual(original.read_bytes(), (vault / original.relative_to(self.root / "original")).read_bytes())
        vault.rename(self.root / "restored")
        with zipfile.ZipFile(backup, "a") as z:
            z.writestr("vault/config.json.bak", b"ignored")
        with zipfile.ZipFile(backup) as z, zipfile.ZipFile(self.root / "damaged.zip", "w") as copy:
            for name in z.namelist():
                copy.writestr(name, b"changed" if name.endswith("entry.md") else z.read(name))
        self.make("import", "FILE=damaged.zip", success=False)
        self.assertFalse(vault.exists())

    def test_concurrent_export_cannot_replace_a_completed_backup(self):
        output = self.root / "dist"
        write_data = archive.write_data

        def finish_second_export(z, prefix):
            write_data(z, prefix)
            (self.vault / "inbox/second.txt").write_bytes(b"second")
            with patch.object(archive, "write_data", write_data):
                archive.build("export")

        # Force both writers past the initial existence check in the same second.
        with patch.object(paths, "VAULT", self.vault), \
                patch.multiple(archive, VAULT=self.vault, DIST=output, write_data=finish_second_export), \
                patch.object(archive, "datetime") as clock:
            clock.now.return_value = datetime(2026, 1, 1)
            with self.assertRaisesRegex(SystemExit, "File already exists"):
                archive.build("export")
        backup, = output.iterdir()
        with zipfile.ZipFile(backup) as z:
            self.assertEqual(z.read("vault/inbox/second.txt"), b"second")

    def test_import_preserves_late_writes(self):
        self.make("export")
        backup = next((self.root / "dist").glob("*export*.zip"))
        new_note = self.vault / "inbox/latest.md"

        def write_during_verification(stage):
            self.assertEqual(stage.parent.parent, self.cache)
            new_note.write_bytes(b"new draft")
            return settings(stage)

        with patch.multiple(archive, VAULT=self.vault, CACHE=self.cache,
                            settings=write_during_verification, initialize=lambda: None):
            with self.assertRaisesRegex(SystemExit, "Vault contains data"):
                archive.restore(backup)
        self.assertEqual(new_note.read_bytes(), b"new draft")

    @unittest.skipUnless(find_spec("cryptography"), "Run make check for encrypted backups")
    def test_encrypted_backup(self):
        evidence = self.vault / "evidence"
        evidence.mkdir(parents=True)
        for folder in ("inbox", "content"):
            (self.vault / folder).mkdir()
        shutil.copy(self.root / "config.example.json", self.vault / "config.json")
        attachment = evidence / "private-name.bin"
        data = os.urandom(1024 * 1024 + 97)
        attachment.write_bytes(data)
        output = self.root / "dist"
        secret = "fixture-only \u96e8"
        with patch.multiple(archive, VAULT=self.vault, CACHE=self.cache, DIST=output, initialize=lambda: None), \
                patch.object(encryption.getpass, "getpass", return_value=secret) as prompt:
            archive.build("export-encrypted")
            self.assertEqual(prompt.call_count, 2)
            backup, = output.iterdir()
            self.assertTrue(backup.name.endswith(".zip.enc"))
            original = backup.read_bytes()
            for value in (attachment.name.encode(), b"manifest.json", secret.encode(), data[:64]):
                self.assertNotIn(value, original)
            with self.assertRaisesRegex(SystemExit, "Vault contains data"):
                archive.restore(backup)
            self.vault.rename(self.root / "original")
            prompt.return_value = "wrong"
            with self.assertRaisesRegex(SystemExit, "Incorrect password"):
                archive.restore(backup)
            prompt.return_value = secret
            for damaged in (original[:-12], original[:-1] + bytes([original[-1] ^ 1]), original[:20]):
                backup.write_bytes(damaged)
                with self.assertRaises(SystemExit):
                    archive.restore(backup)
                self.assertFalse(self.vault.exists())
                self.assertEqual(list(self.cache.iterdir()), [])
            backup.write_bytes(original)
            archive.restore(backup)
            self.assertEqual(attachment.read_bytes(), data)

    @unittest.skipUnless(find_spec("cryptography"), "Run make check for encrypted backups")
    def test_config_changes_while_confirming_password(self):
        config = self.vault / "config.json"
        output = self.root / "dist"
        for change in (lambda: config.write_bytes(b"{"), config.unlink):
            def confirm(prompt):
                if prompt.startswith("Confirm"):
                    change()
                return "fixture"

            with patch.object(paths, "VAULT", self.vault), \
                    patch.multiple(archive, VAULT=self.vault, DIST=output), \
                    patch.object(encryption.getpass, "getpass", side_effect=confirm):
                config.parent.mkdir(exist_ok=True)
                shutil.copy(self.root / "config.example.json", config)
                with self.assertRaisesRegex(SystemExit, "Invalid vault/config.json"):
                    archive.build("export-encrypted")
                self.assertEqual(list(output.iterdir()), [])

    def test_backup_password_requires_confirmation(self):
        for answers in ([" "], ["one", "two"], [EOFError()]):
            with patch.object(encryption.getpass, "getpass", side_effect=answers):
                with self.assertRaises(SystemExit):
                    encryption.password(confirm=True)

    @unittest.skipUnless(shutil.which("git"), "Git required for checkout tests")
    def test_export_and_read_blog_snapshot(self):
        url = "https://github.com/example/blog.git"
        checkout = self.cache / "blog"
        post = Path("content/blog/\u5730\u56fe/index.zh.md")
        (checkout / post.parent).mkdir(parents=True)
        (checkout / post).write_bytes(b"sample post")
        for lang in ("zh", "en"):
            (checkout / f"content/blog/_index.{lang}.md").write_bytes(b"section")

        def git(*args):
            subprocess.run(["git", *args], cwd=checkout, check=True, capture_output=True)

        git("init")
        git("remote", "add", "origin", url)
        git("add", "content")
        git("-c", "user.name=Example", "-c", "user.email=test@example.org",
            "commit", "--no-gpg-sign", "-m", "Add example")
        self.vault.mkdir()
        self.defaults["blog"] = {"enabled": True, "repository": url}
        (self.vault / "config.json").write_text(json.dumps(self.defaults), encoding="utf-8")
        self.make("export")
        self.vault.rename(self.root / "original")
        backup = next((self.root / "dist").glob("*export*.zip"))
        self.make("import", f"FILE={backup}")
        snapshot = self.vault / "blog"
        self.assertEqual((snapshot / post).read_bytes(), b"sample post")
        self.assertFalse((snapshot / ".git").exists())
        with patch.multiple(blog, CACHE=self.cache, CHECKOUT=checkout, SNAPSHOT=snapshot), \
                patch.object(shutil, "which", return_value=None):
            self.assertEqual(blog.source(self.defaults, offline=True)[0], snapshot)
            self.defaults["blog"]["repository"] = "https://github.com/example/other.git"
            with self.assertRaisesRegex(SystemExit, "another blog"):
                blog.source(self.defaults, offline=True)

    @unittest.skipUnless(shutil.which("git"), "Git required for checkout tests")
    def test_failed_first_sync_keeps_the_verified_snapshot(self):
        # Use a local repository so no GitHub credentials or network are needed.
        remote = self.root / "upstream"
        section = remote / "content/blog"
        section.mkdir(parents=True)
        (section / "_index.zh.md").write_bytes(b"section")
        snapshot = self.vault / "blog"
        shutil.copytree(remote, snapshot)
        url = remote.as_uri()
        self.defaults.update(languages=["zh"], blog={"enabled": True, "repository": url})
        (snapshot / "source.json").write_text(json.dumps({"repository": url, "commit": "saved"}))
        checkout = self.cache / "blog"
        for args in (["init"], ["add", "content"], ["-c", "user.name=Example", "-c",
                     "user.email=test@example.org", "commit", "--no-gpg-sign", "-m", "Add section"]):
            subprocess.run(["git", *args], cwd=remote, check=True, capture_output=True)
        git = blog.git

        def different_head(folder, command, *args):
            return "unexpected" if command == "ls-remote" else git(folder, command, *args)

        with patch.multiple(blog, CACHE=self.cache, CHECKOUT=checkout, SNAPSHOT=snapshot), \
                patch.dict(os.environ, GIT_ALLOW_PROTOCOL="file"):
            with patch.object(blog, "git", different_head), self.assertRaisesRegex(SystemExit, "does not match"):
                blog.source(self.defaults)
            self.assertFalse(checkout.exists())
            self.assertEqual(blog.source(self.defaults, offline=True), (snapshot, "saved"))
            with self.assertRaisesRegex(SystemExit, "Missing en"):
                blog.source(dict(self.defaults, languages=["zh", "en"]))
            self.assertFalse(checkout.exists())
            self.assertEqual(blog.source(self.defaults)[0], checkout)
            self.assertTrue((checkout / ".git").is_dir())

    def test_get_started_examples_on_the_timeline(self):
        shutil.copytree(ROOT / "_vendor", self.root / "_vendor")
        self.make("setup")
        self.make("new", "ENTRY=life/river-walk")
        self.make("new", "ENTRY=projects/undated")
        for lang, other in (("zh", "en"), ("en", "zh")):
            guide = (self.root / f"demo/content/guide/index.{lang}.md").read_text(encoding="utf-8")
            examples = re.findall(r"```markdown\n(.*?)\n```", guide, re.S)
            self.assertEqual(len(examples), 2)
            for code, example in zip((lang, other), examples):
                note = self.vault / f"content/life/river-walk/index.{code}.md"
                if lang == "zh":
                    note.write_text(example, encoding="utf-8")
                else:
                    self.assertEqual(note.read_text(encoding="utf-8"), example)
        external = self.root.parent / "outside"
        external.mkdir()
        (external / "unrelated.txt").write_bytes(b"outside the test site")
        # Follow the guide, then add a translated term without any entries.
        for term in ("walks", "library"):
            shutil.copytree(self.root / "demo/content/tags" / term, self.vault / "content/tags" / term)
        with patch.dict(os.environ, HUGO_STATICDIR=str(external)):
            subprocess.run([hugo(), "--destination", ".local/check"], cwd=self.root, check=True,
                           env=demo.build_environment(), capture_output=True, timeout=30)
        self.assertFalse((self.cache / "check/unrelated.txt").exists())
        for prefix, undated in (("", "\u65e5\u671f\u5f85\u8865"), ("en", "Undated")):
            html = (self.cache / "check" / prefix / "index.html").read_text(encoding="utf-8")
            self.assertIn('datetime="2025-04-26"', html)
            self.assertIn(f'<h3>{undated}</h3>', html)
            self.assertLess(html.index("life/river-walk/"), html.index("projects/undated/"))
            self.assertNotIn('class="map"', html)
            root = self.cache / "check" / prefix
            self.assertIn('tags/walks/', html)
            self.assertRegex(html, r'tags/">[^<]+ \(2\) →</a>')
            walk = (root / "tags/walks/index.html").read_text(encoding="utf-8")
            self.assertIn("life/river-walk/", walk)
            self.assertNotIn("projects/undated/", walk)

    def test_bilingual_entries_and_public_isolation(self):
        shutil.copytree(ROOT / "_vendor", self.root / "_vendor")
        self.make("setup")
        marker = os.urandom(16).hex()
        for section in SECTIONS:
            self.make("new", f"ENTRY={section}/example")
            folder = self.root / "vault/content" / section / "example"
            for lang in ("zh", "en"):
                page = folder / f"index.{lang}.md"
                self.assertTrue(page.is_file())
                text = page.read_text(encoding="utf-8")
                self.assertIn('title: "Example"', text)
                self.assertIn("\nparams:\n  tags: []\n", text)
                self.assertNotRegex(text, r"(?m)^tags:")
                with page.open("a", encoding="utf-8") as stream:
                    stream.write(f"\n{marker}\n")
        self.make("new", "ENTRY=life/example", success=False)
        for name in ("docs/local.bak", "tests/backup.zip", "scripts/extra.py", "demo/content/guide/draft.bak",
                     "demo/content/guide/private.md", "vault/evidence/secret.txt"):
            (self.root / name).write_text(marker, encoding="utf-8")
        self.make("app")
        with zipfile.ZipFile(next((self.root / "dist").glob("*app*.zip"))) as z:
            for name in z.namelist():
                self.assertNotIn("/vault/", name)
                self.assertNotIn(marker.encode(), z.read(name))
        self.make("pages", HUGO_STATICDIR=str(self.vault / "evidence"), GITHUB_REPOSITORY="example/app")
        pages = self.root / ".local/pages"
        for page in pages.rglob("*"):
            if page.is_file():
                self.assertNotIn(marker.encode(), page.read_bytes())
        for lang, prefix in (("zh", ""), ("en", "en/")):
            html = (pages / prefix / "index.html").read_text(encoding="utf-8")
            notes = [path for path in SAMPLES if path.split("/")[0] in SECTIONS]
            self.assertEqual(html.count('class="event"'), len(notes))
            self.assertLess(html.index('id="year-2026"'), html.index('id="year-2025"'))
            for path in notes:
                self.assertIn(f'href="/LifeArchive/{prefix}{path}/"', html)
                story = (pages / prefix / path / "index.html").read_text(encoding="utf-8")
                self.assertNotIn("data-td-pager", story, path)
            self.assertIn(f'/LifeArchive/{prefix}guide/', html)
            for section in SECTIONS:
                self.assertIn(f'href="/LifeArchive/{prefix}{section}/"', html)
            self.assertIn(f'href="/LifeArchive/{prefix}tags/"', html)
            tags = pages / prefix / "tags"
            self.assertEqual(len(list(tags.glob("*/index.html"))), len(SAMPLE_TAGS))
            title = "\u9605\u8bfb\u5730\u56fe" if lang == "zh" else "Reading map"
            tag_url = f"/LifeArchive/{prefix}tags/reading-map/"
            self.assertIn(f'href="{tag_url}">{title} <small>5</small>', html)
            term = (tags / "reading-map/index.html").read_text(encoding="utf-8")
            for href in ("tags/reading-map", "en/tags/reading-map"):
                self.assertIn(f'href="https://example.org/LifeArchive/{href}/"', term)
            for entry in ("projects/reading-map", "blog/map-notes"):
                self.assertIn(f'href="/LifeArchive/{prefix}{entry}/"', term)
                note = (pages / prefix / entry / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'href="https://example.org{tag_url}"', note)
            guide = (pages / prefix / "guide/index.html").read_text(encoding="utf-8")
            self.assertIn(f'href="/LifeArchive/{prefix}configuration/"', guide)
            self.assertIn("https://github.com/example/app/archive/refs/heads/main.zip", guide)
            index, = pages.glob(f"offline-search-index.{lang}.*.json")
            entries = json.loads(index.read_text(encoding="utf-8"))
            self.assertTrue(any("vault/config.json" in entry["body"] for entry in entries))
            project = next(e for e in entries if e["ref"].endswith("/projects/reading-map/"))
            self.assertIn("reading-map", project["tags"])
            self.assertIn(title, project["keywords"])

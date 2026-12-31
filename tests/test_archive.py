"""Exercise only disposable fixtures, never the user's personal archive."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from scripts import archive, blog, demo, public, serve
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

    def cli(self, *args, success=True, **overrides):
        env = dict(os.environ, HUGO=hugo(), GIT_ALLOW_PROTOCOL="file",
                   BASE_URL="https://example.org/LifeArchive/", GOPROXY="off")
        env.update(overrides)
        result = subprocess.run([sys.executable, "life.py", *args], cwd=self.root, env=env,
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
        self.assertIn("Unsupported file path", self.cli("new", "life/con", success=False).stderr)

    @unittest.skipUnless((ROOT / ".git").exists() and shutil.which("git"), "Requires a Git checkout")
    def test_repository_contains_only_public_files(self):
        # A release checkout must match the same allowlist used by the public ZIP.
        tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT, encoding="utf-8")
        approved = {path.relative_to(ROOT).as_posix() for path in checked_files(app_files())}
        self.assertEqual(set(tracked.split("\0")) - {""}, approved)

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
        self.assertIn("GitHub HTTPS", self.cli("setup", success=False).stderr)
        self.assertEqual(settings(self.vault, check_blog=False), defaults)
        config.write_text("{", encoding="utf-8")
        self.assertIn("Invalid vault/config.json", self.cli("setup", success=False).stderr)

    def test_preview_overrides_port_and_language(self):
        self.defaults.update(name="My journal", languages=["en"])
        with patch.object(serve, "write_config", return_value="preview.yaml") as write, \
                patch.object(serve.subprocess, "run") as run:
            serve.serve("notes", self.defaults, "4321")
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
        self.cli("export")
        backup = next((self.root / "dist").glob("*export*.zip"))
        self.cli("import", backup, success=False)
        vault.rename(self.root / "original")
        vault.mkdir()
        shutil.copy(self.root / "config.example.json", vault / "config.json")
        self.cli("import", backup)
        for original in (self.root / "original").rglob("*"):
            if original.is_file():
                self.assertEqual(original.read_bytes(), (vault / original.relative_to(self.root / "original")).read_bytes())
        vault.rename(self.root / "restored")
        with zipfile.ZipFile(backup, "a") as z:
            z.writestr("vault/config.json.bak", b"ignored")
        with zipfile.ZipFile(backup) as z, zipfile.ZipFile(self.root / "damaged.zip", "w") as copy:
            for name in z.namelist():
                copy.writestr(name, b"changed" if name.endswith("entry.md") else z.read(name))
        self.cli("import", "damaged.zip", success=False)
        self.assertFalse(vault.exists())

    def test_import_preserves_late_writes(self):
        self.cli("export")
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
        self.cli("export")
        self.vault.rename(self.root / "original")
        self.cli("import", next((self.root / "dist").glob("*export*.zip")))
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

    @unittest.skipUnless((ROOT / "_vendor").exists(), "Run setup first for Hugo integration tests")
    def test_bilingual_entries_and_public_isolation(self):
        shutil.copytree(ROOT / "_vendor", self.root / "_vendor")
        self.cli("setup")
        marker = os.urandom(16).hex()
        for section in SECTIONS:
            self.cli("new", f"{section}/example")
            folder = self.root / "vault/content" / section / "example"
            for lang in ("zh", "en"):
                page = folder / f"index.{lang}.md"
                self.assertTrue(page.is_file())
                self.assertIn('title: "Example"', page.read_text(encoding="utf-8"))
                with page.open("a", encoding="utf-8") as stream:
                    stream.write(f"\n{marker}\n")
        self.cli("new", "life/example", success=False)
        self.cli("notes", "--port", "65536", success=False)
        for name in ("docs/local.bak", "tests/backup.zip", "scripts/extra.py", "demo/content/guide/draft.bak",
                     "demo/content/guide/private.md", "vault/evidence/secret.txt"):
            (self.root / name).write_text(marker, encoding="utf-8")
        self.cli("app")
        with zipfile.ZipFile(next((self.root / "dist").glob("*app*.zip"))) as z:
            for name in z.namelist():
                self.assertNotIn("/vault/", name)
                self.assertNotIn(marker.encode(), z.read(name))
        self.cli("pages", HUGO_STATICDIR=str(self.vault / "evidence"), GITHUB_REPOSITORY="example/app")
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

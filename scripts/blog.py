"""Sync a public GitHub blog or read its portable snapshot without Git."""

import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.paths import CACHE, ROOT, VAULT, ensure_directory, replace_required, write_config

CHECKOUT = CACHE / "blog"
SNAPSHOT = VAULT / "blog"
# Only these parts of the upstream project can be mounted or exported.
RESOURCES = (
    "content/blog", "content/authors", "layouts/_shortcodes/mac-collision.html",
    "assets/css/project.css", "static/favicon.svg",
)


def git(folder, *args):
    # Git returns UTF-8 paths even when the Windows console uses a legacy code page.
    return subprocess.check_output(["git", *args], cwd=folder, encoding="utf-8").rstrip("\n")


def check_checkout(folder, url):
    """Never run a pull against the parent repository or overwrite local work."""
    if not (folder / ".git").is_dir() or git(folder, "remote", "get-url", "origin") != url:
        raise SystemExit(f"Unexpected repository at {folder}. Check the configured URL.")
    if git(folder, "status", "--porcelain", "--untracked-files=normal"):
        raise SystemExit(f"Local changes detected in {folder}. Sync stopped.")


def check_sections(folder, languages):
    for lang in languages:
        if not (folder / "content/blog" / f"_index.{lang}.md").is_file():
            raise SystemExit(f"Missing {lang} section in the blog's content/blog directory.")


def sync(url, languages):
    """Keep a new clone out of the offline and backup paths until every check passes."""
    with TemporaryDirectory(dir=CACHE) as tmp:
        fresh = not CHECKOUT.exists()
        folder = Path(tmp) / "blog" if fresh else CHECKOUT
        if fresh:
            subprocess.run(["git", "clone", url, str(folder)], check=True)
        check_checkout(folder, url)
        branch = git(folder, "branch", "--show-current")
        if not branch or git(folder, "rev-parse", "--abbrev-ref", "@{upstream}") != f"origin/{branch}":
            raise SystemExit("The blog branch must track the same branch on origin.")
        if not fresh:
            print(git(folder, "pull", "--ff-only", "origin", branch))

        # A successful pull can still leave a locally advanced branch ahead of GitHub.
        commit = git(folder, "rev-parse", "HEAD")
        remote = git(folder, "ls-remote", "--symref", "origin", "HEAD").splitlines()
        if f"ref: refs/heads/{branch}\tHEAD" not in remote or f"{commit}\tHEAD" not in remote:
            raise SystemExit("Local blog does not match GitHub's default branch and commit.")
        check_sections(folder, languages)
        if fresh:
            folder.rename(CHECKOUT)
    print(f"Blog synced with GitHub at {branch} ({commit[:12]}).")
    return commit


def source(personal, offline=False):
    """Return the blog directory and revision. Snapshots are never pull targets."""
    config = personal["blog"]
    if not config["enabled"]:
        raise SystemExit("Blog sync is disabled in vault/config.json.")
    url = config["repository"]
    ensure_directory(CACHE)
    if CHECKOUT.is_symlink() or SNAPSHOT.is_symlink():
        raise SystemExit("The blog path must not be a symbolic link.")
    try:
        folder = CHECKOUT
        if not offline:
            return folder, sync(url, personal["languages"])
        if CHECKOUT.exists() and shutil.which("git"):
            check_checkout(folder, url)
            commit = git(folder, "rev-parse", "HEAD")
        elif (SNAPSHOT / "source.json").is_file():
            folder = SNAPSHOT
            info = json.loads((folder / "source.json").read_text(encoding="utf-8"))
            if info["repository"] != url:
                raise SystemExit("The snapshot belongs to another blog.")
            commit = info["commit"]
        elif CHECKOUT.exists():
            raise SystemExit("Install Git to check the local blog or run 'make notes'.")
        else:
            raise SystemExit("No cached blog found. Run 'make sync' or use 'make notes'.")
    except (subprocess.CalledProcessError, FileNotFoundError) as error:
        raise SystemExit(f"Could not prepare the blog. Check Git or run 'make notes'.\n{error}")
    check_sections(folder, personal["languages"])
    print(f"Using local blog {commit[:12]}. GitHub was not queried.")
    return folder, commit


def prepare(personal, offline=False):
    """Rebuild absolute mounts after a move. Skip optional resources absent upstream."""
    folder, _ = source(personal, offline)
    mounts = []
    for resource in RESOURCES:
        path = folder / resource
        if path.is_file() or path.is_dir():
            if path.resolve() != path:
                raise SystemExit(f"Unexpected symlink in {path}")
            mounts.append("    - " + json.dumps({"source": path.as_posix(), "target": resource}))
    template = (ROOT / "with-blog.yaml").read_text(encoding="utf-8")
    overlay = replace_required(template, "    # @BLOG_MOUNTS@", "\n".join(mounts))
    if (folder / "static/favicon.svg").is_file():
        overlay += "  logo: /favicon.svg\n"
    return write_config("with-blog.yaml", overlay)

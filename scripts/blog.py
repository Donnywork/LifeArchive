"""Sync a public GitHub blog or read its portable snapshot without Git."""

import json
import shutil
import subprocess

from scripts.paths import CACHE, ROOT, VAULT, ensure_directory, replace_required, write_config

CHECKOUT = CACHE / "blog"
SNAPSHOT = VAULT / "blog"
# Only these parts of the upstream project can be mounted or exported.
RESOURCES = (
    "content/blog", "content/authors", "layouts/_shortcodes/mac-collision.html",
    "assets/css/project.css", "static/favicon.svg",
)


def git(*args):
    # Git returns UTF-8 paths even when the Windows console uses a legacy code page.
    return subprocess.check_output(["git", *args], cwd=CHECKOUT, encoding="utf-8").rstrip("\n")


def check_checkout(url):
    """Never run a pull against the parent repository or overwrite local work."""
    if not (CHECKOUT / ".git").is_dir() or git("remote", "get-url", "origin") != url:
        raise SystemExit(f"Unexpected repository at {CHECKOUT}. Check the configured URL.")
    if git("status", "--porcelain", "--untracked-files=normal"):
        raise SystemExit(f"Local changes detected in {CHECKOUT}. Sync stopped.")


def sync(url):
    """Clone once, then allow only fast-forward updates on the tracked branch."""
    if CHECKOUT.exists():
        check_checkout(url)
        branch = git("branch", "--show-current")
        if not branch or git("rev-parse", "--abbrev-ref", "@{upstream}") != f"origin/{branch}":
            raise SystemExit("The blog branch must track the same branch on origin.")
        print(git("pull", "--ff-only", "origin", branch))
    else:
        subprocess.run(["git", "clone", url, str(CHECKOUT)], check=True)
        check_checkout(url)

    # A successful pull can still leave a locally advanced branch ahead of GitHub.
    branch = git("branch", "--show-current")
    commit = git("rev-parse", "HEAD")
    remote = git("ls-remote", "--symref", "origin", "HEAD").splitlines()
    if f"ref: refs/heads/{branch}\tHEAD" not in remote or f"{commit}\tHEAD" not in remote:
        raise SystemExit("Local blog does not match GitHub's default branch and commit.")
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
            commit = sync(url)
        elif CHECKOUT.exists() and shutil.which("git"):
            check_checkout(url)
            commit = git("rev-parse", "HEAD")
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
    if offline:
        print(f"Using local blog {commit[:12]}. GitHub was not queried.")
    for lang in personal["languages"]:
        if not (folder / "content/blog" / f"_index.{lang}.md").is_file():
            raise SystemExit(f"Missing {lang} section in the blog's content/blog directory.")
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

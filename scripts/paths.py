"""Shared paths and settings for the local archive."""

import json
import os
import re
import shutil
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
VAULT = ROOT / "vault"
CACHE = ROOT / ".local"
DIST = ROOT / "dist"
EXAMPLE = ROOT / "config.example.json"
SECTIONS = ("projects", "work", "learning", "life", "reflections")
HUGO_NAME = "hugo.exe" if os.name == "nt" else "hugo"
LOCAL_HUGO = CACHE / "bin" / HUGO_NAME

# Keep direct Python commands independent of any parent workspace.
os.environ.update(GOWORK="off", HUGO_MODULE_WORKSPACE="off")
os.environ.pop("HUGO_MODULE_REPLACEMENTS", None)


def hugo():
    """Honor an explicit binary override, including paths containing spaces."""
    return os.environ.get("HUGO") or (str(LOCAL_HUGO) if LOCAL_HUGO.is_file() else "hugo")


def ensure_directory(folder):
    if folder.is_symlink():
        raise SystemExit(f"Refusing to use a symbolic link: {folder}")
    folder.mkdir(parents=True, exist_ok=True)


def initialize():
    """Seed a fresh vault without overwriting an existing note or setting."""
    ensure_directory(VAULT)
    for directory in ("content", "inbox", "evidence"):
        ensure_directory(VAULT / directory)
    for section in SECTIONS:
        ensure_directory(VAULT / "content" / section)
    config = VAULT / "config.json"
    if config.is_symlink():
        raise SystemExit("Personal settings cannot be a symbolic link.")
    if not config.exists():
        shutil.copyfile(EXAMPLE, config)


def safe_path(name):
    """Use the same portable names for new entries, backups and imports."""
    for part in name.split("/"):
        reserved = re.fullmatch(r"(?i)(con|aux|prn|nul|com[1-9]|lpt[1-9])", part.split(".")[0])
        if (not part or part.casefold() in (".", "..", ".git") or reserved
                or part.endswith((" ", ".")) or any(ch in part for ch in '\\:*?"<>|')):
            raise SystemExit(f"Unsupported file path: {name}")
    return PurePosixPath(name)


def read_settings(folder, *, check_blog=True):
    """Return the validated settings and the exact bytes they came from."""
    path = folder / "config.json"
    if path.resolve() != path:
        raise SystemExit("Personal settings cannot be a symbolic link.")
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8-sig"))
        blog = data["blog"]
        port = data["server"]["port"]
        if not isinstance(data["name"], str) or data["languages"] not in (
            ["zh", "en"], ["en", "zh"], ["zh"], ["en"]
        ):
            raise ValueError("Check name and languages.")
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("Use a port between 1 and 65535.")
        if type(blog["enabled"]) is not bool:
            raise ValueError("blog.enabled must be true or false.")
        if check_blog and blog["enabled"] and not re.fullmatch(
            r"https://github\.com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+\.git", blog["repository"]
        ):
            raise ValueError("Use a GitHub HTTPS clone URL ending in .git without credentials.")
        return data, raw
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(f"Invalid vault/config.json. {error}") from error


def settings(folder=VAULT, *, check_blog=True):
    return read_settings(folder, check_blog=check_blog)[0]


def replace_required(text, marker, value, count=1):
    """Fail visibly when a Hugo template no longer matches the expected settings."""
    if text.count(marker) != count:
        raise SystemExit(f"Unexpected Hugo configuration. Check the template for {marker!r}.")
    return text.replace(marker, value)


def write_config(filename, content):
    """Replace generated settings atomically so a running preview reads complete files."""
    ensure_directory(CACHE)
    target = CACHE / filename
    with NamedTemporaryFile("w", dir=CACHE, encoding="utf-8", delete=False) as tmp:
        tmp.write(content)
    Path(tmp.name).replace(target)
    return target.relative_to(ROOT).as_posix()

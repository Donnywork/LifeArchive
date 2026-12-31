"""Build an application ZIP, export personal data, or restore into an empty vault."""

import hashlib
import json
import os
import stat
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from scripts import blog, encryption
from scripts.paths import CACHE, DIST, EXAMPLE, ROOT, VAULT, ensure_directory, initialize, read_settings, safe_path, settings
from scripts.public import app_files, checked_files
from scripts.setup_env import VENDOR, ensure_tools

PREFIX = "LifeArchive/"


def files(folder):
    """Preserve attachments regardless of extension. Skip only filesystem metadata."""
    if folder.is_symlink():
        raise SystemExit(f"Unexpected symbolic link: {folder}")
    for file in sorted(folder.iterdir()):
        if file.name in (".DS_Store", "Thumbs.db") or file.name.startswith("._"):
            continue
        env_file = file.name == ".env" or (file.name.startswith(".env.") and file.name != ".env.example")
        if file.is_symlink() or file.name == ".git" or env_file:
            raise SystemExit(f"Move this file outside the backup before retrying: {file}")
        if file.is_dir():
            yield from files(file)
        elif file.is_file():
            yield file


def copy_and_hash(src, dest):
    digest = hashlib.sha256()
    for block in iter(lambda: src.read(1024 * 1024), b""):
        dest.write(block)
        digest.update(block)
    return digest.hexdigest()


def private_files():
    """Export one blog snapshot, never its Git history or a previous snapshot."""
    # Read once after any password prompt. The saved config must match the blog we include.
    personal, raw = read_settings(VAULT)
    yield raw, Path("config.json")
    for name in ("content", "inbox", "evidence"):
        for file in files(VAULT / name):
            yield file, file.relative_to(VAULT)
    if (VAULT / "AGENTS.md").is_file():
        yield VAULT / "AGENTS.md", Path("AGENTS.md")

    config = personal["blog"]
    if not config["enabled"]:
        return
    folder, commit = blog.source(personal, offline=True)
    tracked = None
    if folder == blog.CHECKOUT:
        tracked = set(blog.git(folder, "ls-files", "-z").split("\0"))
    for name in (*blog.RESOURCES, "LICENSE"):
        item = folder / name
        if not item.exists():
            continue
        for file in files(item) if item.is_dir() else [item]:
            rel = file.relative_to(folder)
            if tracked is None or rel.as_posix() in tracked:
                yield file, Path("blog") / rel
    yield json.dumps({"repository": config["repository"], "commit": commit}).encode(), Path("blog/source.json")


def write_data(z, prefix):
    checksums = {}
    for source, rel in private_files():
        name = str(safe_path(rel.as_posix()))
        target = prefix + "vault/" + name
        if isinstance(source, bytes):
            z.writestr(target, source)
            checksums[name] = hashlib.sha256(source).hexdigest()
        else:
            if source.is_symlink() or source.resolve() != source:
                raise SystemExit(f"Unexpected symbolic link: {source}")
            with source.open("rb") as src, z.open(target, "w", force_zip64=True) as dest:
                checksums[name] = copy_and_hash(src, dest)
    manifest = {"version": 1, "created": datetime.now(timezone.utc).isoformat(), "files": checksums}
    z.writestr(prefix + "manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))


def build(command):
    encrypt = command == "export-encrypted"
    kind = "export" if encrypt else command
    if kind != "app":
        initialize()
    if kind == "pack":
        ensure_tools()
    ensure_directory(DIST)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    extension = ".zip.enc" if encrypt else ".zip"
    out = DIST / f"LifeArchive-{kind}-{stamp}{extension}"
    if out.exists():
        raise SystemExit(f"File already exists: {out}")
    with tempfile.TemporaryDirectory(dir=DIST) as tmp:
        temp = Path(tmp) / out.name
        with encryption.output(temp, encrypt) as dest, \
                zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as z:
            if kind != "export":
                for file in checked_files(app_files()):
                    z.write(file, PREFIX + file.relative_to(ROOT).as_posix())
            if kind == "pack":
                for file in files(VENDOR):
                    z.write(file, PREFIX + file.relative_to(ROOT).as_posix())
            if kind != "app":
                write_data(z, PREFIX if kind == "pack" else "")
        if kind != "app":
            temp.chmod(0o600)
        # Publish the completed file only if the name is still free. POSIX
        # rename can overwrite a competing export, while Windows rename cannot.
        try:
            if os.name == "nt":
                temp.rename(out)
            else:
                os.link(temp, out)
        except FileExistsError as error:
            raise SystemExit(f"File already exists: {out}") from error
    print(f"Created {out}")
    if encrypt:
        print("AES-256-GCM backup. Store the password separately. It cannot be recovered.")
    elif kind != "app":
        print("Unencrypted private ZIP: includes notes and raw attachments. Keep it offline.")


def require_empty(folder):
    """Allow only an untouched starter configuration and empty directories."""
    if folder.is_symlink():
        raise SystemExit("Refusing to replace a vault symlink.")
    for path in folder.rglob("*"):
        if path.is_symlink():
            raise SystemExit("Refusing to replace a vault containing symlinks.")
        if path.is_dir():
            continue
        if path == folder / "config.json" and path.is_file() and path.read_bytes() == EXAMPLE.read_bytes():
            continue
        raise SystemExit("Vault contains data. Import into a fresh application directory.")


def install_vault(stage):
    if not VAULT.exists():
        stage.rename(VAULT)
        return

    # Keep the old directory outside automatic cleanup, even if rollback fails.
    previous = CACHE / f"before-import-{stage.parent.name}"
    VAULT.rename(previous)
    try:
        # Someone could have written a note while the backup was being verified.
        require_empty(previous)
        stage.rename(VAULT)
    except (OSError, SystemExit):
        if not VAULT.exists():
            previous.rename(VAULT)
        raise


def restore(filename):
    """Verify the archive under the ignored cache before installing any personal data."""
    if not filename:
        raise SystemExit("Specify a backup, e.g. make import FILE=backup.zip")
    require_empty(VAULT)
    ensure_directory(CACHE)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp, open(filename, "rb") as source, \
            encryption.verified_input(source, tmp) as verified, zipfile.ZipFile(verified) as z:
        names = z.namelist()
        prefix = PREFIX if PREFIX + "manifest.json" in names else ""
        if len(names) != len(set(names)) or prefix + "manifest.json" not in names:
            raise SystemExit("Invalid backup or duplicate ZIP entries.")
        manifest = json.loads(z.read(prefix + "manifest.json"))
        if not isinstance(manifest, dict) or manifest.get("version") != 1:
            raise SystemExit("Unsupported backup format.")
        if not isinstance(manifest.get("files"), dict) or "config.json" not in manifest["files"]:
            raise SystemExit("Unsupported backup format.")
        stage = Path(tmp) / "vault"
        for name, expected in manifest["files"].items():
            rel = safe_path(name)
            if rel.parts[0] not in {"content", "inbox", "evidence", "blog", "config.json", "AGENTS.md"}:
                raise SystemExit("Unexpected entry in vault.")
            info = z.getinfo(prefix + "vault/" + name)
            if stat.S_ISLNK(info.external_attr >> 16):
                raise SystemExit("Backup contains a symbolic link.")
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, target.open("xb") as dest:
                actual = copy_and_hash(src, dest)
            if actual != expected:
                raise SystemExit(f"Checksum mismatch: {name}")
        settings(stage)
        install_vault(stage)
    initialize()
    print("Restored the vault. Run 'make start' to open it.")


def run(command, filename):
    try:
        if command == "import":
            restore(filename)
        else:
            build(command)
    except (zipfile.BadZipFile, KeyError, TypeError) as error:
        raise SystemExit(f"Invalid backup: {error}") from error

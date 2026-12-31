"""Install the site tools and optional Python environments inside the project."""

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from scripts.paths import CACHE, HUGO_NAME, LOCAL_HUGO, ROOT, ensure_directory, hugo, initialize, settings

VERSION = "0.171.0"
# SHA-256 digests from the upstream release assets. Update them together with VERSION.
ASSETS = {
    "darwin-universal.pkg": "432d5077cbc728e003b0b129aa4b36dc5ed6d1dff5649701ffaac2ba474e869a",
    "windows-amd64.zip": "dfb3ce650476a9dd310f3a0a46af48e57842c7f19460bf2d5d17e023fe12b21f",
    "windows-arm64.zip": "2c7ba970cf14179e7c78396a1a0fa3de0dd1cb8d24747f4b14fce076e24ab7ca",
    "linux-amd64.tar.gz": "1529ee0f88812ade2f8b3dbea82f5947e39af2e95e1d68b2c184deb066180150",
    "linux-arm64.tar.gz": "73721007354eb6f56ea8945d48b7b9020c29f2a61436d24913dfd93cdd896741",
}
THEME = "github.com/pgsty/oink"
THEME_VERSION = "v1.9.1"
THEME_SHA256 = "c7d0d5b4443816d9065f1e378ce660587e7a8cddddd0b9e1a4b36a9b560e402e"
VENDOR = ROOT / "_vendor"


def asset_name(system, machine):
    if system == "Darwin":
        return "darwin-universal.pkg"
    arch = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "amd64", "amd64": "amd64"}
    suffix = "zip" if system == "Windows" else "tar.gz"
    name = f"{system.lower()}-{arch.get(machine.lower())}.{suffix}"
    if name not in ASSETS:
        raise SystemExit(f"Install Hugo {VERSION} or newer manually for {system} {machine}.")
    return name


def download(url, digest, target):
    """Verify the entire download before unpacking any files."""
    print(f"Downloading {url}", flush=True)
    sha = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=90) as response, target.open("wb") as out:
        for chunk in iter(lambda: response.read(1024 * 1024), b""):
            sha.update(chunk)
            out.write(chunk)
    if sha.hexdigest() != digest:
        raise SystemExit(f"Checksum mismatch for {target.name}. Installation stopped.")


def hugo_ready():
    try:
        version = subprocess.check_output([hugo(), "version"], text=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    match = re.search(r"v(\d+)\.(\d+)\.(\d+)", version)
    return bool(match and tuple(map(int, match.groups())) >= tuple(map(int, VERSION.split("."))))


def install_hugo(temp):
    if os.environ.get("HUGO"):
        raise SystemExit(f"Check the HUGO override. Version {VERSION} or newer is required.")
    asset = asset_name(platform.system(), platform.machine())
    filename = f"hugo_{VERSION}_{asset}"
    url = f"https://github.com/gohugoio/hugo/releases/download/v{VERSION}/{filename}"
    archive = temp / filename
    download(url, ASSETS[asset], archive)
    binary = temp / HUGO_NAME
    # Extract just Hugo. No package installer, shell profile changes or admin access.
    if asset.endswith(".pkg"):
        expanded = temp / "expanded"
        subprocess.run(["/usr/sbin/pkgutil", "--expand-full", archive, expanded], check=True)
        shutil.copyfile(expanded / "Payload/hugo", binary)
    elif asset.endswith(".zip"):
        with zipfile.ZipFile(archive) as z, z.open(HUGO_NAME) as src, binary.open("wb") as out:
            shutil.copyfileobj(src, out)
    else:
        with tarfile.open(archive) as tar, tar.extractfile("hugo") as src, binary.open("wb") as out:
            shutil.copyfileobj(src, out)
    binary.chmod(0o755)
    ensure_directory(LOCAL_HUGO.parent)
    binary.replace(LOCAL_HUGO)
    if not hugo_ready():
        raise SystemExit(f"Could not run {LOCAL_HUGO}. Check system compatibility.")


def install_theme(temp):
    """Use Hugo's vendor layout so new machines do not require Go or its cache."""
    marker = f"# {THEME} {THEME_VERSION}"
    if VENDOR.is_symlink():
        raise SystemExit("The theme directory cannot be a symlink.")
    if VENDOR.exists():
        if (VENDOR / "modules.txt").read_text().strip() != marker:
            raise SystemExit("Theme version mismatch. Move _vendor aside and repeat setup.")
        return
    archive = temp / "theme.zip"
    download(f"https://proxy.golang.org/{THEME}/@v/{THEME_VERSION}.zip", THEME_SHA256, archive)
    target = temp / "_vendor"
    keep = {"assets", "data", "layouts", "static", "i18n", "hugo.yaml", "theme.toml",
            "LICENSE", "NOTICE", "VENDOR.json"}
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            path = Path(item.filename).relative_to(f"{THEME}@{THEME_VERSION}")
            if item.is_dir() or path.parts[0] not in keep or ".." in path.parts:
                continue
            file = target / THEME / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(z.read(item))
    (target / "modules.txt").write_text(marker + "\n", encoding="utf-8")
    target.rename(VENDOR)


def ensure_tools():
    """Prepare dependencies without opening the vault."""
    ensure_directory(CACHE)
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        if not hugo_ready():
            install_hugo(Path(tmp))
        install_theme(Path(tmp))


def tool_python(name, requirements_file):
    """Keep optional packages separate from the application and system Python."""
    folder = CACHE / name
    ensure_directory(CACHE)
    ensure_directory(folder)
    python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    requirements = ROOT / requirements_file
    installed = folder / requirements.name
    if python.is_file() and installed.is_file() and installed.read_bytes() == requirements.read_bytes():
        return python
    # An interrupted setup may leave a Python binary without pip. Running
    # venv again bootstraps pip in place without clearing the environment.
    subprocess.run([sys.executable, "-m", "venv", folder], check=True)
    subprocess.run([python, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir",
                    "--only-binary=:all:", "-r", requirements], check=True)
    shutil.copyfile(requirements, installed)
    return python


def setup():
    initialize()
    personal = settings()
    ensure_tools()
    print("Ready. Private files stay in vault/. Git is needed to sync or read a blog checkout.")
    return personal

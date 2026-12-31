"""Build or preview the public example in a workspace that has no private mounts."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from scripts.paths import CACHE, ROOT, ensure_directory, hugo, replace_required
from scripts.public import checked_files, site_files
from scripts.setup_env import VENDOR, ensure_tools

DEMO_PORT = 1314


def sync_inputs(site, *, markdown_only=False):
    """Only copy approved inputs. Leave unchanged files alone so Hugo stays idle."""
    inputs = (path for path in site_files() if not markdown_only or path.suffix == ".md")
    for source in checked_files(inputs):
        target = site / source.relative_to(ROOT)
        if markdown_only and not source.exists():
            target.unlink(missing_ok=True)
            continue
        data = source.read_bytes()
        if markdown_only and target.is_file() and target.read_bytes() == data:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def stage(site):
    sync_inputs(site)
    if any(path.is_symlink() for path in VENDOR.rglob("*")):
        raise SystemExit("Symbolic links are not allowed in the theme.")
    shutil.copytree(VENDOR, site / "_vendor")


def set_download_link(site):
    """Point a hosted fork's download link at its own repository."""
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        for lang in ("zh", "en"):
            guide = site / f"demo/content/guide/index.{lang}.md"
            text = replace_required(guide.read_text(encoding="utf-8"), "github.com/Donnywork/LifeArchive",
                                    f"github.com/{repo}")
            guide.write_text(text, encoding="utf-8")


def preview(site, config, port, env):
    """Hugo watches its isolated copy, so mirror edits from the public sources."""
    port = str(DEMO_PORT if port is None else port)
    command = [
        hugo(), "server", *config, "--renderToMemory", "--disableLiveReload",
        "--bind", "127.0.0.1", "--port", port, "--baseURL", f"http://127.0.0.1:{port}/",
    ]
    with subprocess.Popen(command, cwd=site, env=env) as server:
        try:
            while server.poll() is None:
                try:
                    server.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    sync_inputs(site, markdown_only=True)
        finally:
            if server.poll() is None:
                server.terminate()
        if server.returncode:
            raise subprocess.CalledProcessError(server.returncode, command)


def build_environment():
    """Keep inherited Hugo mounts and configuration out of isolated builds."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("HUGO_")}
    env.update(HUGO_MODULE_WORKSPACE="off", GOWORK="off")
    return env


def run(command, port):
    ensure_tools()
    env = build_environment()
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        site = Path(tmp)
        stage(site)
        config = ["--config", "hugo.yaml,demo/demo.yaml"]
        if command == "demo":
            return preview(site, config, port, env)
        set_download_link(site)
        base = os.environ.get("BASE_URL") or f"http://127.0.0.1:{DEMO_PORT}/"
        output = site / "public"
        subprocess.run([hugo(), *config, "--printPathWarnings", "--panicOnWarning", "--destination", output,
                        "--baseURL", base.rstrip("/") + "/"], cwd=site, env=env, check=True)
        for lang in ("", "en"):
            for page in ("guide", "configuration"):
                if not (output / lang / page / "index.html").is_file():
                    raise SystemExit(f"Missing demo page: {lang}/{page}")
        # Never mix an earlier build with the exact directory uploaded by Pages.
        pages = CACHE / "pages"
        if pages.exists():
            ensure_directory(pages)
            pages.rename(site / "previous-pages")
        output.rename(pages)
        print(f"Public sample only: {pages}")

"""Build or preview the public example in a workspace that has no private mounts."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from scripts.paths import CACHE, ROOT, ensure_directory, hugo, replace_required
from scripts.public import checked_files, site_files
from scripts.serve import parse_port
from scripts.setup_env import VENDOR, ensure_tools


def stage(site):
    for source in checked_files(site_files()):
        target = site / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    if any(path.is_symlink() for path in VENDOR.rglob("*")):
        raise SystemExit("Symbolic links are not allowed in the theme.")
    shutil.copytree(VENDOR, site / "_vendor")

    # Link to the actual repository only in a hosted build.
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        link = f"[GitHub → Code → Download ZIP](https://github.com/{repo})"
        for lang in ("zh", "en"):
            guide = site / f"demo/content/guide/index.{lang}.md"
            text = replace_required(guide.read_text(encoding="utf-8"), "<!-- download -->", link)
            guide.write_text(text, encoding="utf-8")


def run(command, port):
    ensure_tools()
    # Inherited Hugo overrides such as HUGO_STATICDIR can import private files.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("HUGO_")}
    env.update(HUGO_MODULE_WORKSPACE="off", GOWORK="off")
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        site = Path(tmp)
        stage(site)
        config = ["--config", "hugo.yaml,demo/demo.yaml"]
        if command == "demo":
            port = str(parse_port(port or "1314"))
            url = f"http://127.0.0.1:{port}/"
            subprocess.run([hugo(), "server", *config, "--renderToMemory", "--disableLiveReload",
                            "--bind", "127.0.0.1", "--port", port, "--baseURL", url],
                           cwd=site, env=env, check=True)
            return
        base = os.environ.get("BASE_URL") or "http://127.0.0.1:1314/"
        output = site / "public"
        subprocess.run([hugo(), *config, "--destination", output,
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

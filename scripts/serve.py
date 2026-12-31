"""Serve local notes with an optional live or cached blog. Never bind to the LAN."""

import json
import os
import re
import subprocess

from scripts import blog
from scripts.paths import ROOT, hugo, replace_required, write_config

HOST = "127.0.0.1"
DEFAULT_PORT = 1313


def parse_port(value):
    if not re.fullmatch(r"[1-9][0-9]{0,4}", value) or int(value) > 65535:
        raise SystemExit("Use a decimal port from 1 to 65535 without leading zeros.")
    return int(value)


def preview_config(port, config):
    """Keep LiveReload on the selected port and expose only the display name to Hugo."""
    template = (ROOT / "hugo.yaml").read_text(encoding="utf-8")
    text = replace_required(template, f"{HOST}:{DEFAULT_PORT}", f"{HOST}:{port}", count=2)
    languages = config["languages"]
    disabled = [lang for lang in ("zh", "en") if lang not in languages]
    text = replace_required(text, "defaultContentLanguage: zh", f"defaultContentLanguage: {languages[0]}")
    text += f"\ndisableLanguages: {json.dumps(disabled)}\n"
    title = config["name"] or "LifeArchive"
    text = replace_required(text, "title: LifeArchive", "title: " + json.dumps(title, ensure_ascii=False))
    return write_config(f"hugo-{port}.yaml", text)


def serve(mode, personal, port=None):
    """All modes run locally. Only the blog source and network policy differ."""
    port = parse_port(port or str(personal["server"]["port"]))
    config = preview_config(port, personal)
    if mode == "blog" and not personal["blog"]["enabled"]:
        raise SystemExit("Blog sync is disabled. Use 'make dev' or edit vault/config.json.")
    # A transferred archive opens its snapshot until the first successful sync.
    offline = mode == "offline" or (mode == "start" and blog.SNAPSHOT.exists() and not blog.CHECKOUT.exists())
    if mode != "notes" and personal["blog"]["enabled"]:
        overlay = blog.prepare(personal, offline=offline)
        config = f"{config},{overlay}"

    env = os.environ.copy()
    if offline:
        env.update(GOPROXY="off", HUGO_MODULE_PROXY="off")

    url = f"http://{HOST}:{port}/"
    command = [
        hugo(), "server", "--config", config, "--bind", HOST,
        "--port", str(port), "--baseURL", url, "--renderToMemory",
        "--noHTTPCache", "--disableFastRender",
    ]
    if mode == "start":
        command.append("--openBrowser")
    subprocess.run(command, cwd=ROOT, env=env, check=True)

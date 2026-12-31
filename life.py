"""LifeArchive commands for macOS, Windows and Linux. Run this file from the project root."""

import argparse
import os
import re
import subprocess

from scripts import archive, blog, demo
from scripts.paths import ROOT, SECTIONS, VAULT, hugo, initialize, safe_path, settings
from scripts.serve import serve
from scripts.setup_env import setup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=[
        "dev", "notes", "blog", "offline", "start", "setup", "sync", "new",
        "export", "import", "pack", "app", "demo", "pages",
    ])
    parser.add_argument("value", nargs="?", help="Entry path for new, or ZIP file for import.")
    parser.add_argument("--port", default=os.environ.get("PORT"))
    args = parser.parse_args()
    cmd = args.command
    if cmd in ("demo", "pages"):
        return demo.run(cmd, args.port)
    if cmd in ("export", "import", "pack", "app"):
        return archive.run(cmd, args.value or os.environ.get("FILE"))
    if cmd in ("setup", "start"):
        personal = setup()
        if cmd == "setup":
            return
        return serve(cmd, personal, args.port)

    initialize()
    if cmd == "sync":
        return blog.prepare(settings())
    if cmd == "new":
        entry = args.value or os.environ.get("ENTRY", "")
        section, _, slug = entry.partition("/")
        if section not in SECTIONS or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
            parser.error("Use a section and a short name, e.g. new life/first-trip.")
        if (VAULT / "content" / safe_path(entry)).exists():
            parser.error("This entry already exists. Edit its Markdown files directly.")
        return subprocess.run([hugo(), "new", "content", entry], cwd=ROOT, check=True)
    return serve(cmd, settings(check_blog=cmd != "notes"), args.port)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        raise SystemExit(f"LifeArchive could not complete the command. {error}") from error

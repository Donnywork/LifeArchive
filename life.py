"""LifeArchive commands for macOS, Windows and Linux. Run this file from the project root."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from scripts import archive, blog, demo, encryption
from scripts.paths import CACHE, ROOT, SECTIONS, VAULT, hugo, initialize, safe_path, settings
from scripts.serve import parse_port, serve
from scripts.setup_env import setup, tool_python


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=[
        "dev", "notes", "offline", "start", "setup", "sync", "new",
        "export", "export-encrypted", "import", "pack", "app", "demo", "pages",
    ])
    cmd = parser.parse_args().command
    # Reject invalid overrides before creating a vault or downloading tools.
    port = None
    if cmd in ("start", "dev", "notes", "offline", "demo") and "PORT" in os.environ:
        port = parse_port(os.environ["PORT"])
    if cmd in ("demo", "pages"):
        return demo.run(cmd, port)
    if cmd in ("export", "export-encrypted", "import", "pack", "app"):
        filename = os.environ.get("FILE") if cmd == "import" else None
        # Reuse the original arguments. The password is read only inside the isolated process.
        if Path(sys.prefix) != CACHE / "encryption":
            protected = cmd == "export-encrypted"
            if cmd == "import" and filename:
                with open(filename, "rb") as source:
                    protected = encryption.is_encrypted(source)
            if protected:
                python = tool_python("encryption", "requirements-encryption.txt")
                raise SystemExit(subprocess.call([python, *sys.argv]))
        return archive.run(cmd, filename)
    if cmd in ("setup", "start"):
        personal = setup()
        if cmd == "setup":
            return
        return serve(cmd, personal, port)

    initialize()
    if cmd == "sync":
        return blog.prepare(settings())
    if cmd == "new":
        entry = os.environ.get("ENTRY", "")
        section, _, slug = entry.partition("/")
        if section not in SECTIONS or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
            parser.error("Use a section and a short name, e.g. make new ENTRY=life/first-trip.")
        if (VAULT / "content" / safe_path(entry)).exists():
            parser.error("This entry already exists. Edit its Markdown files directly.")
        return subprocess.run([hugo(), "new", "content", entry], cwd=ROOT, check=True)
    return serve(cmd, settings(check_blog=cmd != "notes"), port)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        raise SystemExit(f"LifeArchive could not complete the command. {error}") from error

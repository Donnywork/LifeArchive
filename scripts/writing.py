"""Check Hugo metadata and delegate Markdown layout to rumdl."""

from datetime import date
import os
import re
import subprocess
import sys

import yaml

from scripts.paths import ROOT, SECTIONS, VAULT
from scripts.public import app_files, checked_files


class FrontMatter(yaml.SafeLoader):
    """Reject duplicate keys instead of silently dropping the first value."""

    def construct_mapping(self, node, deep=False):
        values = super().construct_mapping(node, deep)
        # Hugo treats keys such as tags and Tags as the same field.
        keys = {key.casefold() if isinstance(key, str) else key for key in values}
        if len(keys) != len(node.value):
            raise ValueError("Duplicate YAML key (ignoring case).")
        return values


def metadata(text):
    header = re.match(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|$)", text, re.M | re.S)
    if not header:
        raise ValueError("Enclose YAML front matter between two lines of ---.")
    try:
        fields = yaml.load(header[1], Loader=FrontMatter)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        where = f" on line {mark.line + 2}" if mark else ""
        raise ValueError(f"Invalid YAML{where}.") from error
    if not isinstance(fields, dict):
        raise ValueError("Expected a YAML mapping.")
    title = fields.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Add a non-empty title.")
    if "description" in fields and not isinstance(fields["description"], str):
        raise ValueError("Use text for description.")
    if "draft" in fields and not isinstance(fields["draft"], bool):
        raise ValueError("Set draft to true or false.")
    if "date" in fields:
        value = str(fields["date"])
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Use YYYY-MM-DD or omit date.")
        fields["date"] = date.fromisoformat(value)

    params = fields.get("params", {})
    if not isinstance(params, dict):
        raise ValueError("Use a mapping for params.")
    for mapping, allowed in ((fields, "params"), (params, "tags")):
        for key in mapping:
            if str(key).casefold() in {"params", "tags", "tag", "params.tags"} and key != allowed:
                raise ValueError("Use lowercase params with a nested tags list (params.tags).")
    tags = params.get("tags", [])
    if not isinstance(tags, list) or any(
        not isinstance(tag, str) or not tag.strip() or tag != tag.strip() for tag in tags
    ):
        raise ValueError("Use a list of non-empty strings for params.tags.")
    # Hugo treats "Road trip" and "road-trip" as the same term.
    if len({tag.lower().replace(" ", "-") for tag in tags}) != len(tags):
        raise ValueError("Remove duplicate values from params.tags.")
    # Hugo strips '#' from term URLs, so C and C# would overwrite each other.
    if any(tag in (".", "..") or not re.fullmatch(r"[\w +.@~-]+", tag) for tag in tags):
        raise ValueError("Use letters, numbers, spaces or _ - + . @ ~ in params.tags.")
    return fields


def documents(fix, target):
    """Use the public allowlist. Private edits always require an explicit path."""
    selected = ROOT / target if target else None
    sources = [p for p in app_files() if p.suffix == ".md"]
    notes = VAULT / "content"
    include_notes = selected.is_relative_to(notes) if selected else not fix
    if include_notes and not os.environ.get("CI"):
        folder = selected or notes
        if folder.resolve() != folder:
            raise SystemExit("Select a direct path inside vault/content/.")
        if folder.is_dir():
            sources.extend(sorted(folder.rglob("*.md")))
        elif folder.suffix == ".md" and folder.is_file():
            sources.append(folder)
    if selected:
        sources = [p for p in sources if p.is_relative_to(selected)]
    if not sources:
        raise SystemExit("Select a public Markdown file or a path inside vault/content/.")
    return list(checked_files(sources))


def is_entry(path):
    """Only the five journal sections require a bilingual leaf bundle."""
    for root in (VAULT / "content", ROOT / "demo/content"):
        if path.is_relative_to(root):
            parts = path.relative_to(root).parts
            return parts[0] in SECTIONS and not (len(parts) == 2 and path.name.startswith("_index."))
    return False


def validate(paths):
    # Read both translations even for a single-file check. The formatter still
    # receives only the original selection, never the additional translation.
    checked = set()
    for path in paths:
        if path.parent == ROOT or path in checked:
            continue
        if is_entry(path) and path.name not in ("index.zh.md", "index.en.md"):
            yield f"{path.relative_to(ROOT)}: Use index.zh.md and index.en.md in each entry directory."
            continue
        pair = [path]
        if path.name.endswith((".zh.md", ".en.md")):
            name, lang, _ = path.name.rsplit(".", 2)
            other = path.with_name(name + (".en.md" if lang == "zh" else ".zh.md"))
            if not other.is_file():
                yield f"{path.relative_to(ROOT)}: Missing {other.name}."
            else:
                pair.append(other)
        checked.update(pair)
        entries = []
        for file in checked_files(pair):
            try:
                entries.append(metadata(file.read_text(encoding="utf-8-sig")))
            except (ValueError, OSError) as error:
                yield f"{file.relative_to(ROOT)}: {error}"
        if len(entries) != 2:
            continue
        fields, translation = entries
        if fields.get("date") != translation.get("date"):
            yield f"{path.relative_to(ROOT)}: Dates differ across translations."
        if path.is_relative_to(ROOT / "demo"):
            tags = fields.get("params", {}).get("tags", [])
            if set(tags) != set(translation.get("params", {}).get("tags", [])):
                yield f"{path.relative_to(ROOT)}: Use the same params.tags IDs in both translations."


def run(fix=False, target=None):
    paths = documents(fix, target)
    problems = list(validate(paths))
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    command = [sys.executable, "-m", "rumdl", "check", "--config", ".rumdl.toml",
               "--no-cache", "--deny-config-warnings"]
    if fix:
        command.extend(["--fix", "--preflight"])
    # Bound command length on Windows, including for large personal archives.
    for start in range(0, len(paths), 80):
        batch = [p.relative_to(ROOT) for p in paths[start:start + 80]]
        result = subprocess.run([*command, *batch], cwd=ROOT)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1] == "fmt", *sys.argv[2:]))

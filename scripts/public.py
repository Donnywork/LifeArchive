"""Files shared by the public demo and the downloadable app."""

from scripts.paths import ROOT, SECTIONS

# List sample pages explicitly so a stray note or backup is never published.
SAMPLES = (
    "guide", "configuration", "blog/map-notes", "projects/reading-map",
    "work/library-desk", "learning/old-place-names", "life/ferry-walk",
    "reflections/a-smaller-map", "projects/pocket-map", "work/return-card",
)
SAMPLE_TAGS = (
    "decisions", "finding-books", "library", "old-pier", "paper-craft",
    "place-names", "reading-map", "search", "walks",
)


def site_files():
    """Keep personal mounts, generated output and other local files out of the demo."""
    for name in ("go.mod", "go.sum", "hugo.yaml", "demo/demo.yaml"):
        yield ROOT / name
    yield ROOT / "layouts/_partials/landing/archive.html"
    yield ROOT / "layouts/_partials/hooks/search-keywords-extra.html"
    yield ROOT / "layouts/_shortcodes/article.html"
    for lang in ("zh", "en"):
        yield ROOT / f"data/home/{lang}.yaml"
        yield ROOT / f"i18n/{lang}.yaml"
        for section in ("", *SECTIONS):
            yield ROOT / "content" / section / f"_index.{lang}.md"
        yield ROOT / f"demo/content/blog/_index.{lang}.md"
        for sample in SAMPLES:
            yield ROOT / "demo/content" / sample / f"index.{lang}.md"
        for tag in SAMPLE_TAGS:
            yield ROOT / "demo/content/tags" / tag / f"_index.{lang}.md"


def app_files():
    """The app adds launchers, templates, tests and documentation to the site."""
    yield from site_files()
    for name in (
        "README.md", "README.en.md", "MAINTENANCE.md", "AGENTS.md", "life.py", "Makefile",
        "with-blog.yaml", "config.example.json", "start.cmd", "start.command",
        ".gitignore", ".rumdl.toml", "requirements-dev.txt", "requirements-encryption.txt",
        "docs/overview.mmd", "docs/overview.png", "tests/test_archive.py", "tests/test_writing.py",
    ):
        yield ROOT / name
    for workflow in ("ci", "pages", "deadline"):
        yield ROOT / f".github/workflows/{workflow}.yml"
    for module in ("__init__", "archive", "blog", "demo", "encryption", "paths", "public", "serve", "setup_env", "writing"):
        yield ROOT / f"scripts/{module}.py"
    for section in SECTIONS:
        for lang in ("zh", "en"):
            yield ROOT / "archetypes" / section / f"index.{lang}.md"


def checked_files(paths):
    """Reject links, including a link in any parent directory."""
    for path in paths:
        if path.resolve() != path:
            raise SystemExit(f"Unexpected symbolic link: {path}")
        yield path

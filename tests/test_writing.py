"""Check Markdown handling without reading personal files."""

import os
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts import writing
from scripts.paths import ROOT


class WritingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        shutil.copy(ROOT / ".rumdl.toml", self.root)
        self.vault = self.root / "vault"
        self.doc = self.root / "README.md"
        self.doc.write_text("# Public\n", encoding="utf-8")
        context = patch.multiple(writing, ROOT=self.root, VAULT=self.vault, app_files=lambda: [self.doc])
        context.start()
        self.addCleanup(context.stop)

    def test_metadata(self):
        header = "---\ntitle: One\n{}\n---\n"
        writing.metadata(header.format(""))
        writing.metadata(header.format('params:\n  tags: ["a new tag"]'))
        for fields in (
            "tags: []", "tags: [x]\nparams:\n  tags: [x]", "params.tags: [x]",
            "Tags: [old]", "Params: {tags: [x]}", "params: {Tags: [x]}",
            "params: {tags: [x], Tags: [y]}", "params: {tags: [C, 'C#']}",
            "params: [x]", "params:\n  tag: [x]", "params:\n  tags: x",
            "params:\n  tags: [Road trip, road-trip]", "params:\n  tags: [bad/path]",
            "params:\n  tags: [x, X]", "params:\n  tags: [1]", 'params:\n  tags: [" "]',
            "params:\n  tags: [x]\n  tags: [y]", "date: 2026-02-29", "description: []",
            'draft: "false"', "title: duplicate", "params: [",
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                writing.metadata(header.format(fields))
        for text in ("No header", "---\nparams: {}\n---\n", "---\ntitle: ' '\n---\n"):
            with self.assertRaises(ValueError):
                writing.metadata(text)

    def test_guide_examples_use_the_same_tags(self):
        for lang in ("zh", "en"):
            guide = (ROOT / f"demo/content/guide/index.{lang}.md").read_text(encoding="utf-8")
            examples = re.findall(r"```markdown\n(.*?)\n```", guide, re.S)
            self.assertEqual(len(examples), 2)
            for example in examples:
                self.assertEqual(writing.metadata(example)["params"]["tags"], ["walks", "old-pier"])

    def test_translations(self):
        folder = self.root / "demo/content/life/entry"
        folder.mkdir(parents=True)
        zh, en = (folder / f"index.{lang}.md" for lang in ("zh", "en"))
        first = '---\ntitle: One\ndate: 2026-01-01\nparams:\n  tags: ["abc"]\n---\n'
        zh.write_text(first, encoding="utf-8")
        self.assertIn("Missing index.en.md", next(writing.validate([zh])))
        en.write_text(first.replace("01-01", "01-02").replace("abc", "xyz"), encoding="utf-8")
        self.assertEqual(len(list(writing.validate([zh, en]))), 2)
        for path in (zh, en):
            self.assertEqual(len(list(writing.validate([path]))), 2)
        en.write_text(first.replace("2026-01-01", '"2026-01-01"'), encoding="utf-8")
        self.assertEqual(list(writing.validate([zh, en])), [])

    def test_entries_require_bilingual_index_files(self):
        for section in writing.SECTIONS:
            folder = self.vault / "content" / section / "example"
            folder.mkdir(parents=True)
            for name in ("index.md", "index.cn.md", "story.en.md"):
                path = folder / name
                path.write_text("---\ntitle: Sample\n---\n", encoding="utf-8")
                self.assertIn("Use index.zh.md and index.en.md", next(writing.validate([path])))

    def test_formatting_is_scoped_and_preserves_content(self):
        note = self.vault / "content/life/walk"
        note.mkdir(parents=True)
        header = '---\ntitle: Walk\nparams:\n  tags: [ "walks" ]\n---\n'
        body = '## Paper\n\n{{< article "map-notes" >}}\n\n~~~text\n# Example\n\n\nEnd\n~~~\n'
        for lang in ("zh", "en"):
            (note / f"index.{lang}.md").write_text(header + body, encoding="utf-8")
        with patch.dict(os.environ, CI="true"):
            self.assertEqual(writing.documents(False, None), [self.doc])
            with self.assertRaises(SystemExit):
                writing.documents(True, "vault/content")
        with patch.dict(os.environ, CI=""):
            self.assertEqual(writing.documents(True, None), [self.doc])
            self.assertEqual(len(writing.documents(False, None)), 3)
            for path in ("vault/inbox", "vault/blog", ".local/blog", "vault/evidence", "vault"):
                with self.assertRaises(SystemExit):
                    writing.documents(True, path)
            self.assertEqual(writing.run(True, "vault/content/life/walk/index.zh.md"), 0)
            self.assertEqual((note / "index.en.md").read_text(encoding="utf-8"), header + body)
            self.assertEqual(writing.run(True, "vault/content/life/walk"), 0)
            for path in note.glob("*.md"):
                self.assertEqual(path.read_text(encoding="utf-8"), header + "\n" + body)

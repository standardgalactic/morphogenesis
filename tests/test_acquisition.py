import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from morphogenesis.corpus.acquisition import acquire, load_selection
from morphogenesis.corpus.extraction import markdown_metadata, latex_metadata
from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.records import CorpusError
from morphogenesis.corpus.compiler import compile_corpus


class TestAcquisition(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "sources"
        self.root.mkdir()
        (self.root / "one.md").write_text(
            "# One\n\n## Abstract\nThe first document.\n", encoding="utf-8"
        )
        (self.root / "two.tex").write_text(
            r"\title{Two}" + "\n" + r"\begin{abstract}Second.\end{abstract}",
            encoding="utf-8",
        )
        self.rows = [
            {"path": "one.md", "collection": "Mathematics", "key": "one",
             "references": ["two"]},
            {"path": "two.tex", "collection": "Computation", "key": "two"},
        ]

    def test_markdown_heading_and_abstract(self):
        result = markdown_metadata(
            "```md\n# Fake\n```\n# Real\n## Summary\nHello.\n## Body\nNot summary."
        )
        self.assertEqual(result, {"title": "Real", "abstract": "Hello."})

    def test_markdown_frontmatter(self):
        result = markdown_metadata(
            "---\ntitle: 'My title'\nabstract: >\n  First\n  second.\n"
            "tags: [geometry, metric]\ncategories:\n  - Math\n---\n# Other"
        )
        self.assertEqual(result, {
            "title": "My title", "abstract": "First second.",
            "tags": ["geometry", "metric"], "categories": ["Math"],
        })

    def test_tex(self):
        result = latex_metadata(
            r"% \title{Ignored}" + "\n" +
            r"\title[Short]{A \textbf{Nested \emph{Title}}}" + "\n" +
            r"\begin{abstract}100\% of the text.% comment" + "\n" +
            r"It survives.\end{abstract}"
        )
        self.assertEqual(result, {
            "title": "A Nested Title", "abstract": "100% of the text. It survives.",
        })

    def test_deterministic_and_override(self):
        self.rows[0]["title"] = "Curated Title"
        index, report = acquire(self.root, self.rows)
        again, second = acquire(self.root, list(reversed(self.rows)))
        self.assertEqual(index.records, again.records)
        self.assertEqual(report, second)
        self.assertEqual(index.get("one").title, "Curated Title")
        self.assertEqual(report["entries"][0]["title_origin"], "selection")
        self.assertEqual(index.get("one").references, ("two",))
        self.assertEqual(len(report["entries"][0]["sha256"]), 64)
        self.assertEqual(index.get("one").source, "")

    def test_pdf_reference_only(self):
        with (self.root / "large.pdf").open("wb") as stream:
            stream.truncate(10 * 1024 * 1024)
        index, report = acquire(self.root, [{
            "path": "large.pdf", "collection": "Reports",
            "source": "https://example.org/report.pdf", "title": "Report",
        }], max_file_bytes=1, max_total_bytes=1)
        self.assertEqual(index.records[0].title, "Report")
        self.assertEqual(index.records[0].abstract, "")
        self.assertEqual(report["text_bytes_read"], 0)
        self.assertIsNone(report["entries"][0]["sha256"])

    def test_path_escape(self):
        outside = self.root.parent / "outside.md"
        outside.write_text("# Outside")
        (self.root / "link.md").symlink_to(outside)
        for path in ("../outside.md", str(outside), "link.md", ".git/config.md"):
            with self.subTest(path=path), self.assertRaises(CorpusError):
                acquire(self.root, [{"path": path, "collection": "Test"}])

    def test_budgets(self):
        for kwargs in (
            {"max_records": 1}, {"max_file_bytes": 1},
            {"max_total_bytes": 40}, {"max_records": 201},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(CorpusError):
                acquire(self.root, self.rows, **kwargs)

    def test_duplicates_and_unknown_reference(self):
        with self.assertRaises(CorpusError):
            acquire(self.root, [self.rows[0], self.rows[0]])
        with self.assertRaises(CorpusError):
            acquire(self.root, [self.rows[0]])
        duplicate_key = dict(self.rows[1], key="one")
        with self.assertRaises(CorpusError):
            acquire(self.root, [self.rows[0], duplicate_key])

    def test_reject_unsafe_url(self):
        for url in ("file:///tmp/file", "javascript:alert(1)", "https://bad host"):
            with self.subTest(url=url), self.assertRaises(CorpusError):
                acquire(self.root, [dict(self.rows[1], source=url)])

    def test_fallback_title(self):
        (self.root / "plain.md").write_text("Plain text.")
        index, report = acquire(self.root, [
            {"path": "plain.md", "collection": "Miscellaneous"}
        ])
        self.assertEqual(index.records[0].title, "plain")
        self.assertEqual(report["fallback_titles"], 1)
        self.assertEqual(report["summaries"], 0)

    def test_compile_and_preserve_input(self):
        selection = self.root.parent / "selection.json"
        selection.write_text(json.dumps(self.rows))
        self.assertEqual(load_selection(selection), self.rows)
        output = self.root.parent / "output.json"
        report = self.root.parent / "report.json"
        cmd = [
            sys.executable, "-m", "morphogenesis.corpus.acquire",
            "--root", str(self.root), "--selection", str(selection),
            "--report", str(report), "--output",
        ]
        success = subprocess.run(cmd + [str(output)], capture_output=True,
                                 timeout=3)
        self.assertEqual(success.returncode, 0, success.stderr.decode())
        index = read_corpus(output)
        self.assertEqual(len(index.records), 2)
        compile_corpus(index, namespace="acquisition")
        source = self.root / "one.md"
        before = source.read_bytes()
        rejection = subprocess.run(cmd + [str(source)], capture_output=True,
                                   timeout=3)
        self.assertNotEqual(rejection.returncode, 0)
        self.assertIn(b"overwrite", rejection.stderr)
        self.assertEqual(source.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()

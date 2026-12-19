import unittest

from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import CorpusIndex
from morphogenesis.corpus.records import CorpusError, CorpusRecord
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.discovery import build_discovery
from morphogenesis.viewer.scene import build_scene


class TestDiscovery(unittest.TestCase):

    def setUp(self):
        self.records = [
            CorpusRecord("a", "Tensor calculus", "Algebra", references=("c",)),
            CorpusRecord("b", "Tensor calculus", "Geometry"),
            CorpusRecord("c", "Botanical leaves", "Nature"),
            CorpusRecord("d", "Unrelated forest", "Nature"),
        ]
        self.index = CorpusIndex(self.records)
        self.compiled = compile_corpus(self.index, namespace="test")
        self.ids = self.compiled.document_identifiers

    def test_inferred_is_not_citation(self):
        report = build_discovery(self.index, self.compiled)
        links = report["neighbors"][self.ids["a"]]
        inferred = next(e for e in links if e["identifier"] == self.ids["b"])
        self.assertEqual(inferred["lexical_similarity"], 1.0)
        self.assertFalse(inferred["references"])
        self.assertFalse(inferred["referenced_by"])
        reverse = report["neighbors"][self.ids["b"]][0]
        self.assertEqual(reverse["identifier"], self.ids["a"])

    def test_explicit_direction(self):
        report = build_discovery(self.index, self.compiled)
        outgoing = report["neighbors"][self.ids["a"]][0]
        incoming = report["neighbors"][self.ids["c"]][0]
        self.assertEqual(outgoing["identifier"], self.ids["c"])
        self.assertTrue(outgoing["references"])
        self.assertIsNone(outgoing["lexical_similarity"])
        self.assertEqual(incoming["identifier"], self.ids["a"])
        self.assertFalse(incoming["references"])
        self.assertTrue(incoming["referenced_by"])

    def test_limit_and_threshold(self):
        report = build_discovery(self.index, self.compiled, max_related=1)
        self.assertTrue(all(len(v) <= 1 for v in report["neighbors"].values()))
        self.assertEqual(report["neighbors"][self.ids["a"]][0]["identifier"],
                         self.ids["c"])
        for kwargs in (
            {"max_related": 13}, {"minimum_similarity": -1},
            {"minimum_similarity": float("nan")},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(CorpusError):
                build_discovery(self.index, self.compiled, **kwargs)

    def test_empty_and_isolated(self):
        index = CorpusIndex([])
        self.assertEqual(build_discovery(index, compile_corpus(index))["neighbors"], {})
        report = build_discovery(self.index, self.compiled)
        self.assertEqual(report["neighbors"][self.ids["d"]], [])

    def test_merge_and_mutual_reference(self):
        index = CorpusIndex([
            CorpusRecord("a", "Tensor calculus", "Algebra", references=("b",)),
            CorpusRecord("b", "Tensor calculus", "Geometry", references=("a",)),
        ])
        compiled = compile_corpus(index)
        report = build_discovery(index, compiled)
        entries = report["neighbors"][compiled.document_identifiers["a"]]
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0]["references"])
        self.assertTrue(entries[0]["referenced_by"])
        self.assertEqual(entries[0]["lexical_similarity"], 1.0)

    def test_stable_and_nonmutating(self):
        original = self.compiled.semantics.manifest()
        reversed_index = CorpusIndex(reversed(self.records))
        self.assertEqual(
            build_discovery(self.index, self.compiled),
            build_discovery(reversed_index, self.compiled),
        )
        self.assertEqual(self.compiled.semantics.manifest(), original)
        self.assertEqual(self.index.records, tuple(self.records))

    def test_scene_optional_and_conservation(self):
        realized = realize_corpus(self.compiled)
        base = build_scene(realized)
        report = build_discovery(self.index, self.compiled)
        extended = build_scene(realized, discovery=report)
        self.assertNotIn("discovery", base)
        self.assertEqual(extended.pop("discovery"), report)
        self.assertEqual(base, extended)

    def test_every_link_has_spatial_target(self):
        report = build_discovery(self.index, self.compiled)
        scene = build_scene(realize_corpus(self.compiled), discovery=report)
        documents = {d["identifier"]: d for d in scene["documents"]}
        books = {b["identifier"] for b in scene["books"]}
        self.assertEqual(books, set(documents))
        for source, entries in report["neighbors"].items():
            self.assertIn(source, books)
            self.assertEqual(len(entries), len({e["identifier"] for e in entries}))
            for entry in entries:
                self.assertIn(entry["identifier"], books)
                self.assertNotEqual(source, entry["identifier"])


if __name__ == "__main__":
    unittest.main()

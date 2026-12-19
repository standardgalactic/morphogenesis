import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from morphogenesis.corpus.affinity import analyze_affinity
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import CorpusIndex
from morphogenesis.corpus.records import CorpusRecord, CorpusError
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.scene import build_scene


class TestAffinity(unittest.TestCase):

    def setUp(self):
        self.records = [
            CorpusRecord("a", "Tensor calculus", "Algebra"),
            CorpusRecord("b", "Tensor calculus", "Geometry"),
            CorpusRecord("c", "Botanical leaves", "Nature"),
        ]
        self.index = CorpusIndex(self.records)

    def test_cosine_identical_and_disjoint(self):
        report = analyze_affinity(self.index)
        self.assertEqual(report["candidate_pairs"], 3)
        self.assertEqual(report["positive_pairs"], 1)
        pair = report["relationships"][0]
        self.assertEqual(pair["documents"], ["a", "b"])
        self.assertAlmostEqual(pair["similarity"], 1)
        self.assertTrue(pair["cross_collection"])

    def test_abstract_and_empty_vector(self):
        index = CorpusIndex([
            CorpusRecord("a", "The", "One", abstract="tensor calculus"),
            CorpusRecord("b", "Tensor calculus", "Two"),
            CorpusRecord("c", "The", "Three"),
        ])
        report = analyze_affinity(index)
        self.assertEqual(report["abstracts"], 1)
        self.assertEqual(report["positive_pairs"], 1)
        self.assertEqual(report["relationships"][0]["documents"], ["a", "b"])

    def test_determinism(self):
        self.assertEqual(
            analyze_affinity(self.index),
            analyze_affinity(CorpusIndex(reversed(self.records))),
        )

    def test_budgets(self):
        for kwargs in (
            {"max_records": 2},
            {"max_records": 201},
            {"max_chars": 1},
            {"max_pair_work": 1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(CorpusError):
                analyze_affinity(self.index, **kwargs)

    def test_empty(self):
        report = analyze_affinity(CorpusIndex([]))
        self.assertEqual(report["positive_pairs"], 0)
        self.assertEqual(report["vocabulary"], 0)

    def test_lexical_cartography(self):
        baseline = compile_corpus(self.index, semantic_order=True)
        optimized = compile_corpus(self.index, lexical_order=True)
        report = optimized.cartography
        self.assertIsNone(baseline.cartography["before_mean_hops"])
        self.assertEqual(report["before_mean_hops"], 2)
        self.assertEqual(report["after_mean_hops"], 1)
        pair = report["relationships"][0]
        self.assertAlmostEqual(pair["lexical_similarity"], 1)
        self.assertEqual(pair["references"], 0)
        self.assertEqual(pair["similarity"], 0)
        self.assertEqual(baseline.allocations, optimized.allocations)
        self.assertEqual(baseline.document_identifiers, optimized.document_identifiers)
        self.assertEqual(baseline.semantics.manifest(), optimized.semantics.manifest())
        self.assertEqual(self.index.records, tuple(self.records))
        scene = build_scene(realize_corpus(optimized))
        self.assertEqual(scene["statistics"]["rooms"], 4)
        self.assertEqual(scene["statistics"]["books"], 3)

    def test_room_average(self):
        index = CorpusIndex([
            *self.records,
            CorpusRecord("d", "Fruit tree", "Algebra"),
        ])
        report = compile_corpus(index, lexical_order=True).cartography
        self.assertAlmostEqual(report["relationships"][0]["lexical_similarity"], 0.5)

    def test_explicit_reference_distinct(self):
        index = CorpusIndex([
            CorpusRecord("a", "Tensor calculus", "One", references=("b",)),
            CorpusRecord("b", "Botanical leaves", "Two"),
        ])
        report = compile_corpus(index, lexical_order=True).cartography
        pair = report["relationships"][0]
        self.assertEqual(pair["references"], 1)
        self.assertEqual(pair["lexical_similarity"], 0)
        self.assertEqual(pair["affinity"], 0.25)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            target = Path(directory) / "affinity.json"
            source.write_text(json.dumps(self.index.manifest()), encoding="utf-8")
            original = source.read_bytes()
            command = [
                sys.executable, "-m", "morphogenesis.corpus.affinity",
                str(source), "--output",
            ]
            run = subprocess.run(command + [str(target)], capture_output=True, timeout=3)
            self.assertEqual(run.returncode, 0, run.stderr.decode())
            self.assertEqual(json.loads(target.read_text())["positive_pairs"], 1)
            run = subprocess.run(command + [str(source)], capture_output=True, timeout=3)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(source.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

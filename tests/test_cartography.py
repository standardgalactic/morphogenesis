import unittest

from collections import deque

from morphogenesis.corpus.index import CorpusIndex, read_corpus
from morphogenesis.corpus.records import CorpusRecord, CorpusError
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.cartography import (
    weighted_jaccard,
    tree_distance,
    analyze_cartography,
)
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.spatial.analysis import analyze_graph
from morphogenesis.viewer.scene import build_scene


class TestCartography(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.index = read_corpus("examples/corpus/cartography.json")
        cls.baseline = compile_corpus(cls.index)

        cls.optimized = compile_corpus(
            cls.index,
            semantic_order=True,
        )

        cls.report = cls.optimized.cartography

    def test_weighted_jaccard(self):
        a = {"geometry": 3, "metric": 2}
        b = {"geometry": 1, "computation": 2}

        self.assertAlmostEqual(weighted_jaccard(a, b), 1/7)
        self.assertEqual(weighted_jaccard(a, a), 1)
        self.assertEqual(weighted_jaccard(a, {"biology": 1}), 0)

    def test_tree_hops(self):
        self.assertEqual(tree_distance(0, 0), 0)
        self.assertEqual(tree_distance(1, 2), 2)
        self.assertEqual(tree_distance(1, 3), 1)
        self.assertEqual(tree_distance(3, 6), 4)

    def test_improvement(self):
        self.assertAlmostEqual(
            self.report["before_mean_hops"], 8/3
        )

        self.assertAlmostEqual(
            self.report["after_mean_hops"], 4/3
        )

        self.assertEqual(self.report["accepted_swaps"], 1)

    def test_identity_and_allocation(self):
        self.assertEqual(
            self.baseline.document_identifiers,
            self.optimized.document_identifiers,
        )

        self.assertEqual(
            self.baseline.allocations,
            self.optimized.allocations,
        )

        self.assertEqual(
            self.baseline.semantics.manifest()["fingerprint"],
            self.optimized.semantics.manifest()["fingerprint"],
        )

    def test_topology(self):
        a = analyze_graph(self.baseline.graph)
        b = analyze_graph(self.optimized.graph)

        self.assertTrue(b["tree"])

        self.assertEqual(
            a["maximum_degree"],
            b["maximum_degree"],
        )

        self.assertEqual(
            len(self.baseline.graph.nodes),
            len(self.optimized.graph.nodes),
        )

        self.assertEqual(
            len(self.baseline.graph.edges),
            len(self.optimized.graph.edges),
        )

    def test_measured_graph_distance(self):
        graph = self.optimized.graph

        def hops(a, b):
            queue = deque([(a, 0)])
            seen = {a}

            while queue:
                node, distance = queue.popleft()

                if node == b:
                    return distance

                for neighbor in graph.neighbors(node):
                    if neighbor not in seen:
                        seen.add(neighbor)
                        queue.append((neighbor, distance+1))

            raise AssertionError("Disconnected graph")

        pairs = self.report["relationships"]

        actual = sum(
            p["affinity"] * hops(*p["rooms"])
            for p in pairs
        ) / sum(p["affinity"] for p in pairs)

        self.assertAlmostEqual(
            actual,
            self.report["after_mean_hops"],
        )

    def test_realization(self):
        scene = build_scene(realize_corpus(self.optimized))

        self.assertEqual(scene["statistics"]["rooms"], 7)
        self.assertEqual(scene["statistics"]["books"], 6)
        self.assertEqual(len(scene["navigation"]["edges"]), 6)

    def test_determinism(self):
        reversed_index = CorpusIndex(reversed(self.index.records))

        self.assertEqual(
            self.report,
            compile_corpus(
                reversed_index,
                semantic_order=True,
            ).cartography,
        )

    def test_budgets(self):
        with self.assertRaises(CorpusError):
            analyze_cartography(
                self.index,
                self.baseline.allocations,
                max_rooms=1,
            )

        small = analyze_cartography(
            self.index,
            self.baseline.allocations,
            max_features=1,
            max_evaluations=1,
        )

        self.assertLessEqual(small["swap_evaluations"], 1)
        self.assertEqual(small["truncated_profiles"], 6)

    def test_no_evidence(self):
        index = CorpusIndex([
            CorpusRecord("a", "A", "Algebra"),
            CorpusRecord("b", "B", "Botany"),
            CorpusRecord("c", "C", "Chemistry"),
        ])

        report = compile_corpus(
            index, semantic_order=True
        ).cartography

        self.assertIsNone(report["before_mean_hops"])
        self.assertIsNone(report["after_mean_hops"])

        self.assertEqual(
            report["baseline_order"],
            report["room_order"],
        )

    def test_explicit_reference(self):
        index = CorpusIndex([
            CorpusRecord(
                "a", "A", "Algebra",
                references=("b",),
            ),
            CorpusRecord("b", "B", "Botany"),
        ])

        report = compile_corpus(
            index, semantic_order=True
        ).cartography

        pair = report["relationships"][0]

        self.assertEqual(pair["similarity"], 0)
        self.assertEqual(pair["references"], 1)
        self.assertEqual(pair["affinity"], 0.25)

    def test_empty(self):
        report = compile_corpus(
            CorpusIndex([]),
            semantic_order=True,
        ).cartography

        self.assertEqual(report["room_order"], [])
        self.assertIsNone(report["after_mean_hops"])


if __name__ == "__main__":
    unittest.main()

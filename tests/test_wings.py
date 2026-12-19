"""Regression tests for the bounded multiscale layout."""

import unittest
from collections import deque
from math import fsum

from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import CorpusIndex, read_corpus
from morphogenesis.corpus.records import CorpusRecord, CorpusError
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.corpus.wings import wing_policy
from morphogenesis.spatial.admissibility import AGENT_PROFILES
from morphogenesis.spatial.analysis import analyze_graph
from morphogenesis.spatial.realization import realize_tree, RealizationError
from morphogenesis.viewer.scene import build_scene


def synthetic(count, collections):
    return CorpusIndex(
        CorpusRecord(
            f"doc_{i:04d}", f"Geometry and curvature {i}",
            f"Collection {i % collections:02d}",
            abstract=f"Surface invariants in domain {i % 3}",
            references=(f"doc_{(i+1) % count:04d}",) if count > 1 else (),
        )
        for i in range(count)
    )


def hops(graph, source, destination):
    queue = deque([(source, 0)])
    seen = {source}
    while queue:
        node, distance = queue.popleft()
        if node == destination:
            return distance
        for neighbor in graph.neighbors(node):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, distance+1))
    raise AssertionError("Disconnected graph")


class TestWings(unittest.TestCase):
    def test_gallery_topology(self):
        compiled = compile_corpus(synthetic(21, 6), layout="wings")
        self.assertEqual(compiled.prediction["rooms"], 10)
        self.assertEqual(compiled.prediction["galleries"], 3)
        self.assertEqual(compiled.prediction["collection_rooms"], 6)
        self.assertEqual(len(compiled.graph.edges), 9)
        analysis = analyze_graph(compiled.graph)
        self.assertTrue(analysis["tree"])
        self.assertLessEqual(analysis["maximum_degree"], 4)

    def test_subdivision_and_identity(self):
        index = synthetic(25, 1)
        default = compile_corpus(index)
        wings = compile_corpus(index, layout="wings", policy=wing_policy(6, 3))
        self.assertEqual(default.document_identifiers, wings.document_identifiers)
        self.assertEqual(wings.prediction["collection_rooms"], 5)
        self.assertEqual(wings.prediction["rooms"], 7)
        rooms = wings.wing_plan["galleries"][0]["wings"][0]["rooms"]
        self.assertEqual(len(rooms), 5)
        self.assertEqual(hops(wings.graph, rooms[0], rooms[-1]), 4)
        keys = [key for room in wings.allocations for _, shelf in room.shelves for key in shelf]
        self.assertEqual(sorted(keys), [record.key for record in index.records])
        self.assertTrue(all(len(room.document_keys) <= 6 for room in wings.allocations))
        self.assertTrue(all(len(shelf) <= 3 for room in wings.allocations for _, shelf in room.shelves))

    def test_affinity_uses_real_graph_distances(self):
        index = read_corpus("examples/corpus/cartography.json")
        baseline = compile_corpus(index, layout="wings")
        optimized = compile_corpus(index, layout="wings", lexical_order=True)
        report = optimized.cartography
        pairs = report["relationships"]
        weight = fsum(p["affinity"] for p in pairs)
        self.assertGreater(weight, 0)
        for graph, key in (
            (baseline.graph, "before_mean_hops"),
            (optimized.graph, "after_mean_hops"),
        ):
            mean = fsum(p["affinity"] * hops(graph, *p["rooms"]) for p in pairs)/weight
            self.assertAlmostEqual(mean, report[key])
        self.assertLess(report["after_mean_hops"], report["before_mean_hops"])
        self.assertLessEqual(report["swap_evaluations"], 512)
        self.assertLessEqual(report["accepted_swaps"], 8)
        self.assertEqual(baseline.allocations, optimized.allocations)
        self.assertEqual(baseline.document_identifiers, optimized.document_identifiers)

    def test_deterministic(self):
        index = synthetic(100, 6)
        forward = compile_corpus(index, layout="wings", lexical_order=True)
        reverse = compile_corpus(CorpusIndex(reversed(index.records)), layout="wings", lexical_order=True)
        self.assertEqual(forward.wing_plan, reverse.wing_plan)
        self.assertEqual(forward.cartography, reverse.cartography)
        self.assertEqual(forward.graph.manifest(), reverse.graph.manifest())

    def test_physical_scene(self):
        compiled = compile_corpus(synthetic(200, 6), layout="wings", lexical_order=True)
        realized = realize_corpus(compiled, agent=AGENT_PROFILES["pedestrian"])
        scene = build_scene(realized)
        self.assertEqual(scene["statistics"]["rooms"], 22)
        self.assertEqual(scene["statistics"]["corridors"], 21)
        self.assertEqual(scene["statistics"]["books"], 200)
        self.assertEqual(scene["wing_plan"], compiled.wing_plan)
        self.assertEqual(len(scene["navigation"]["nodes"]), 22)
        positions = realized.realization.assembly.placements
        # The west and east wings extend away from the gallery spine.
        for gallery in compiled.wing_plan["galleries"]:
            x, y, _ = positions[gallery["name"]].point((0, 0, 0))
            for wing in gallery["wings"]:
                previous_x = x
                for room in wing["rooms"]:
                    rx, ry, _ = positions[room].point((0, 0, 0))
                    self.assertAlmostEqual(ry, y)
                    if wing["side"] == "west":
                        self.assertLess(rx, previous_x)
                    else:
                        self.assertGreater(rx, previous_x)
                    previous_x = rx

    def test_room_budget_and_shortcut_limit(self):
        with self.assertRaisesRegex(CorpusError, "room budget"):
            compile_corpus(synthetic(21, 21), layout="wings")
        limit = compile_corpus(synthetic(30, 1), layout="wings", policy=wing_policy(1, 1))
        self.assertEqual(limit.prediction["rooms"], 32)
        scene = build_scene(realize_corpus(limit, agent=AGENT_PROFILES["pedestrian"]))
        self.assertEqual(scene["statistics"]["rooms"], 32)
        with self.assertRaisesRegex(CorpusError, "at most 16"):
            realize_corpus(limit, semantic_connections=True)
        for room, shelf in ((0, 6), (61, 6), (12, 0), (12, 21), (60, 1)):
            with self.assertRaises(CorpusError):
                wing_policy(room, shelf)

    def test_semantic_shortcuts_in_wings(self):
        compiled = compile_corpus(
            read_corpus("examples/corpus/cartography.json"),
            layout="wings", lexical_order=True,
        )
        realized = realize_corpus(
            compiled, agent=AGENT_PROFILES["pedestrian"],
            semantic_connections=True,
        )
        report = realized.connectivity
        self.assertGreater(report["cycles_added"], 0)
        self.assertLess(report["after_mean_hops"], report["before_mean_hops"])
        scene = build_scene(realized)
        self.assertEqual(scene["statistics"]["corridors"], 9 + report["cycles_added"])
        self.assertEqual(scene["statistics"]["books"], 6)

    def test_default_layout(self):
        index = synthetic(21, 6)
        default = compile_corpus(index)
        explicit = compile_corpus(index, layout="tree")
        self.assertIsNone(default.wing_plan)
        self.assertEqual(default.manifest(), explicit.manifest())
        self.assertEqual(default.prediction["rooms"], 7)

    def test_custom_portal_validation(self):
        graph = compile_corpus(synthetic(2, 2), layout="wings").graph
        with self.assertRaises(RealizationError):
            realize_tree(graph, "entrance", portal_assignments={})


if __name__ == "__main__":
    unittest.main()

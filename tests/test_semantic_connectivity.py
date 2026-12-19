import unittest
from unittest.mock import patch

from morphogenesis.architecture.consolidation import consolidate_assembly
from morphogenesis.architecture.connections import world_portal
from morphogenesis.architecture.routed_corridor import RoutedCorridor
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.corpus.records import CorpusError
from morphogenesis.spatial.admissibility import AGENT_PROFILES
from morphogenesis.spatial.analysis import analyze_graph
from morphogenesis.spatial.navigability import build_navigation_graph
from morphogenesis.viewer.scene import build_scene


class TestSemanticConnectivity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = AGENT_PROFILES["pedestrian"]
        cls.compiled = compile_corpus(
            read_corpus("examples/corpus/cartography.json"), lexical_order=True
        )
        cls.base = realize_corpus(cls.compiled, agent=cls.agent)
        cls.expanded = realize_corpus(
            cls.compiled, agent=cls.agent, semantic_connections=True
        )

    def test_cycle_and_objective(self):
        report = self.expanded.connectivity
        self.assertEqual(report["cycles_added"], 2)
        self.assertEqual(report["initial_corridors"], 6)
        self.assertEqual(report["final_corridors"], 8)
        self.assertAlmostEqual(report["after_mean_hops"], 1)
        self.assertLess(report["after_mean_hops"], report["before_mean_hops"])
        self.assertTrue(analyze_graph(self.compiled.graph)["tree"])
        graph = analyze_graph(self.expanded.realization.graph)
        self.assertEqual(len(self.expanded.realization.graph.edges), 8)
        self.assertFalse(graph["tree"])

    def test_preserved_positions_and_furnishings(self):
        a = self.base.realization.assembly
        b = self.expanded.realization.assembly
        self.assertEqual(a.placements, b.placements)
        for name, room in self.base.furnished_rooms.items():
            self.assertEqual(room.furnishings, self.expanded.furnished_rooms[name].furnishings)
            original = set(room.room.portals)
            self.assertTrue(original <= set(b.rooms[name].portals))
        self.assertEqual(self.base.compiled.semantics.manifest(),
                         self.expanded.compiled.semantics.manifest())
        self.assertEqual(a.corridors.keys() - b.corridors.keys(), set())

    def test_routed_endpoints_and_navigation(self):
        a = self.expanded.realization.assembly
        navigation = build_navigation_graph(a, self.agent)
        self.assertEqual(len(navigation.edges), 8)
        self.assertFalse(navigation.rejected)
        for connection in a.corridor_connections:
            name = connection["corridor"]
            c = a.corridors[name]
            if not isinstance(c, RoutedCorridor):
                continue
            self.assertEqual(c.bends, 1)
            for side, point in zip(("source", "destination"), (c.points[0], c.points[-1])):
                room, portal = connection[side]
                frame = world_portal(a.rooms[room], a.rooms[room].get_portal(portal),
                                     a.placements[room])
                for actual, expected in zip(point, frame["position"][:2]):
                    self.assertAlmostEqual(actual, expected)

    def test_geometry_and_scene(self):
        result = consolidate_assembly(self.expanded.realization.assembly)
        self.assertGreater(len(result.faces), 0)
        scene = build_scene(self.expanded)
        self.assertEqual(scene["statistics"]["corridors"], 8)
        self.assertEqual(scene["statistics"]["books"], 6)
        self.assertEqual(len(scene["navigation"]["edges"]), 8)
        self.assertEqual(len(scene["wayfinding"]["portals"]), 16)
        self.assertEqual(sum("path" in c for c in scene["corridors"]), 2)
        self.assertEqual(scene["semantic_connectivity"], self.expanded.connectivity)

    def test_budget_zero_preserves_mesh(self):
        result = realize_corpus(self.compiled, agent=self.agent,
                                semantic_connections=True, max_shortcuts=0)
        self.assertEqual(result.mesh(), self.base.mesh())
        self.assertEqual(result.connectivity["cycles_added"], 0)
        with self.assertRaises(CorpusError):
            realize_corpus(self.compiled, agent=self.agent,
                           semantic_connections=True, max_shortcuts=4)

    def test_rejected_routes_are_transactional(self):
        with patch("morphogenesis.corpus.connectivity.feasible_routes", return_value=[]):
            result = realize_corpus(self.compiled, agent=self.agent,
                                    semantic_connections=True)
        self.assertEqual(result.connectivity["cycles_added"], 0)
        self.assertTrue(result.connectivity["rejected"])
        self.assertEqual(result.mesh(), self.base.mesh())
        self.assertEqual(result.realization.assembly.rooms,
                         self.base.realization.assembly.rooms)

    def test_failed_consolidation_is_transactional(self):
        with patch("morphogenesis.corpus.connectivity.consolidate_assembly",
                   side_effect=ValueError("cell budget")):
            result = realize_corpus(self.compiled, agent=self.agent,
                                    semantic_connections=True)
        self.assertEqual(result.connectivity["cycles_added"], 0)
        self.assertEqual(result.mesh(), self.base.mesh())
        self.assertTrue(all(r["reason"] == "consolidation_rejected"
                            for r in result.connectivity["rejected"]))

    def test_determinism(self):
        again = realize_corpus(self.compiled, agent=self.agent, semantic_connections=True)
        self.assertEqual(self.expanded.connectivity, again.connectivity)
        self.assertEqual(build_scene(self.expanded), build_scene(again))


if __name__ == "__main__":
    unittest.main()

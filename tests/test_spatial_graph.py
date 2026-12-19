import unittest
import json

from morphogenesis.spatial.graph import (
    SpatialGraph,
    SpatialNode,
    SpatialEdge,
)

from morphogenesis.spatial.analysis import (
    analyze_graph,
    breadth_first_tree,
    shortest_path,
)

from morphogenesis.spatial.planning import (
    plan_tree,
)

from morphogenesis.spatial.catalogue import (
    linear_index,
    disciplinary_library,
    mathematical_archive,
    cyclic_gallery,
)


class TestSpatialGraph(unittest.TestCase):

    def test_duplicate_node(self):
        graph = SpatialGraph()

        graph.add_node(SpatialNode("a"))

        with self.assertRaises(ValueError):
            graph.add_node(SpatialNode("a"))

    def test_unknown_endpoint(self):
        graph = SpatialGraph()

        graph.add_node(SpatialNode("a"))

        with self.assertRaises(ValueError):
            graph.add_edge(
                SpatialEdge("a","b")
            )

        self.assertEqual(len(graph.edges),0)

    def test_duplicate_edge(self):
        graph = SpatialGraph()

        graph.add_node(SpatialNode("a"))
        graph.add_node(SpatialNode("b"))

        graph.add_edge(SpatialEdge("a","b"))

        with self.assertRaises(ValueError):
            graph.add_edge(
                SpatialEdge("b","a")
            )

        self.assertEqual(len(graph.edges),1)

    def test_self_connection(self):
        with self.assertRaises(ValueError):
            SpatialEdge("a","a")

    def test_linear_graph(self):
        report = analyze_graph(linear_index())

        self.assertTrue(report["tree"])
        self.assertEqual(report["vertices"],5)
        self.assertEqual(report["edges"],4)
        self.assertEqual(report["cycle_rank"],0)
        self.assertEqual(len(report["leaves"]),2)

    def test_radial_graph(self):
        report = analyze_graph(
            disciplinary_library()
        )

        self.assertTrue(report["tree"])
        self.assertEqual(report["maximum_degree"],4)
        self.assertEqual(len(report["leaves"]),4)

        self.assertEqual(
            report["junctions"],
            ["entrance"],
        )

    def test_disconnected_graph(self):
        graph = SpatialGraph()

        graph.add_node(SpatialNode("a"))
        graph.add_node(SpatialNode("b"))

        report = analyze_graph(graph)

        self.assertFalse(report["connected"])
        self.assertEqual(report["components"],2)

        self.assertIsNone(
            shortest_path(graph,"a","b")
        )

        with self.assertRaises(ValueError):
            plan_tree(graph,"a")

    def test_cyclic_graph(self):
        graph = cyclic_gallery()
        report = analyze_graph(graph)

        self.assertTrue(report["connected"])
        self.assertFalse(report["acyclic"])
        self.assertEqual(report["cycle_rank"],1)

        with self.assertRaises(ValueError):
            plan_tree(graph,"entrance")

    def test_breadth_first_depth(self):
        tree = breadth_first_tree(
            mathematical_archive(),
            "entrance",
        )

        self.assertEqual(
            tree["depths"]["curvature"],
            3,
        )

        self.assertEqual(
            tree["unreachable"],
            [],
        )

    def test_shortest_path(self):
        path = shortest_path(
            mathematical_archive(),
            "manifolds",
            "linear_algebra",
        )

        self.assertEqual(
            path,
            [
                "manifolds",
                "topology",
                "geometry",
                "entrance",
                "algebra",
                "linear_algebra",
            ],
        )

    def test_manifest_roundtrip(self):
        graph = mathematical_archive()

        encoded = json.dumps(
            graph.manifest()
        )

        decoded = json.loads(encoded)

        restored = SpatialGraph.from_manifest(
            decoded
        )

        self.assertEqual(
            restored.manifest(),
            graph.manifest(),
        )

    def test_construction_plan(self):
        graph = mathematical_archive()

        plan = plan_tree(
            graph,
            "entrance",
        )

        constructed = {plan.root}

        for step in plan.steps:
            self.assertIn(
                step.source,
                constructed,
            )

            self.assertNotIn(
                step.destination,
                constructed,
            )

            constructed.add(
                step.destination
            )

        self.assertEqual(
            constructed,
            set(graph.nodes),
        )

        self.assertEqual(
            len(plan.steps),
            len(graph.nodes)-1,
        )


if __name__ == "__main__":
    unittest.main()

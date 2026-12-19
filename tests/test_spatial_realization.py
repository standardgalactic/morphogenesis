import json
import unittest

from morphogenesis.spatial.graph import (
    SpatialGraph,
    SpatialNode,
    SpatialEdge,
)

from morphogenesis.spatial.catalogue import (
    linear_index,
    disciplinary_library,
    mathematical_archive,
    cyclic_gallery,
)

from morphogenesis.spatial.realization import (
    RealizationError,
    realize_tree,
)


class SpatialRealizationTests(unittest.TestCase):

    def test_linear_realization(self):
        graph = linear_index()
        result = realize_tree(graph, "entrance")

        self.assertEqual(len(result.assembly.rooms), 5)
        self.assertEqual(len(result.assembly.corridors), 4)

    def test_radial_realization(self):
        graph = disciplinary_library()
        result = realize_tree(graph, "entrance")

        self.assertEqual(len(result.assembly.rooms), 5)
        self.assertEqual(len(result.assembly.corridors), 4)

        walls = result.portal_assignments["entrance"].values()
        self.assertEqual(len(set(walls)), 4)

    def test_mathematical_archive(self):
        graph = mathematical_archive()
        result = realize_tree(graph, "entrance")

        self.assertEqual(len(result.assembly.rooms), 9)
        self.assertEqual(len(result.assembly.corridors), 8)

    def test_deterministic_realization(self):
        graph = mathematical_archive()

        first = realize_tree(graph, "entrance")
        second = realize_tree(graph, "entrance")

        self.assertEqual(first.manifest(), second.manifest())
        self.assertEqual(first.mesh(), second.mesh())

    def test_graph_preservation(self):
        graph = mathematical_archive()
        result = realize_tree(graph, "entrance")

        self.assertEqual(
            result.manifest()["graph"],
            graph.manifest(),
        )

    def test_serializable_manifest(self):
        result = realize_tree(linear_index(), "entrance")

        encoded = json.dumps(result.manifest())
        decoded = json.loads(encoded)

        self.assertIn("graph", decoded)
        self.assertIn("assembly", decoded)
        self.assertIn("portal_assignments", decoded)

    def test_mesh_generation(self):
        result = realize_tree(linear_index(), "entrance")
        vertices, faces = result.mesh()

        self.assertGreater(len(vertices), 0)
        self.assertGreater(len(faces), 0)

        self.assertTrue(
            all(
                0 <= index < len(vertices)
                for face in faces
                for index in face
            )
        )

    def test_cycle_rejected(self):
        with self.assertRaises(RealizationError):
            realize_tree(cyclic_gallery(), "entrance")

    def test_excessive_degree_rejected(self):
        graph = SpatialGraph()
        graph.add_node(SpatialNode("root"))

        for index in range(5):
            name = f"child_{index}"
            graph.add_node(SpatialNode(name))
            graph.add_edge(SpatialEdge("root", name))

        with self.assertRaises(RealizationError):
            realize_tree(graph, "root")

    def test_oversized_portal_rejected(self):
        graph = SpatialGraph()

        graph.add_node(SpatialNode("root"))
        graph.add_node(SpatialNode("child"))

        graph.add_edge(
            SpatialEdge("root", "child", width=20.0)
        )

        with self.assertRaises(RealizationError):
            realize_tree(graph, "root")

    def test_single_room(self):
        graph = SpatialGraph()
        graph.add_node(SpatialNode("root"))

        result = realize_tree(graph, "root")

        self.assertEqual(len(result.assembly.rooms), 1)
        self.assertEqual(len(result.assembly.corridors), 0)

    def test_node_limit(self):
        with self.assertRaises(RealizationError):
            realize_tree(
                mathematical_archive(),
                "entrance",
                max_nodes=4,
            )


if __name__ == "__main__":
    unittest.main()

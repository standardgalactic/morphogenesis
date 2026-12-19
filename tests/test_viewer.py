import unittest

from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.scene import build_scene


class TestViewer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.compiled = compile_corpus(
            read_corpus("examples/corpus/research.json"),
            namespace="flyxion",
        )
        cls.realized = realize_corpus(cls.compiled)
        cls.scene = build_scene(cls.realized)

    def test_scene_dimensions(self):
        stats = self.scene["statistics"]

        self.assertEqual(stats["rooms"], 3)
        self.assertEqual(stats["corridors"], 2)
        self.assertEqual(stats["furnishings"], 2)
        self.assertEqual(stats["documents"], 4)

    def test_triangle_indices(self):
        for mesh in self.scene["meshes"]:
            count = len(mesh["vertices"])

            for triangle in mesh["triangles"]:
                self.assertEqual(len(set(triangle)), 3)

                for index in triangle:
                    self.assertTrue(0 <= index < count)

    def test_document_conservation(self):
        expected = set(self.compiled.document_identifiers.values())

        actual = {
            doc["identifier"]
            for doc in self.scene["documents"]
        }

        self.assertEqual(expected, actual)

    def test_furnishing_bindings(self):
        furnishings = {
            (item["room"], item["name"])
            for item in self.scene["furnishings"]
        }

        for doc in self.scene["documents"]:
            self.assertIn(
                (doc["room"], doc["furnishing"]),
                furnishings,
            )

    def test_navigation(self):
        self.assertEqual(
            len(self.scene["navigation"]["edges"]),
            2,
        )

    def test_fingerprint(self):
        self.assertEqual(
            self.scene["semantic_fingerprint"],
            self.compiled.semantics.manifest()["fingerprint"],
        )

    def test_determinism(self):
        self.assertEqual(
            self.scene,
            build_scene(self.realized),
        )

    def test_triangle_budget(self):
        with self.assertRaises(ValueError):
            build_scene(self.realized, max_triangles=1)


if __name__ == "__main__":
    unittest.main()

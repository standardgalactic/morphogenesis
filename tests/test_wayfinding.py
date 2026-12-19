import math
import unittest
from types import SimpleNamespace
from collections import Counter

from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.scene import build_scene
from morphogenesis.viewer.wayfinding import build_wayfinding, sign_quad, room_titles


class TestWayfinding(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        compiled = compile_corpus(
            read_corpus("examples/corpus/research.json"),
            namespace="flyxion",
        )
        cls.realized = realize_corpus(compiled)
        cls.scene = build_scene(cls.realized)
        cls.data = cls.scene["wayfinding"]

    def test_sign_count(self):
        self.assertEqual(
            Counter(s["kind"] for s in self.data["signs"]),
            {"portal": 4, "shelf": 2},
        )

    def test_portal_correspondence(self):
        edges = self.scene["navigation"]["edges"]

        expected = {
            pair for e in edges for pair in
            ((e["source"], e["destination"]),
             (e["destination"], e["source"]))
        }

        actual = {
            (p["room"], p["destination"])
            for p in self.data["portals"]
        }

        self.assertEqual(actual, expected)

    def test_portal_location(self):
        assembly = self.realized.realization.assembly
        signs = {s["id"]: s for s in self.data["signs"]}

        for p in self.data["portals"]:
            room = assembly.rooms[p["room"]]
            portal = room.get_portal(p["portal"])
            sign = signs[p["sign"]]

            for point in sign["quad"]:
                self.assertGreater(point[2], portal.sill + portal.height)
                self.assertLess(point[2], room.height)

            self.assertEqual(sign["destination"], p["destination"])

    def test_sign_orientation(self):
        for sign in self.data["signs"]:
            a, b, c, d = sign["quad"]

            u = [b[i] - a[i] for i in range(3)]
            v = [d[i] - a[i] for i in range(3)]

            normal = (
                u[1]*v[2] - u[2]*v[1],
                u[2]*v[0] - u[0]*v[2],
                u[0]*v[1] - u[1]*v[0],
            )

            self.assertGreater(
                sum(a*b for a,b in zip(normal, sign["normal"])),
                0,
            )

            self.assertAlmostEqual(math.hypot(*sign["normal"]), 1)

    def test_shelf_correspondence(self):
        expected = Counter(
            (d["room"], d["furnishing"])
            for d in self.scene["documents"]
        )

        actual = {
            (s["room"], s["furnishing"]): s["count"]
            for s in self.data["signs"]
            if s["kind"] == "shelf"
        }

        self.assertEqual(expected, actual)

    def test_determinism(self):
        self.assertEqual(
            self.data,
            build_wayfinding(self.realized),
        )

    def test_proxy_invariance(self):
        proxy = build_scene(self.realized, detailed=False)

        self.assertEqual(self.data, proxy["wayfinding"])
        self.assertEqual(self.scene["collision"], proxy["collision"])
        self.assertEqual(self.scene["navigation"], proxy["navigation"])

    def test_quad_dimensions(self):
        a, b, c, d = sign_quad((0, 0, 0), (0, -1, 0), 2, 0.3)

        self.assertAlmostEqual(math.dist(a, b), 2)
        self.assertAlmostEqual(math.dist(b, c), 0.3)


    def test_contextual_shelf_labels(self):
        shelves = [
            s for s in self.data["signs"]
            if s["kind"] == "shelf"
        ]

        self.assertEqual(len({s["context"] for s in shelves}), 2)

    def test_repeated_room_titles(self):
        nodes = {
            "a": SimpleNamespace(content="Mathematics"),
            "b": SimpleNamespace(content="Mathematics"),
        }

        realized = SimpleNamespace(
            compiled=SimpleNamespace(
                graph=SimpleNamespace(nodes=nodes)
            )
        )

        self.assertEqual(room_titles(realized), {
            "a": "Mathematics / Room 1",
            "b": "Mathematics / Room 2",
        })


if __name__ == "__main__":
    unittest.main()

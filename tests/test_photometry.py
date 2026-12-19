import unittest

from copy import deepcopy

from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.scene import build_scene
from morphogenesis.rendering.plan import (
    build_photometric_plan,
    camera_clear,
)


class TestPhotometry(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        compiled = compile_corpus(
            read_corpus("examples/corpus/research.json"),
            namespace="flyxion",
        )

        cls.realized = realize_corpus(compiled)
        cls.scene = build_scene(cls.realized)

        cls.plan = build_photometric_plan(
            cls.realized,
            cls.scene,
        )

    def test_camera_coverage(self):
        self.assertEqual(
            {c["room"] for c in self.plan["cameras"]},
            {r["name"] for r in self.scene["rooms"]},
        )

    def test_camera_clearance(self):
        rooms = {
            r["name"]: r
            for r in self.scene["rooms"]
        }

        for camera in self.plan["cameras"]:
            self.assertTrue(camera_clear(
                rooms[camera["room"]],
                self.scene["collision"]["obstacles"],
                camera["position"],
            ))

            self.assertNotEqual(
                camera["position"],
                camera["target"],
            )

    def test_light_containment(self):
        assembly = self.realized.realization.assembly

        for light in self.plan["lights"]:
            name = light["space"]
            x,y,z = light["position"]

            if light["kind"] == "room":
                entity = assembly.rooms[name]
                spaces = self.scene["rooms"]
            else:
                entity = assembly.corridors[name]
                spaces = self.scene["corridors"]

            a,b,c,d = next(
                space["bounds"] for space in spaces
                if space["name"] == name
            )

            self.assertTrue(a < x < c and b < y < d)
            self.assertTrue(0 < z < entity.height)
            self.assertGreater(light["power"], 0)

    def test_light_coverage(self):
        self.assertEqual(
            {light["space"] for light in self.plan["lights"]},
            {
                r["name"]
                for r in self.scene["rooms"] + self.scene["corridors"]
            },
        )

    def test_budget(self):
        with self.assertRaises(ValueError):
            build_photometric_plan(
                self.realized,
                self.scene,
                max_lights=1,
            )

    def test_determinism(self):
        self.assertEqual(
            self.plan,
            build_photometric_plan(
                self.realized,
                self.scene,
            ),
        )

    def test_invariance(self):
        before = deepcopy(self.scene)

        build_photometric_plan(self.realized, self.scene)

        self.assertEqual(before, self.scene)

        self.assertEqual(
            self.plan["semantic_fingerprint"],
            self.scene["semantic_fingerprint"],
        )


if __name__ == "__main__":
    unittest.main()

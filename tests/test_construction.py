import unittest

from math import pi

from morphogenesis.geometry.profiles import rectangle
from morphogenesis.operators.extrusion import extrude
from morphogenesis.operators.revolution import revolve
from morphogenesis.operators.transforms import rotate_z
from morphogenesis.operators.composition import concatenate

from morphogenesis.architecture.primitives import (
    ARCHITECTURE,
    block,
)

from morphogenesis.topology.analysis import analyze_topology

from morphogenesis.differential.measurements import (
    surface_area,
    signed_volume,
)


class TestConstruction(unittest.TestCase):

    def test_rectangular_prism(self):
        vertices, faces = extrude(
            rectangle(2, 3),
            height=4,
        )

        self.assertEqual(len(vertices), 8)
        self.assertEqual(len(faces), 6)

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            24.0,
        )

        self.assertAlmostEqual(
            surface_area(vertices, faces),
            52.0,
        )

    def test_extrusion_topology(self):
        vertices, faces = block()

        report = analyze_topology(vertices, faces)

        self.assertTrue(report["manifold"])
        self.assertTrue(report["closed"])
        self.assertEqual(report["genus"], 0)

    def test_cylinder_volume(self):
        vertices, faces = revolve(
            [(1, 0), (1, 2)],
            segments=128,
        )

        volume = signed_volume(vertices, faces)

        self.assertLess(
            abs(volume - 2*pi)/(2*pi),
            0.001,
        )

    def test_rotation_invariance(self):
        vertices, faces = block(2, 3, 4)

        rotated = rotate_z(vertices, 0.731)

        self.assertAlmostEqual(
            surface_area(vertices, faces),
            surface_area(rotated, faces),
        )

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            signed_volume(rotated, faces),
        )

    def test_composition(self):
        mesh = block()

        vertices, faces = concatenate([mesh, mesh])

        report = analyze_topology(vertices, faces)

        self.assertEqual(
            report["connected_components"], 2
        )

        self.assertEqual(
            report["euler_characteristic"], 4
        )

    def test_architectural_catalogue(self):
        for name, generator in ARCHITECTURE.items():
            with self.subTest(asset=name):
                vertices, faces = generator()

                report = analyze_topology(
                    vertices, faces
                )

                self.assertTrue(report["manifold"])
                self.assertTrue(report["closed"])


if __name__ == "__main__":
    unittest.main()

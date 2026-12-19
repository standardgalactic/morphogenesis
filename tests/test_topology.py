import unittest

from morphogenesis.geometry.surfaces import SURFACES
from morphogenesis.geometry.nonorientable import NONORIENTABLE
from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.topology.analysis import analyze_topology


class TestTopology(unittest.TestCase):

    def test_surface_classification(self):
        generators = {
            **SURFACES,
            **NONORIENTABLE,
            "sphere": uv_sphere,
        }

        expected = {
            "sphere": (2, 0, True, 0, None),
            "torus": (0, 0, True, 1, None),
            "helicoid": (1, 1, True, 0, None),
            "catenoid": (0, 2, True, 0, None),
            "enneper": (1, 1, True, 0, None),
            "hyperbolic_paraboloid": (1, 1, True, 0, None),
            "mobius": (0, 1, False, None, 1),
            "klein_bottle": (0, 0, False, None, 2),
        }

        for name, generator in generators.items():
            with self.subTest(surface=name):
                vertices, faces = generator()
                report = analyze_topology(vertices, faces)

                self.assertTrue(report["manifold"])
                self.assertEqual(report["connected_components"], 1)

                actual = (
                    report["euler_characteristic"],
                    report["boundary_components"],
                    report["orientable"],
                    report["genus"],
                    report["crosscaps"],
                )

                self.assertEqual(actual, expected[name])

    def test_nonmanifold_edge(self):
        vertices = [
            (0, 0, 0),
            (1, 0, 0),
            (0, 1, 0),
            (0, -1, 0),
            (0, 0, 1),
        ]

        faces = [
            (0, 1, 2),
            (1, 0, 3),
            (0, 1, 4),
        ]

        report = analyze_topology(vertices, faces)

        self.assertFalse(report["manifold"])
        self.assertEqual(report["nonmanifold_edges"], 1)

    def test_nonmanifold_vertex(self):
        vertices = [
            (0, 0, 0),
            (1, 0, 0),
            (0, 1, 0),
            (-1, 0, 0),
            (0, -1, 0),
        ]

        faces = [
            (0, 1, 2),
            (0, 3, 4),
        ]

        report = analyze_topology(vertices, faces)

        self.assertFalse(report["manifold"])
        self.assertEqual(report["nonmanifold_edges"], 0)
        self.assertEqual(report["nonmanifold_vertices"], 1)


if __name__ == "__main__":
    unittest.main()

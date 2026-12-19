import unittest

from math import sin, tau

from morphogenesis.geometry.profiles import (
    circle,
    rectangle,
)

from morphogenesis.geometry.paths import line

from morphogenesis.operators.hollow_sweep import (
    hollow_sweep,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)

from morphogenesis.differential.measurements import (
    signed_volume,
    surface_area,
)

from morphogenesis.architecture.hollow_forms import (
    HOLLOW_FORMS,
)


class TestHollowSweep(unittest.TestCase):

    def test_polygonal_conduit_volume(self):
        n = 32
        radius = 2.0
        ratio = 0.75
        length = 5.0

        vertices, faces = hollow_sweep(
            circle(radius, n),
            line(
                (0, 0, 0),
                (0, 0, length),
                segments=4,
            ),
            inner_ratio=ratio,
        )

        outer_area = (
            n*radius**2*sin(tau/n)/2
        )

        expected = (
            outer_area*(1-ratio**2)*length
        )

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            expected,
            places=9,
        )

    def test_rectangular_volume(self):
        vertices, faces = hollow_sweep(
            rectangle(4, 3),
            [(0,0,0), (0,0,5)],
            inner_ratio=0.5,
        )

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            45.0,
        )

    def test_rectangular_surface_area(self):
        vertices, faces = hollow_sweep(
            rectangle(4, 3),
            [(0,0,0), (0,0,5)],
            inner_ratio=0.5,
        )

        outer_walls = 14*5
        inner_walls = 7*5
        end_faces = 2*(12-3)

        expected = (
            outer_walls
            + inner_walls
            + end_faces
        )

        self.assertAlmostEqual(
            surface_area(vertices, faces),
            expected,
        )

    def test_closed_conduit_topology(self):
        vertices, faces = hollow_sweep(
            circle(1, 16),
            [(0,0,0), (0,0,3)],
        )

        report = analyze_topology(
            vertices, faces
        )

        self.assertTrue(report["manifold"])
        self.assertTrue(report["closed"])
        self.assertTrue(report["orientable"])
        self.assertEqual(report["genus"], 1)
        self.assertEqual(
            report["euler_characteristic"], 0
        )

    def test_uncapped_conduit(self):
        vertices, faces = hollow_sweep(
            circle(1, 16),
            [(0,0,0), (0,0,3)],
            capped=False,
        )

        report = analyze_topology(
            vertices, faces
        )

        self.assertTrue(report["manifold"])
        self.assertFalse(report["closed"])

        self.assertEqual(
            report["connected_components"], 2
        )

        self.assertEqual(
            report["boundary_components"], 4
        )

    def test_invalid_ratio(self):
        for ratio in (0, -1, 1, 2):
            with self.assertRaises(ValueError):
                hollow_sweep(
                    circle(),
                    [(0,0,0), (0,0,3)],
                    inner_ratio=ratio,
                )

    def test_hollow_catalogue(self):
        for name, generator in HOLLOW_FORMS.items():
            with self.subTest(asset=name):
                vertices, faces = generator()

                report = analyze_topology(
                    vertices, faces
                )

                self.assertTrue(report["manifold"])
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])

                self.assertEqual(
                    report["connected_components"], 1
                )

                self.assertEqual(
                    report["genus"], 1
                )

                self.assertGreater(
                    signed_volume(vertices, faces),
                    0,
                )


if __name__ == "__main__":
    unittest.main()

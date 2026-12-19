import unittest

from math import pi

from morphogenesis.geometry.frames import (
    parallel_transport_frames,
)

from morphogenesis.geometry.paths import (
    line,
    helix,
)

from morphogenesis.geometry.profiles import (
    rectangle,
    circle,
)

from morphogenesis.operators.sweep import sweep

from morphogenesis.differential.vector import (
    dot,
    norm,
)

from morphogenesis.differential.measurements import (
    signed_volume,
    surface_area,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)

from morphogenesis.architecture.swept_forms import (
    SWEPT_FORMS,
)


class TestSweep(unittest.TestCase):

    def test_orthonormal_frames(self):
        frames = parallel_transport_frames(
            helix(segments=32)
        )

        for t, n, b in frames:
            for vector in (t, n, b):
                self.assertAlmostEqual(
                    norm(vector), 1.0
                )

            for a, c in ((t,n), (t,b), (n,b)):
                self.assertAlmostEqual(
                    dot(a,c), 0.0
                )

    def test_straight_sweep(self):
        vertices, faces = sweep(
            rectangle(2, 3),
            line(
                (0,0,0),
                (0,0,4),
                segments=8,
            ),
        )

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            24.0,
        )

        self.assertAlmostEqual(
            surface_area(vertices, faces),
            52.0,
        )

    def test_open_sweep(self):
        vertices, faces = sweep(
            circle(1, 16),
            line((0,0,0), (0,0,2)),
            capped=False,
        )

        report = analyze_topology(
            vertices, faces
        )

        self.assertTrue(report["manifold"])
        self.assertFalse(report["closed"])
        self.assertEqual(
            report["boundary_components"], 2
        )

        self.assertEqual(
            report["euler_characteristic"], 0
        )

    def test_tapered_volume(self):
        vertices, faces = sweep(
            rectangle(2, 2),
            [(0,0,0), (0,0,3)],
            scales=[1.0, 0.5],
        )

        expected = 3/3 * (4 + 2 + 1)

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            expected,
        )

    def test_repeated_path_point(self):
        with self.assertRaises(ValueError):
            sweep(
                circle(),
                [(0,0,0), (0,0,0)],
            )

    def test_swept_catalogue(self):
        for name, generator in SWEPT_FORMS.items():
            with self.subTest(asset=name):
                vertices, faces = generator()

                report = analyze_topology(
                    vertices, faces
                )

                self.assertTrue(report["manifold"])
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])
                self.assertEqual(report["genus"], 0)


if __name__ == "__main__":
    unittest.main()

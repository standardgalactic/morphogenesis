import unittest

from morphogenesis.geometry.profiles import (
    circle,
    rectangle,
    signed_area,
)

from morphogenesis.geometry.paths import line

from morphogenesis.operators.resampling import (
    resample_profile,
)

from morphogenesis.operators.correspondence import (
    align_profile,
    interpolate_profiles,
)

from morphogenesis.operators.loft import loft

from morphogenesis.differential.measurements import (
    signed_volume,
    surface_area,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)

from morphogenesis.architecture.lofted_forms import (
    LOFTED_FORMS,
)


class TestLoft(unittest.TestCase):

    def test_resampling(self):
        profile = rectangle(2,2)
        sampled = resample_profile(profile, 32)

        self.assertEqual(len(sampled), 32)

        self.assertAlmostEqual(
            signed_area(sampled),
            4.0,
        )

    def test_cyclic_alignment(self):
        profile = circle(1,32)
        shifted = profile[7:] + profile[:7]

        self.assertEqual(
            align_profile(profile, shifted),
            profile,
        )

    def test_interpolation(self):
        a = rectangle(2,2)
        b = rectangle(4,4)

        middle = interpolate_profiles(
            a,b,0.5
        )

        self.assertAlmostEqual(
            signed_area(middle),
            9.0,
        )

    def test_constant_loft(self):
        profile = rectangle(2,2)

        vertices, faces = loft(
            [(0,profile),(1,profile)],
            line(
                (0,0,0),
                (0,0,3),
                segments=8,
            ),
            profile_points=4,
        )

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            12.0,
        )

        self.assertAlmostEqual(
            surface_area(vertices, faces),
            32.0,
        )

    def test_frustum_volume(self):
        vertices, faces = loft(
            [
                (0,rectangle(2,2)),
                (1,rectangle(4,4)),
            ],
            line(
                (0,0,0),
                (0,0,3),
                segments=8,
            ),
            profile_points=4,
        )

        self.assertAlmostEqual(
            signed_volume(vertices, faces),
            28.0,
        )

    def test_open_loft(self):
        vertices, faces = loft(
            [
                (0,circle()),
                (1,rectangle()),
            ],
            [(0,0,0),(0,0,3)],
            capped=False,
        )

        report = analyze_topology(
            vertices, faces
        )

        self.assertTrue(report["manifold"])

        self.assertEqual(
            report["boundary_components"],
            2,
        )

    def test_catalogue(self):
        for name, generator in LOFTED_FORMS.items():
            with self.subTest(asset=name):
                vertices, faces = generator()

                report = analyze_topology(
                    vertices, faces
                )

                self.assertTrue(report["manifold"])
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])
                self.assertEqual(report["genus"], 0)

                self.assertGreater(
                    signed_volume(vertices, faces),
                    0,
                )


if __name__ == "__main__":
    unittest.main()

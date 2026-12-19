import unittest

from math import sqrt

from morphogenesis.geometry.upright import (
    upright_frames,
)

from morphogenesis.geometry.profiles import (
    arched_profile,
)

from morphogenesis.geometry.paths import (
    line,
    cubic_bezier,
)

from morphogenesis.differential.vector import (
    dot,
    cross,
    norm,
)

from morphogenesis.operators.sweep import sweep

from morphogenesis.architecture.hollow_forms import (
    vaulted_tunnel,
    serpentine_tunnel,
)

from morphogenesis.architecture.shell_forms import (
    vaulted_corridor,
)

from morphogenesis.architecture.lofted_forms import (
    vaulted_transition,
)


class TestOrientation(unittest.TestCase):

    def test_northward_frame(self):
        frames = upright_frames([
            (0,0,0),
            (0,5,0),
        ])

        for tangent,horizontal,vertical in frames:
            self.assertEqual(
                vertical,
                (0,0,1),
            )

            self.assertEqual(
                cross(tangent,horizontal),
                vertical,
            )

    def test_horizontal_curvature(self):
        path = cubic_bezier(
            (0,0,0),
            (0,5,0),
            (5,5,0),
            (5,10,0),
            segments=32,
        )

        for tangent,horizontal,vertical in upright_frames(path):
            self.assertAlmostEqual(vertical[2],1)
            self.assertAlmostEqual(vertical[0],0)
            self.assertAlmostEqual(vertical[1],0)

    def test_inclined_frame(self):
        frames = upright_frames([
            (0,0,0),
            (0,5,5),
        ])

        for tangent,horizontal,vertical in frames:
            self.assertAlmostEqual(
                dot(tangent,vertical),
                0,
            )

            self.assertAlmostEqual(
                norm(vertical),
                1,
            )

            self.assertAlmostEqual(
                vertical[2],
                1/sqrt(2),
            )

    def test_vertical_rejection(self):
        with self.assertRaises(ValueError):
            upright_frames([
                (0,0,0),
                (0,0,5),
            ])

    def test_upright_sweep(self):
        vertices,faces = sweep(
            arched_profile(1.5,2,24),
            line(
                (0,0,0),
                (0,5,0),
                segments=8,
            ),
            frame_generator=upright_frames,
        )

        self.assertAlmostEqual(
            min(z for x,y,z in vertices),
            -1,
        )

        self.assertAlmostEqual(
            max(z for x,y,z in vertices),
            2.5,
        )

    def test_vaulted_assets(self):
        for generator in (
            vaulted_tunnel,
            serpentine_tunnel,
            vaulted_corridor,
            vaulted_transition,
        ):
            with self.subTest(asset=generator.__name__):
                vertices,faces = generator()

                minimum = min(
                    z for x,y,z in vertices
                )

                maximum = max(
                    z for x,y,z in vertices
                )

                self.assertGreater(
                    maximum,
                    abs(minimum),
                )


if __name__ == "__main__":
    unittest.main()

import unittest

from math import cos, pi

from morphogenesis.geometry.profiles import (
    rectangle,
    circle,
    star,
    signed_area,
)

from morphogenesis.geometry.paths import (
    line,
    circular_arc,
)

from morphogenesis.operators.offset import (
    inset_convex,
)

from morphogenesis.operators.shell import (
    shell_sweep,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)

from morphogenesis.differential.measurements import (
    signed_volume,
    surface_area,
)


class TestShell(unittest.TestCase):

    def test_rectangle_inset(self):
        inner = inset_convex(
            rectangle(4,3),
            0.2,
        )

        width = (
            max(x for x,y in inner)
            - min(x for x,y in inner)
        )

        height = (
            max(y for x,y in inner)
            - min(y for x,y in inner)
        )

        self.assertAlmostEqual(width, 3.6)
        self.assertAlmostEqual(height, 2.6)

        self.assertAlmostEqual(
            signed_area(inner),
            9.36,
        )

    def test_regular_polygon_inset(self):
        n = 32
        radius = 2.0
        thickness = 0.2

        inner = inset_convex(
            circle(radius,n),
            thickness,
        )

        expected_radius = (
            radius
            - thickness/cos(pi/n)
        )

        for x,y in inner:
            self.assertAlmostEqual(
                (x*x+y*y)**0.5,
                expected_radius,
            )

    def test_excessive_thickness(self):
        for thickness in (1.5, 1.6, 3.0):
            with self.assertRaises(ValueError):
                inset_convex(
                    rectangle(4,3),
                    thickness,
                )

    def test_concave_rejection(self):
        with self.assertRaises(ValueError):
            inset_convex(
                star(),
                0.1,
            )

    def test_reversed_winding(self):
        profile = rectangle(4,3)

        a = inset_convex(profile,0.2)

        b = inset_convex(
            list(reversed(profile)),
            0.2,
        )

        self.assertEqual(a,b)

    def test_shell_volume(self):
        vertices, faces = shell_sweep(
            rectangle(4,3),
            line(
                (0,0,0),
                (0,0,5),
                segments=4,
            ),
            thickness=0.2,
        )

        self.assertAlmostEqual(
            signed_volume(vertices,faces),
            13.2,
        )

    def test_shell_surface_area(self):
        vertices, faces = shell_sweep(
            rectangle(4,3),
            [(0,0,0),(0,0,5)],
            thickness=0.2,
        )

        expected = (
            14*5
            + 12.4*5
            + 2*(12-9.36)
        )

        self.assertAlmostEqual(
            surface_area(vertices,faces),
            expected,
        )

    def test_curved_shell_topology(self):
        vertices, faces = shell_sweep(
            circle(0.5,24),
            circular_arc(
                radius=3,
                angle=pi/2,
                segments=32,
            ),
            thickness=0.1,
        )

        report = analyze_topology(
            vertices,faces
        )

        self.assertTrue(report["manifold"])
        self.assertTrue(report["closed"])
        self.assertTrue(report["orientable"])
        self.assertEqual(report["genus"],1)


if __name__ == "__main__":
    unittest.main()

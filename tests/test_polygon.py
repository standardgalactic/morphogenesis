import unittest

from morphogenesis.operators.polygon import (
    triangulate_polygon,
    triangulate_planar_face,
    polygon_area,
)

from morphogenesis.geometry.profiles import star

from morphogenesis.architecture.primitives import (
    staircase,
)

from morphogenesis.differential.vector import (
    triangle_area,
)


class TestPolygon(unittest.TestCase):

    def check_polygon(self, points):
        triangles = triangulate_polygon(points)

        self.assertEqual(
            len(triangles),
            len(points)-2,
        )

        area = sum(
            polygon_area([points[i] for i in t])
            for t in triangles
        )

        self.assertAlmostEqual(
            area,
            polygon_area(points),
            places=10,
        )

    def test_convex(self):
        self.check_polygon([
            (0, 0),
            (2, 0),
            (2, 2),
            (0, 2),
        ])

    def test_concave(self):
        self.check_polygon([
            (0, 0),
            (3, 0),
            (3, 1),
            (1, 1),
            (1, 3),
            (0, 3),
        ])

    def test_star(self):
        self.check_polygon(star(points=7))

    def test_reversed_winding(self):
        self.check_polygon(
            list(reversed(star(points=7)))
        )

    def test_scale_invariance(self):
        points = star(points=7)
        reference = triangulate_polygon(points)

        for factor in (0.001, 0.1, 10, 1000):
            scaled = [
                (factor*x, factor*y)
                for x, y in points
            ]

            self.assertEqual(
                triangulate_polygon(scaled),
                reference,
            )

    def test_staircase_caps(self):
        vertices, faces = staircase(
            width=1.2,
            tread=0.3,
            rise=0.18,
            steps=12,
        )

        expected = (
            0.3 * 0.18 * 12 * 13 / 2
        )

        for face in faces[-2:]:
            triangles = triangulate_planar_face(
                vertices,
                face,
            )

            area = sum(
                triangle_area(
                    vertices[a],
                    vertices[b],
                    vertices[c],
                )
                for a, b, c in triangles
            )

            self.assertAlmostEqual(
                area,
                expected,
                places=10,
            )


if __name__ == "__main__":
    unittest.main()

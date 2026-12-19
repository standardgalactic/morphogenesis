import unittest

from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.geometry.surfaces import torus
from morphogenesis.operators.triangulation import triangulate


class TestTriangulation(unittest.TestCase):

    def test_scale_invariance(self):
        for generator in (uv_sphere, torus):
            vertices, faces = generator()
            original = triangulate(vertices, faces)

            for factor in (0.001, 0.1, 3.0, 10.0, 1000.0):
                with self.subTest(
                    generator=generator.__name__,
                    scale=factor,
                ):
                    scaled = [
                        tuple(factor * x for x in vertex)
                        for vertex in vertices
                    ]

                    self.assertEqual(
                        original,
                        triangulate(scaled, faces),
                    )

    def test_quad_triangle_count(self):
        vertices = [
            (0, 0, 0),
            (1, 0, 0),
            (1, 1, 0),
            (0, 1, 0),
        ]

        faces = [(0, 1, 2, 3)]

        triangles = triangulate(vertices, faces)

        self.assertEqual(len(triangles), 2)

    def test_deterministic_tie(self):
        vertices = [
            (0, 0, 0),
            (1, 0, 0),
            (1, 1, 0),
            (0, 1, 0),
        ]

        self.assertEqual(
            triangulate(vertices, [(0, 1, 2, 3)]),
            [(0, 1, 2), (0, 2, 3)],
        )


if __name__ == "__main__":
    unittest.main()

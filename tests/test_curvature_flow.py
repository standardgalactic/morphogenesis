import unittest
from math import sqrt

from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.geometry.surfaces import helicoid

from morphogenesis.dynamics.curvature_flow import (
    curvature_flow,
)

from morphogenesis.differential.measurements import (
    mean_radius,
    signed_volume,
)

from morphogenesis.differential.laplacian import (
    cotangent_laplacian,
)


class TestCurvatureFlow(unittest.TestCase):

    def test_sphere_contracts(self):
        vertices, faces = uv_sphere(nu=16, nv=8)

        result = curvature_flow(
            vertices,
            faces,
            duration=0.01,
        )

        self.assertTrue(result["completed"])

        radius = mean_radius(result["vertices"])

        self.assertLess(radius, 1.0)

        self.assertLess(
            abs(radius - sqrt(0.96)),
            0.02,
        )

    def test_area_decreases(self):
        vertices, faces = uv_sphere(nu=16, nv=8)

        result = curvature_flow(
            vertices,
            faces,
            duration=0.01,
        )

        history = result["history"]

        self.assertLess(
            history[-1]["area"],
            history[0]["area"],
        )

    def test_volume_preservation(self):
        vertices, faces = uv_sphere(nu=16, nv=8)

        original = signed_volume(vertices, faces)

        result = curvature_flow(
            vertices,
            faces,
            duration=0.01,
            preserve_volume=True,
        )

        final = signed_volume(
            result["vertices"],
            result["faces"],
        )

        self.assertAlmostEqual(
            original,
            final,
            places=9,
        )

    def test_fixed_boundary(self):
        vertices, faces = helicoid(nu=16, nv=8)

        operator = cotangent_laplacian(vertices, faces)

        result = curvature_flow(
            vertices,
            faces,
            duration=0.001,
            fixed_boundary=True,
        )

        for index in operator["boundary"]:
            self.assertEqual(
                vertices[index],
                result["vertices"][index],
            )


if __name__ == "__main__":
    unittest.main()

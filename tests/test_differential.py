import unittest
from math import pi

from morphogenesis.geometry.surfaces import SURFACES, torus
from morphogenesis.geometry.nonorientable import NONORIENTABLE
from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.differential.curvature import analyze_geometry


class TestDifferentialGeometry(unittest.TestCase):

    def test_gauss_bonnet(self):
        generators = {
            **SURFACES,
            **NONORIENTABLE,
            "sphere": uv_sphere,
        }

        for name, generator in generators.items():
            with self.subTest(surface=name):
                vertices, faces = generator()
                report = analyze_geometry(vertices, faces)

                self.assertLess(
                    abs(report["gauss_bonnet_residual"]),
                    1e-7,
                )

    def test_sphere_area(self):
        radius = 2.0

        vertices, faces = uv_sphere(radius=radius)
        report = analyze_geometry(vertices, faces)

        exact = 4 * pi * radius ** 2
        relative_error = abs(report["surface_area"] - exact) / exact

        self.assertLess(relative_error, 0.01)

    def test_torus_area(self):
        R = 2.0
        r = 0.5

        vertices, faces = torus(R=R, r=r)
        report = analyze_geometry(vertices, faces)

        exact = 4 * pi ** 2 * R * r
        relative_error = abs(report["surface_area"] - exact) / exact

        self.assertLess(relative_error, 0.01)

    def test_torus_curvature_signs(self):
        vertices, faces = torus()
        report = analyze_geometry(vertices, faces)

        curvature = report["gaussian_curvature"]

        self.assertLess(curvature["min"], 0)
        self.assertGreater(curvature["max"], 0)

    def test_scaling_law(self):
        vertices, faces = uv_sphere(radius=1.0)

        original = analyze_geometry(vertices, faces)

        scaled_vertices = [
            tuple(3 * coordinate for coordinate in vertex)
            for vertex in vertices
        ]

        scaled = analyze_geometry(scaled_vertices, faces)

        self.assertAlmostEqual(
            scaled["surface_area"] / original["surface_area"],
            9.0,
            places=8,
        )

        self.assertAlmostEqual(
            scaled["gaussian_curvature"]["mean"]
            / original["gaussian_curvature"]["mean"],
            1 / 9,
            places=8,
        )

        self.assertAlmostEqual(
            scaled["mean_curvature"]["mean"]
            / original["mean_curvature"]["mean"],
            1 / 3,
            places=8,
        )


if __name__ == "__main__":
    unittest.main()

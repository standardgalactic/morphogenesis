import unittest
from math import sqrt, pi

from morphogenesis.variational.optimization import (
    golden_section,
)

from morphogenesis.variational.willmore import (
    analytic_torus_energy,
    discrete_torus_energy,
)

from morphogenesis.differential.spherical_area import (
    spherical_mesh_area,
)

from morphogenesis.differential.curvature import (
    analyze_geometry,
)

from morphogenesis.geometry.sphere import uv_sphere


class TestVariationalGeometry(unittest.TestCase):

    def test_spherical_area_formula(self):
        for n in (8, 16, 32):
            with self.subTest(resolution=n):
                vertices, faces = uv_sphere(
                    nu=2*n,
                    nv=n,
                )

                report = analyze_geometry(vertices, faces)

                self.assertAlmostEqual(
                    report["surface_area"],
                    spherical_mesh_area(n),
                    places=9,
                )

    def test_quadratic_minimum(self):
        result = golden_section(
            lambda x: (x - 2.5)**2,
            -10,
            10,
            tolerance=1e-8,
        )

        self.assertTrue(result["converged"])
        self.assertAlmostEqual(
            result["minimum"], 2.5, places=6
        )

    def test_analytic_willmore_minimum(self):
        result = golden_section(
            analytic_torus_energy,
            1.1,
            4.0,
            tolerance=1e-7,
        )

        self.assertAlmostEqual(
            result["minimum"], sqrt(2), places=5
        )

        self.assertAlmostEqual(
            result["value"], 2*pi**2, places=8
        )

    def test_discrete_willmore_energy(self):
        discrete = discrete_torus_energy(
            sqrt(2),
            nu=128,
            nv=64,
        )

        exact = 2*pi**2

        self.assertLess(
            abs(discrete-exact) / exact,
            0.05,
        )

    def test_willmore_scale_invariance(self):
        vertices, faces = uv_sphere(
            nu=64,
            nv=32,
        )

        original = analyze_geometry(vertices, faces)

        scaled = analyze_geometry(
            [
                tuple(7*x for x in vertex)
                for vertex in vertices
            ],
            faces,
        )

        self.assertAlmostEqual(
            original["interior_willmore_estimate"],
            scaled["interior_willmore_estimate"],
            places=8,
        )


if __name__ == "__main__":
    unittest.main()

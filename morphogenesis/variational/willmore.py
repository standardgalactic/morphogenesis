from math import pi, sqrt

from morphogenesis.geometry.surfaces import torus
from morphogenesis.differential.curvature import analyze_geometry


def analytic_torus_energy(q):
    if q <= 1:
        raise ValueError("Require R/r > 1")

    return pi**2 * q**2 / sqrt(q**2 - 1)


def discrete_torus_energy(q, nu=128, nv=64):
    if q <= 1:
        raise ValueError("Require R/r > 1")

    vertices, faces = torus(
        R=q,
        r=1.0,
        nu=nu,
        nv=nv,
    )

    report = analyze_geometry(vertices, faces)

    return report["interior_willmore_estimate"]

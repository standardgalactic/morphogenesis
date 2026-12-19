from math import sin, cos, cosh, sinh, tau, pi
from .parametric import generate_surface


def torus(R=2.0, r=0.5, nu=128, nv=32):
    return generate_surface(
        lambda u, v: (
            (R + r * cos(v)) * cos(u),
            (R + r * cos(v)) * sin(u),
            r * sin(v),
        ),
        (0, tau),
        (0, tau),
        nu, nv,
        periodic_u=True,
        periodic_v=True,
    )


def helicoid(pitch=0.3, radius=2.0, turns=3, nu=192, nv=32):
    return generate_surface(
        lambda u, v: (
            v * cos(u),
            v * sin(u),
            pitch * u,
        ),
        (-pi * turns, pi * turns),
        (-radius, radius),
        nu, nv,
    )


def catenoid(a=1.0, height=1.5, nu=128, nv=64):
    return generate_surface(
        lambda u, v: (
            a * cosh(v / a) * cos(u),
            a * cosh(v / a) * sin(u),
            v,
        ),
        (0, tau),
        (-height, height),
        nu, nv,
        periodic_u=True,
    )


def enneper(extent=1.5, nu=128, nv=128):
    return generate_surface(
        lambda u, v: (
            u - u**3 / 3 + u * v**2,
            v - v**3 / 3 + v * u**2,
            u**2 - v**2,
        ),
        (-extent, extent),
        (-extent, extent),
        nu, nv,
    )


def hyperbolic_paraboloid(extent=2.0, nu=64, nv=64):
    return generate_surface(
        lambda u, v: (
            u,
            v,
            u**2 - v**2,
        ),
        (-extent, extent),
        (-extent, extent),
        nu, nv,
    )


SURFACES = {
    "torus": torus,
    "helicoid": helicoid,
    "catenoid": catenoid,
    "enneper": enneper,
    "hyperbolic_paraboloid": hyperbolic_paraboloid,
}

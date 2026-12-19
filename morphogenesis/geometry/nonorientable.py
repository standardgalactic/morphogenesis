from math import sin, cos, tau
from .quotient import generate_quotient


def mobius(R=2.0, width=0.6, nu=192, nv=32):
    def mapping(u, v):
        return (
            (R + v * cos(u / 2)) * cos(u),
            (R + v * cos(u / 2)) * sin(u),
            v * sin(u / 2),
        )

    return generate_quotient(
        mapping,
        (0, tau),
        (-width, width),
        nu, nv,
        u_seam="twisted",
        v_seam="open",
    )


def klein_bottle(R=3.0, nu=192, nv=96):
    def mapping(u, v):
        radial = (
            R
            + cos(u / 2) * sin(v)
            - sin(u / 2) * sin(2 * v)
        )

        return (
            radial * cos(u),
            radial * sin(u),
            sin(u / 2) * sin(v)
            + cos(u / 2) * sin(2 * v),
        )

    return generate_quotient(
        mapping,
        (0, tau),
        (0, tau),
        nu, nv,
        u_seam="twisted",
        v_seam="periodic",
    )


NONORIENTABLE = {
    "mobius": mobius,
    "klein_bottle": klein_bottle,
}

from math import pi

from morphogenesis.geometry.profiles import (
    circle,
    rectangle,
    star,
)

from morphogenesis.geometry.paths import (
    line,
    circular_arc,
    helix,
    cubic_bezier,
)

from morphogenesis.operators.sweep import sweep


def curved_pipe(
    radius=2.0,
    tube_radius=0.25,
):
    return sweep(
        circle(tube_radius, 24),
        circular_arc(
            radius,
            pi/2,
            segments=48,
        ),
    )


def rounded_arch(
    radius=2.0,
    thickness=0.3,
):
    return sweep(
        rectangle(thickness, thickness),
        circular_arc(
            radius,
            pi,
            segments=64,
        ),
    )


def helical_coil():
    return sweep(
        circle(0.12, 16),
        helix(
            radius=1.0,
            pitch=0.6,
            turns=4,
            segments=128,
        ),
    )


def tapered_stem():
    path = cubic_bezier(
        (0, 0, 0),
        (0, 0, 2),
        (1, 0, 3),
        (1, 1, 4),
        segments=64,
    )

    scales = [
        1.0 - 0.85*i/(len(path)-1)
        for i in range(len(path))
    ]

    return sweep(
        circle(0.25, 16),
        path,
        scales=scales,
    )


def ornamental_moulding():
    return sweep(
        star(
            points=8,
            outer=0.3,
            inner=0.22,
        ),
        line(
            (0, 0, 0),
            (0, 0, 3),
            segments=8,
        ),
    )


SWEPT_FORMS = {
    "curved_pipe": curved_pipe,
    "rounded_arch": rounded_arch,
    "helical_coil": helical_coil,
    "tapered_stem": tapered_stem,
    "ornamental_moulding": ornamental_moulding,
}

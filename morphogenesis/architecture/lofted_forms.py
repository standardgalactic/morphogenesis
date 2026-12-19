from morphogenesis.geometry.upright import upright_frames

from morphogenesis.geometry.profiles import (
    circle,
    rectangle,
    ellipse,
    star,
    arched_profile,
)

from morphogenesis.geometry.paths import (
    line,
    cubic_bezier,
)

from morphogenesis.operators.loft import loft


def circular_transition():
    return loft(
        [
            (0.0, circle(1.0)),
            (1.0, rectangle(2.0, 2.0)),
        ],
        line(
            (0,0,0),
            (0,0,4),
            segments=32,
        ),
    )


def elliptical_transition():
    return loft(
        [
            (0.0, ellipse(1.5, 0.5)),
            (0.5, circle(1.0)),
            (1.0, ellipse(0.5, 1.5)),
        ],
        line(
            (0,0,0),
            (0,0,5),
            segments=32,
        ),
    )


def vaulted_transition():
    return loft(
        [
            (0.0, rectangle(3,3)),
            (1.0, arched_profile(1.5,2)),
        ],
        line(
            (0,0,0),
            (0,6,0),
            segments=32,
        ),
        frame_generator=upright_frames,
    )


def organic_column():
    return loft(
        [
            (0.0, circle(0.6)),
            (0.2, star(8,0.5,0.35)),
            (0.5, ellipse(0.35,0.25)),
            (0.8, star(8,0.5,0.35)),
            (1.0, circle(0.6)),
        ],
        line(
            (0,0,0),
            (0,0,4),
            segments=48,
        ),
    )


def curved_transition():
    path = cubic_bezier(
        (0,0,0),
        (0,0,3),
        (3,0,4),
        (4,2,5),
        segments=48,
    )

    return loft(
        [
            (0.0, circle(0.6)),
            (0.5, ellipse(0.5,0.3)),
            (1.0, rectangle(0.5,0.5)),
        ],
        path,
    )


LOFTED_FORMS = {
    "circular_transition": circular_transition,
    "elliptical_transition": elliptical_transition,
    "vaulted_transition": vaulted_transition,
    "organic_column": organic_column,
    "curved_transition": curved_transition,
}

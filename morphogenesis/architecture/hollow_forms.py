from morphogenesis.geometry.upright import upright_frames

from math import pi

from morphogenesis.geometry.profiles import (
    circle,
    rectangle,
    arched_profile,
)

from morphogenesis.geometry.paths import (
    line,
    circular_arc,
    helix,
    cubic_bezier,
)

from morphogenesis.operators.hollow_sweep import (
    hollow_sweep,
)


def straight_conduit():
    return hollow_sweep(
        circle(0.5, 32),
        line(
            (0, 0, 0),
            (0, 0, 4),
            segments=8,
        ),
        inner_ratio=0.8,
    )


def curved_conduit():
    return hollow_sweep(
        circle(0.4, 32),
        circular_arc(
            radius=3,
            angle=pi/2,
            segments=48,
        ),
        inner_ratio=0.75,
    )


def rectangular_passage():
    return hollow_sweep(
        rectangle(3, 3),
        line(
            (0, 0, 0),
            (0, 8, 0),
            segments=8,
        ),
        inner_ratio=0.85,
    )


def vaulted_tunnel():
    return hollow_sweep(
        arched_profile(
            radius=1.5,
            wall_height=2,
            segments=24,
        ),
        line(
            (0, 0, 0),
            (0, 10, 0),
            segments=16,
        ),
        inner_ratio=0.85,
        frame_generator=upright_frames,
    )


def serpentine_tunnel():
    path = cubic_bezier(
        (0, 0, 0),
        (0, 8, 0),
        (8, 8, 0),
        (8, 16, 0),
        segments=64,
    )

    return hollow_sweep(
        arched_profile(
            radius=1.2,
            wall_height=1.8,
            segments=24,
        ),
        path,
        inner_ratio=0.85,
        frame_generator=upright_frames,
    )


def helical_conduit():
    return hollow_sweep(
        circle(0.15, 16),
        helix(
            radius=1.5,
            pitch=0.8,
            turns=3,
            segments=96,
        ),
        inner_ratio=0.7,
    )


HOLLOW_FORMS = {
    "straight_conduit": straight_conduit,
    "curved_conduit": curved_conduit,
    "rectangular_passage": rectangular_passage,
    "vaulted_tunnel": vaulted_tunnel,
    "serpentine_tunnel": serpentine_tunnel,
    "helical_conduit": helical_conduit,
}

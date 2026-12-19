from morphogenesis.geometry.upright import upright_frames

from math import pi

from morphogenesis.geometry.profiles import (
    rectangle,
    circle,
    regular_polygon,
    arched_profile,
)

from morphogenesis.geometry.paths import (
    line,
    circular_arc,
    cubic_bezier,
)

from morphogenesis.operators.shell import shell_sweep


def rectangular_corridor():
    return shell_sweep(
        rectangle(3.4,3.0),
        line(
            (0,0,0),
            (0,10,0),
            segments=16,
        ),
        thickness=0.2,
    )


def cylindrical_tunnel():
    return shell_sweep(
        circle(2.0,48),
        line(
            (0,0,0),
            (0,12,0),
            segments=16,
        ),
        thickness=0.25,
    )


def polygonal_corridor():
    return shell_sweep(
        regular_polygon(8,2.0),
        line(
            (0,0,0),
            (0,10,0),
            segments=16,
        ),
        thickness=0.2,
    )


def vaulted_corridor():
    return shell_sweep(
        arched_profile(1.5,2.0,24),
        line(
            (0,0,0),
            (0,10,0),
            segments=16,
        ),
        thickness=0.2,
        frame_generator=upright_frames,
    )


def curved_tunnel():
    return shell_sweep(
        circle(1.5,32),
        circular_arc(
            radius=8,
            angle=pi/2,
            segments=48,
        ),
        thickness=0.25,
    )


def serpentine_corridor():
    return shell_sweep(
        rectangle(2.8,2.8),
        cubic_bezier(
            (0,0,0),
            (0,8,0),
            (8,8,0),
            (8,16,0),
            segments=48,
        ),
        thickness=0.2,
    )


SHELL_FORMS = {
    "rectangular_corridor": rectangular_corridor,
    "cylindrical_tunnel": cylindrical_tunnel,
    "polygonal_corridor": polygonal_corridor,
    "vaulted_corridor": vaulted_corridor,
    "curved_tunnel": curved_tunnel,
    "serpentine_corridor": serpentine_corridor,
}

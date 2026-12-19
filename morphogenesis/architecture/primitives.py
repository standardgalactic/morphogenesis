from math import sin, cos, pi

from morphogenesis.geometry.profiles import rectangle
from morphogenesis.operators.extrusion import extrude
from morphogenesis.operators.revolution import revolve
from morphogenesis.operators.transforms import translate
from morphogenesis.operators.composition import concatenate


def block(width=1.0, depth=1.0, height=1.0):
    return extrude(
        rectangle(width, depth),
        height,
    )


def column(radius=0.4, height=3.0, segments=64):
    if min(radius, height) <= 0:
        raise ValueError("Invalid column dimensions")

    profile = [
        (1.45*radius, 0.00*height),
        (1.45*radius, 0.04*height),
        (1.20*radius, 0.07*height),
        (1.00*radius, 0.10*height),
        (1.02*radius, 0.25*height),
        (1.00*radius, 0.45*height),
        (0.96*radius, 0.65*height),
        (0.90*radius, 0.85*height),
        (1.00*radius, 0.90*height),
        (1.25*radius, 0.94*height),
        (1.45*radius, 0.97*height),
        (1.45*radius, 1.00*height),
    ]

    return revolve(profile, segments)


def dome(radius=2.0, segments=64, rings=16):
    if radius <= 0 or rings < 2:
        raise ValueError("Invalid dome parameters")

    profile = []

    for i in range(rings+1):
        angle = (pi/2)*i/rings

        r = (
            0.0 if i == rings
            else radius*cos(angle)
        )

        profile.append((
            r,
            radius*sin(angle),
        ))

    return revolve(profile, segments)


def staircase(
    width=1.2,
    tread=0.3,
    rise=0.18,
    steps=12,
):
    if min(width, tread, rise) <= 0 or steps < 1:
        raise ValueError("Invalid staircase parameters")

    # Construct the staircase as one extruded profile.
    profile = [(0.0, 0.0), (steps*tread, 0.0)]

    for i in reversed(range(steps)):
        z = (i+1)*rise

        profile.append(((i+1)*tread, z))
        profile.append((i*tread, z))

    vertices, faces = extrude(profile, width)

    # Map profile coordinates into world Y/Z,
    # with extrusion along world X.
    vertices = [
        (z-width/2, x, y)
        for x, y, z in vertices
    ]

    return vertices, faces


def colonnade(
    count=6,
    spacing=2.0,
    radius=0.4,
    height=3.0,
):
    if count < 1 or spacing <= 0:
        raise ValueError("Invalid colonnade parameters")

    vertices, faces = column(radius, height)

    return concatenate(
        (
            translate(
                vertices,
                ((i-(count-1)/2)*spacing, 0, 0),
            ),
            faces,
        )
        for i in range(count)
    )


ARCHITECTURE = {
    "block": block,
    "column": column,
    "dome": dome,
    "staircase": staircase,
    "colonnade": colonnade,
}

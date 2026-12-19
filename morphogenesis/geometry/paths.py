from math import sin, cos, pi, tau


def line(start, end, segments=16):
    if segments < 1:
        raise ValueError("Invalid segment count")

    return [
        tuple(
            a+(b-a)*i/segments
            for a, b in zip(start, end)
        )
        for i in range(segments+1)
    ]


def circular_arc(
    radius=2.0,
    angle=pi,
    segments=64,
):
    if radius <= 0 or segments < 2:
        raise ValueError("Invalid arc parameters")

    if not 0 < angle < tau:
        raise ValueError("Invalid arc angle")

    return [
        (
            radius*cos(angle*i/segments),
            0.0,
            radius*sin(angle*i/segments),
        )
        for i in range(segments+1)
    ]


def helix(
    radius=1.0,
    pitch=1.0,
    turns=3,
    segments=128,
):
    if min(radius, pitch, turns) <= 0:
        raise ValueError("Invalid helix parameters")

    if segments < 2:
        raise ValueError("Invalid segment count")

    return [
        (
            radius*cos(tau*turns*i/segments),
            radius*sin(tau*turns*i/segments),
            pitch*turns*i/segments,
        )
        for i in range(segments+1)
    ]


def cubic_bezier(
    p0, p1, p2, p3,
    segments=64,
):
    if segments < 1:
        raise ValueError("Invalid segment count")

    points = []

    for i in range(segments+1):
        t = i/segments
        s = 1-t

        points.append(tuple(
            s**3*a
            + 3*s*s*t*b
            + 3*s*t*t*c
            + t**3*d
            for a, b, c, d in zip(
                p0, p1, p2, p3
            )
        ))

    return points

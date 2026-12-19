from math import atan2, sin, cos

from morphogenesis.differential.vector import (
    add,
    sub,
    scale,
    dot,
    cross,
    norm,
    normalize,
)


def rotate_about_axis(vector, axis, angle):
    c = cos(angle)
    s = sin(angle)

    return add(
        add(
            scale(vector, c),
            scale(cross(axis, vector), s),
        ),
        scale(
            axis,
            dot(axis, vector)*(1-c),
        ),
    )


def path_tangents(path):
    if len(path) < 2:
        raise ValueError("Path requires two points")

    segments = []

    for a, b in zip(path, path[1:]):
        direction = sub(b, a)

        if norm(direction) <= 1e-14:
            raise ValueError("Repeated path point")

        segments.append(normalize(direction))

    tangents = [segments[0]]

    for a, b in zip(segments, segments[1:]):
        direction = add(a, b)

        if norm(direction) <= 1e-12:
            raise ValueError("Path reverses direction")

        tangents.append(normalize(direction))

    tangents.append(segments[-1])

    return tangents


def parallel_transport_frames(path):
    tangents = path_tangents(path)

    axes = [
        (1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, 0.0, 1.0),
    ]

    tangent = tangents[0]

    reference = min(
        axes,
        key=lambda axis: abs(dot(axis, tangent)),
    )

    normal = normalize(
        sub(
            reference,
            scale(tangent, dot(reference, tangent)),
        )
    )

    binormal = normalize(cross(tangent, normal))

    frames = [(tangent, normal, binormal)]

    for previous, tangent in zip(
        tangents,
        tangents[1:],
    ):
        axis = cross(previous, tangent)
        magnitude = norm(axis)

        cosine = max(
            -1.0,
            min(1.0, dot(previous, tangent)),
        )

        if magnitude > 1e-12:
            angle = atan2(magnitude, cosine)

            normal = rotate_about_axis(
                normal,
                scale(axis, 1/magnitude),
                angle,
            )

        elif cosine < 0:
            raise ValueError(
                "Antiparallel transport tangents"
            )

        normal = normalize(
            sub(
                normal,
                scale(tangent, dot(normal, tangent)),
            )
        )

        binormal = normalize(
            cross(tangent, normal)
        )

        frames.append(
            (tangent, normal, binormal)
        )

    return frames

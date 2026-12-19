from math import isfinite

from morphogenesis.geometry.frames import (
    path_tangents,
)

from morphogenesis.differential.vector import (
    dot,
    cross,
    norm,
    normalize,
    sub,
    scale,
)


def upright_frames(path, up=(0,0,1)):
    up = tuple(up)

    if len(up) != 3:
        raise ValueError("Invalid up direction")

    if not all(map(isfinite, up)):
        raise ValueError("Nonfinite up direction")

    if norm(up) <= 1e-12:
        raise ValueError("Zero up direction")

    up = normalize(up)

    frames = []

    for tangent in path_tangents(path):
        vertical = sub(
            up,
            scale(
                tangent,
                dot(up,tangent),
            ),
        )

        if norm(vertical) <= 1e-10:
            raise ValueError(
                "Trajectory parallel to up direction"
            )

        vertical = normalize(vertical)

        horizontal = normalize(
            cross(vertical,tangent)
        )

        frames.append((
            tangent,
            horizontal,
            vertical,
        ))

    return frames

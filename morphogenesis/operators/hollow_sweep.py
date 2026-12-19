from math import isfinite

from morphogenesis.geometry.frames import (
    parallel_transport_frames,
)

from morphogenesis.geometry.profiles import signed_area

from morphogenesis.differential.vector import (
    add,
    scale,
)


def hollow_sweep(
    profile,
    path,
    inner_ratio=0.8,
    scales=None,
    capped=True,
    frame_generator=parallel_transport_frames,
):
    profile = list(profile)
    path = [tuple(p) for p in path]

    if len(profile) < 3:
        raise ValueError("Invalid profile")

    if len(path) < 2:
        raise ValueError("Invalid path")

    if not 0 < inner_ratio < 1:
        raise ValueError("Invalid inner ratio")

    area = signed_area(profile)

    if abs(area) <= 1e-15:
        raise ValueError("Degenerate profile")

    if area < 0:
        profile.reverse()

    # Require the origin to lie strictly inside
    # the inward half-plane of every profile edge.
    for a, b in zip(
        profile,
        profile[1:] + profile[:1],
    ):
        if a[0]*b[1] - a[1]*b[0] <= 0:
            raise ValueError(
                "Profile must be star-shaped "
                "about the origin"
            )

    if scales is None:
        scales = [1.0] * len(path)
    else:
        scales = list(scales)

    if len(scales) != len(path):
        raise ValueError("Scale count mismatch")

    if any(
        not isfinite(s) or s <= 0
        for s in scales
    ):
        raise ValueError("Invalid profile scale")

    frames = frame_generator(path)

    n = len(profile)
    m = len(path)

    vertices = []
    faces = []

    def index(layer, ring, point):
        return layer*m*n + ring*n + point % n

    # Layer 0: exterior.
    # Layer 1: interior.
    for ratio in (1.0, inner_ratio):
        for center, frame, factor in zip(
            path, frames, scales
        ):
            tangent, normal, binormal = frame

            for x, y in profile:
                offset = add(
                    scale(normal, ratio*factor*x),
                    scale(binormal, ratio*factor*y),
                )

                vertices.append(
                    add(center, offset)
                )

    for i in range(m-1):
        for j in range(n):
            k = (j+1) % n

            outer = (
                index(0, i, j),
                index(0, i, k),
                index(0, i+1, k),
                index(0, i+1, j),
            )

            inner = (
                index(1, i, j),
                index(1, i, k),
                index(1, i+1, k),
                index(1, i+1, j),
            )

            faces.append(outer)
            faces.append(tuple(reversed(inner)))

    if capped:
        for j in range(n):
            k = (j+1) % n

            faces.append((
                index(0, 0, k),
                index(0, 0, j),
                index(1, 0, j),
                index(1, 0, k),
            ))

            faces.append((
                index(0, m-1, j),
                index(0, m-1, k),
                index(1, m-1, k),
                index(1, m-1, j),
            ))

    return vertices, faces

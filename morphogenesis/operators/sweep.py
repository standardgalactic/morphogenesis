from math import isfinite

from morphogenesis.geometry.frames import (
    parallel_transport_frames,
)

from morphogenesis.geometry.profiles import signed_area

from morphogenesis.differential.vector import (
    add,
    scale,
)

from morphogenesis.operators.polygon import (
    triangulate_polygon,
)


def sweep(
    profile,
    path,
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

    area = signed_area(profile)

    if abs(area) <= 1e-15:
        raise ValueError("Degenerate profile")

    if area < 0:
        profile.reverse()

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

    for center, frame, factor in zip(
        path, frames, scales
    ):
        tangent, normal, binormal = frame

        for x, y in profile:
            offset = add(
                scale(normal, factor*x),
                scale(binormal, factor*y),
            )

            vertices.append(add(center, offset))

    for i in range(m-1):
        for j in range(n):
            k = (j+1) % n

            faces.append((
                i*n+j,
                i*n+k,
                (i+1)*n+k,
                (i+1)*n+j,
            ))

    if capped:
        triangles = triangulate_polygon(profile)

        for a, b, c in triangles:
            faces.append((c, b, a))

        offset = (m-1)*n

        for a, b, c in triangles:
            faces.append((
                offset+a,
                offset+b,
                offset+c,
            ))

    return vertices, faces

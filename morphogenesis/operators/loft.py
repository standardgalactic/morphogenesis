from bisect import bisect_right

from morphogenesis.geometry.frames import (
    parallel_transport_frames,
)

from morphogenesis.differential.vector import (
    add,
    scale,
    norm,
    sub,
)

from morphogenesis.operators.correspondence import (
    normalize_profile,
    align_profile,
    interpolate_profiles,
)

from morphogenesis.operators.polygon import (
    triangulate_polygon,
)


def path_parameters(path):
    distances = [0.0]

    for a, b in zip(path, path[1:]):
        distances.append(
            distances[-1] + norm(sub(b, a))
        )

    if distances[-1] <= 0:
        raise ValueError("Degenerate path")

    return [
        distance/distances[-1]
        for distance in distances
    ]


def loft(
    keyframes,
    path,
    profile_points=64,
    capped=True,
    frame_generator=parallel_transport_frames,
):
    path = [tuple(p) for p in path]
    keyframes = list(keyframes)

    if len(path) < 2:
        raise ValueError("Insufficient path points")

    if len(keyframes) < 2:
        raise ValueError("Insufficient keyframes")

    positions = [t for t, p in keyframes]

    if positions[0] != 0 or positions[-1] != 1:
        raise ValueError(
            "Keyframes must span [0,1]"
        )

    if any(
        a >= b
        for a, b in zip(
            positions,
            positions[1:],
        )
    ):
        raise ValueError(
            "Keyframes must increase"
        )

    profiles = []

    for t, profile in keyframes:
        normalized = normalize_profile(
            profile,
            profile_points,
        )

        if profiles:
            normalized = align_profile(
                profiles[-1],
                normalized,
            )

        profiles.append(normalized)

    frames = frame_generator(path)
    parameters = path_parameters(path)

    vertices = []
    faces = []

    n = profile_points
    m = len(path)

    for center, frame, t in zip(
        path, frames, parameters
    ):
        i = min(
            bisect_right(positions, t)-1,
            len(positions)-2,
        )

        local = (
            (t-positions[i])
            / (positions[i+1]-positions[i])
        )

        profile = interpolate_profiles(
            profiles[i],
            profiles[i+1],
            local,
        )

        tangent, normal, binormal = frame

        for x, y in profile:
            offset = add(
                scale(normal, x),
                scale(binormal, y),
            )

            vertices.append(add(center, offset))

    for i in range(m-1):
        for j in range(n):
            k = (j+1)%n

            faces.append((
                i*n+j,
                i*n+k,
                (i+1)*n+k,
                (i+1)*n+j,
            ))

    if capped:
        for a,b,c in triangulate_polygon(
            profiles[0]
        ):
            faces.append((c,b,a))

        offset = (m-1)*n

        for a,b,c in triangulate_polygon(
            profiles[-1]
        ):
            faces.append((
                offset+a,
                offset+b,
                offset+c,
            ))

    return vertices, faces

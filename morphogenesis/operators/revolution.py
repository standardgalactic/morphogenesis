from math import sin, cos, tau


def revolve(profile, segments=64, capped=True):
    profile = list(profile)

    if segments < 3 or len(profile) < 2:
        raise ValueError("Insufficient subdivisions")

    if any(r < 0 for r, z in profile):
        raise ValueError("Radius cannot be negative")

    if any(
        profile[i][1] >= profile[i+1][1]
        for i in range(len(profile)-1)
    ):
        raise ValueError("Profile heights must increase")

    if any(
        r == 0 for r, z in profile[1:-1]
    ):
        raise ValueError("Interior axis points unsupported")

    vertices = []
    rings = []
    faces = []

    for radius, z in profile:
        if radius == 0:
            rings.append([len(vertices)])
            vertices.append((0.0, 0.0, z))
            continue

        ring = []

        for i in range(segments):
            angle = tau*i/segments

            ring.append(len(vertices))

            vertices.append((
                radius*cos(angle),
                radius*sin(angle),
                z,
            ))

        rings.append(ring)

    for lower, upper in zip(rings, rings[1:]):
        if len(lower) == len(upper) == 1:
            raise ValueError("Adjacent axis points")

        for i in range(segments):
            j = (i + 1) % segments

            if len(lower) == 1:
                faces.append((
                    lower[0],
                    upper[j],
                    upper[i],
                ))

            elif len(upper) == 1:
                faces.append((
                    lower[i],
                    lower[j],
                    upper[0],
                ))

            else:
                faces.append((
                    lower[i],
                    lower[j],
                    upper[j],
                    upper[i],
                ))

    if capped:
        if len(rings[0]) > 1:
            faces.append(tuple(reversed(rings[0])))

        if len(rings[-1]) > 1:
            faces.append(tuple(rings[-1]))

    return vertices, faces

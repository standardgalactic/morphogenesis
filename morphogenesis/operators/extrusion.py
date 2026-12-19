from morphogenesis.geometry.profiles import signed_area


def extrude(profile, height=1.0, capped=True):
    if height <= 0:
        raise ValueError("Height must be positive")

    profile = list(profile)

    if len(profile) < 3:
        raise ValueError("Require at least three points")

    area = signed_area(profile)

    if abs(area) < 1e-15:
        raise ValueError("Degenerate profile")

    if area < 0:
        profile.reverse()

    n = len(profile)

    vertices = [
        (x, y, z)
        for z in (0.0, height)
        for x, y in profile
    ]

    faces = []

    for i in range(n):
        j = (i + 1) % n

        faces.append((
            i,
            j,
            j+n,
            i+n,
        ))

    if capped:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range(n, 2*n)))

    return vertices, faces

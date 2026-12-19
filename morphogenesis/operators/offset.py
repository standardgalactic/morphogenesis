from math import hypot, isfinite

from morphogenesis.geometry.profiles import signed_area


def cross2(a, b):
    return a[0]*b[1] - a[1]*b[0]


def subtract(a, b):
    return (a[0]-b[0], a[1]-b[1])


def intersect_lines(p, u, q, v):
    denominator = cross2(u, v)

    if abs(denominator) <= 1e-12:
        raise ValueError("Parallel adjacent edges")

    t = cross2(subtract(q, p), v) / denominator

    return (
        p[0] + t*u[0],
        p[1] + t*u[1],
    )


def inset_convex(profile, thickness):
    profile = [tuple(p) for p in profile]

    if len(profile) < 3:
        raise ValueError("Invalid polygon")

    if not isfinite(thickness) or thickness <= 0:
        raise ValueError("Thickness must be positive")

    if any(
        len(p) != 2 or not all(map(isfinite, p))
        for p in profile
    ):
        raise ValueError("Invalid coordinates")

    area = signed_area(profile)

    if area == 0:
        raise ValueError("Degenerate polygon")

    if area < 0:
        profile.reverse()

    n = len(profile)
    lines = []

    for i in range(n):
        a = profile[i]
        b = profile[(i+1)%n]
        c = profile[(i+2)%n]

        edge = subtract(b, a)
        following = subtract(c, b)

        length = hypot(*edge)

        if length == 0:
            raise ValueError("Repeated vertex")

        if cross2(edge, following) <= 0:
            raise ValueError(
                "Require strictly convex profile"
            )

        direction = (
            edge[0]/length,
            edge[1]/length,
        )

        inward = (
            -direction[1],
            direction[0],
        )

        point = (
            a[0] + thickness*inward[0],
            a[1] + thickness*inward[1],
        )

        lines.append((point, direction))

    result = []

    for i in range(n):
        p, u = lines[i-1]
        q, v = lines[i]

        result.append(
            intersect_lines(p, u, q, v)
        )

    # Every resulting vertex must satisfy
    # every translated supporting half-plane.
    extent = max(
        hypot(*subtract(p, profile[0]))
        for p in profile
    )

    epsilon = 1e-10*extent

    for vertex in result:
        for point, direction in lines:
            if cross2(
                direction,
                subtract(vertex, point),
            ) < -epsilon:
                raise ValueError(
                    "Inset exceeds admissible thickness"
                )

    if signed_area(result) <= epsilon**2:
        raise ValueError("Inset collapsed")

    for i in range(n):
        edge = subtract(
            result[(i+1)%n],
            result[i],
        )

        direction = lines[i][1]

        if (
            edge[0]*direction[0]
            + edge[1]*direction[1]
        ) <= epsilon:
            raise ValueError("Inset edge collapsed")

    return result

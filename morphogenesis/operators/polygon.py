from math import fsum


def orientation(a, b, c):
    return (
        (b[0]-a[0]) * (c[1]-a[1])
        - (b[1]-a[1]) * (c[0]-a[0])
    )


def polygon_area(points):
    return 0.5 * fsum(
        a[0]*b[1] - b[0]*a[1]
        for a, b in zip(
            points,
            points[1:] + points[:1],
        )
    )


def inside_triangle(p, a, b, c, epsilon):
    return (
        orientation(a, b, p) >= -epsilon
        and orientation(b, c, p) >= -epsilon
        and orientation(c, a, p) >= -epsilon
    )


def triangulate_polygon(points, tolerance=1e-12):
    points = list(points)
    n = len(points)

    if n < 3:
        raise ValueError("Insufficient polygon vertices")

    extent = max(
        max(p[k] for p in points)
        - min(p[k] for p in points)
        for k in range(2)
    )

    if extent <= 0:
        raise ValueError("Degenerate polygon")

    epsilon = tolerance * extent**2
    area = polygon_area(points)

    if abs(area) <= epsilon:
        raise ValueError("Degenerate polygon area")

    reversed_winding = area < 0

    remaining = list(range(n))

    if reversed_winding:
        remaining.reverse()

    triangles = []

    while len(remaining) > 3:
        found = False

        for i in range(len(remaining)):
            a = remaining[i-1]
            b = remaining[i]
            c = remaining[(i+1) % len(remaining)]

            if orientation(
                points[a], points[b], points[c]
            ) <= epsilon:
                continue

            if any(
                inside_triangle(
                    points[j],
                    points[a],
                    points[b],
                    points[c],
                    epsilon,
                )
                for j in remaining
                if j not in (a, b, c)
            ):
                continue

            triangles.append((a, b, c))
            remaining.pop(i)
            found = True
            break

        if not found:
            raise ValueError(
                "No admissible ear found; "
                "polygon may be invalid or degenerate"
            )

    a, b, c = remaining

    if orientation(
        points[a], points[b], points[c]
    ) <= epsilon:
        raise ValueError("Degenerate final triangle")

    triangles.append((a, b, c))

    if reversed_winding:
        triangles = [
            (a, c, b) for a, b, c in triangles
        ]

    return triangles


def triangulate_planar_face(vertices, face, tolerance=1e-10):
    face = tuple(face)
    points = [vertices[i] for i in face]

    if len(points) < 3:
        raise ValueError("Invalid face")

    origin = points[0]

    points = [
        tuple(a-b for a, b in zip(p, origin))
        for p in points
    ]

    nx = ny = nz = 0.0

    for a, b in zip(points, points[1:] + points[:1]):
        nx += (a[1]-b[1]) * (a[2]+b[2])
        ny += (a[2]-b[2]) * (a[0]+b[0])
        nz += (a[0]-b[0]) * (a[1]+b[1])

    normal = (nx, ny, nz)
    magnitude = sum(x*x for x in normal)**0.5

    if magnitude == 0:
        raise ValueError("Degenerate face normal")

    extent = max(
        sum(x*x for x in p)**0.5
        for p in points
    )

    unit = tuple(x/magnitude for x in normal)

    for point in points:
        distance = abs(sum(
            a*b for a, b in zip(point, unit)
        ))

        if distance > tolerance * extent:
            raise ValueError("Nonplanar polygon")

    axis = max(
        range(3),
        key=lambda i: abs(normal[i]),
    )

    axes = [i for i in range(3) if i != axis]

    projected = [
        (p[axes[0]], p[axes[1]])
        for p in points
    ]

    triangles = triangulate_polygon(projected)

    return [
        tuple(face[i] for i in triangle)
        for triangle in triangles
    ]

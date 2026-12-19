from math import sin, cos, pi, tau


def uv_sphere(radius=1.0, nu=128, nv=64):
    if radius <= 0 or min(nu, nv) < 3:
        raise ValueError("Invalid sphere parameters")

    vertices = [(0.0, 0.0, radius)]
    faces = []

    for j in range(1, nv):
        theta = pi * j / nv

        for i in range(nu):
            phi = tau * i / nu

            vertices.append((
                radius * sin(theta) * cos(phi),
                radius * sin(theta) * sin(phi),
                radius * cos(theta),
            ))

    south = len(vertices)
    vertices.append((0.0, 0.0, -radius))

    def index(i, j):
        return 1 + (j - 1) * nu + i % nu

    for i in range(nu):
        faces.append((
            0,
            index(i, 1),
            index(i + 1, 1),
        ))

    for j in range(1, nv - 1):
        for i in range(nu):
            faces.append((
                index(i, j),
                index(i, j + 1),
                index(i + 1, j + 1),
                index(i + 1, j),
            ))

    for i in range(nu):
        faces.append((
            index(i, nv - 1),
            south,
            index(i + 1, nv - 1),
        ))

    return vertices, faces

from math import sin, cos


def translate(vertices, offset):
    return [
        tuple(a + b for a, b in zip(vertex, offset))
        for vertex in vertices
    ]


def scale(vertices, factors, origin=(0, 0, 0)):
    if isinstance(factors, (int, float)):
        factors = (factors,) * 3

    return [
        tuple(
            o + (x - o) * s
            for x, s, o in zip(vertex, factors, origin)
        )
        for vertex in vertices
    ]


def rotate_x(vertices, angle):
    c, s = cos(angle), sin(angle)

    return [
        (x, c*y - s*z, s*y + c*z)
        for x, y, z in vertices
    ]


def rotate_y(vertices, angle):
    c, s = cos(angle), sin(angle)

    return [
        (c*x + s*z, y, -s*x + c*z)
        for x, y, z in vertices
    ]


def rotate_z(vertices, angle):
    c, s = cos(angle), sin(angle)

    return [
        (c*x - s*y, s*x + c*y, z)
        for x, y, z in vertices
    ]


def affine(vertices, matrix, offset=(0, 0, 0)):
    return [
        tuple(
            sum(matrix[i][j] * vertex[j] for j in range(3))
            + offset[i]
            for i in range(3)
        )
        for vertex in vertices
    ]

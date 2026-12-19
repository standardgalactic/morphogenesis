from math import sqrt, atan2


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def scale(a, s):
    return tuple(x * s for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm(a):
    return sqrt(dot(a, a))


def normalize(a):
    length = norm(a)

    if length == 0:
        return (0.0, 0.0, 0.0)

    return scale(a, 1.0 / length)


def distance(a, b):
    return norm(sub(a, b))


def angle(a, b):
    return atan2(norm(cross(a, b)), dot(a, b))


def triangle_area(a, b, c):
    return 0.5 * norm(cross(sub(b, a), sub(c, a)))


def cotangent(a, b):
    denominator = norm(cross(a, b))

    if denominator == 0:
        raise ValueError("Degenerate angle")

    return dot(a, b) / denominator

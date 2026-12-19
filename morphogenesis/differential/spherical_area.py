from math import sin, cos, sqrt, pi, fsum


def spherical_mesh_area(n, radius=1.0):
    if n < 2:
        raise ValueError("At least two subdivisions required")

    if radius <= 0:
        raise ValueError("Radius must be positive")

    h = pi / n
    s = sin(h / 2)

    terms = []

    for i in range(n):
        theta = (i + 0.5) * h

        terms.append(
            sin(theta)
            * sqrt(1 - s**2 * cos(theta)**2)
        )

    return (
        4 * n
        * radius**2
        * s
        * sin(h)
        * fsum(terms)
    )


def relative_area_deficit(n):
    return 1 - spherical_mesh_area(n) / (4 * pi)


def asymptotic_area_deficit(n, order=6):
    if n < 2:
        raise ValueError("At least two subdivisions required")

    if order not in (2, 4, 6):
        raise ValueError("Supported orders: 2, 4, 6")

    h = pi / n

    deficit = 5 * h**2 / 24

    if order >= 4:
        deficit -= 79 * h**4 / 5760

    if order >= 6:
        deficit += 361 * h**6 / 322560

    return deficit


def asymptotic_spherical_area(n, radius=1.0, order=6):
    if radius <= 0:
        raise ValueError("Radius must be positive")

    return (
        4 * pi * radius**2
        * (1 - asymptotic_area_deficit(n, order))
    )

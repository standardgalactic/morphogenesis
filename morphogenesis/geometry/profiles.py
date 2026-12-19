from math import sin, cos, tau


def rectangle(width=1.0, depth=1.0):
    if min(width, depth) <= 0:
        raise ValueError("Dimensions must be positive")

    x = width / 2
    y = depth / 2

    return [
        (-x, -y),
        ( x, -y),
        ( x,  y),
        (-x,  y),
    ]


def ellipse(rx=1.0, ry=1.0, segments=64):
    if min(rx, ry) <= 0 or segments < 3:
        raise ValueError("Invalid ellipse parameters")

    return [
        (
            rx * cos(tau*i/segments),
            ry * sin(tau*i/segments),
        )
        for i in range(segments)
    ]


def circle(radius=1.0, segments=64):
    return ellipse(radius, radius, segments)


def regular_polygon(sides=6, radius=1.0):
    return circle(radius, sides)


def star(points=5, outer=1.0, inner=0.5):
    if points < 3 or not 0 < inner < outer:
        raise ValueError("Invalid star parameters")

    profile = []

    for i in range(2*points):
        radius = outer if i % 2 == 0 else inner
        angle = tau*i/(2*points)

        profile.append((
            radius*cos(angle),
            radius*sin(angle),
        ))

    return profile


def signed_area(profile):
    return 0.5 * sum(
        x1*y2 - x2*y1
        for (x1, y1), (x2, y2) in zip(
            profile,
            profile[1:] + profile[:1],
        )
    )


def arched_profile(
    radius=1.5,
    wall_height=2.0,
    segments=32,
):
    from math import pi, sin, cos

    if min(radius, wall_height) <= 0:
        raise ValueError("Invalid dimensions")

    if segments < 4:
        raise ValueError("Insufficient subdivisions")

    floor = -wall_height/2
    spring = wall_height/2

    profile = [
        (-radius, floor),
        (radius, floor),
    ]

    for i in range(segments+1):
        angle = pi*i/segments

        profile.append((
            radius*cos(angle),
            spring + radius*sin(angle),
        ))

    return profile

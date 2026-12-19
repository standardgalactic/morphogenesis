from math import sin, cos, tau


def generate_torus(
    major_radius=2.0,
    minor_radius=0.5,
    major_segments=128,
    minor_segments=32,
):
    if not 0 < minor_radius < major_radius:
        raise ValueError("Require 0 < minor_radius < major_radius")

    if min(major_segments, minor_segments) < 3:
        raise ValueError("At least three segments required")

    vertices = []
    faces = []

    for i in range(major_segments):
        u = tau * i / major_segments

        for j in range(minor_segments):
            v = tau * j / minor_segments

            radius = major_radius + minor_radius * cos(v)

            vertices.append((
                radius * cos(u),
                radius * sin(u),
                minor_radius * sin(v),
            ))

    def index(i, j):
        return (
            (i % major_segments) * minor_segments
            + (j % minor_segments)
        )

    for i in range(major_segments):
        for j in range(minor_segments):
            faces.append((
                index(i, j),
                index(i + 1, j),
                index(i + 1, j + 1),
                index(i, j + 1),
            ))

    return vertices, faces

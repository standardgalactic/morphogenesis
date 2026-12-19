from math import fsum

from morphogenesis.differential.vector import (
    dot,
    cross,
    norm,
    triangle_area,
)

from morphogenesis.operators.triangulation import triangulate


def surface_area(vertices, faces):
    return fsum(
        triangle_area(
            vertices[i],
            vertices[j],
            vertices[k],
        )
        for i, j, k in triangulate(vertices, faces)
    )


def signed_volume(vertices, faces):
    return fsum(
        dot(
            vertices[i],
            cross(vertices[j], vertices[k]),
        ) / 6
        for i, j, k in triangulate(vertices, faces)
    )


def centroid(vertices):
    n = len(vertices)

    return tuple(
        fsum(vertex[k] for vertex in vertices) / n
        for k in range(3)
    )


def mean_radius(vertices):
    center = centroid(vertices)

    return fsum(
        norm(tuple(a - b for a, b in zip(vertex, center)))
        for vertex in vertices
    ) / len(vertices)

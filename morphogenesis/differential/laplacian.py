from collections import defaultdict, Counter

from morphogenesis.differential.vector import (
    add,
    sub,
    scale,
    norm,
    triangle_area,
    cotangent,
)

from morphogenesis.operators.triangulation import triangulate


def cotangent_laplacian(vertices, faces):
    triangles = triangulate(vertices, faces)

    areas = [0.0] * len(vertices)
    weights = defaultdict(float)
    incidence = Counter()

    def edge(i, j):
        return tuple(sorted((i, j)))

    for i, j, k in triangles:
        a, b, c = vertices[i], vertices[j], vertices[k]

        area = triangle_area(a, b, c)

        if area <= 0:
            raise ValueError("Degenerate triangle")

        for index in (i, j, k):
            areas[index] += area / 3

        weights[edge(j, k)] += cotangent(
            sub(b, a), sub(c, a)
        )

        weights[edge(k, i)] += cotangent(
            sub(a, b), sub(c, b)
        )

        weights[edge(i, j)] += cotangent(
            sub(a, c), sub(b, c)
        )

        incidence[edge(i, j)] += 1
        incidence[edge(j, k)] += 1
        incidence[edge(k, i)] += 1

    vectors = [(0.0, 0.0, 0.0) for _ in vertices]
    stiffness = [0.0] * len(vertices)

    for (i, j), weight in weights.items():
        difference = scale(
            sub(vertices[j], vertices[i]),
            weight,
        )

        vectors[i] = add(vectors[i], difference)
        vectors[j] = sub(vectors[j], difference)

        stiffness[i] += abs(weight)
        stiffness[j] += abs(weight)

    boundary = set()

    for (i, j), count in incidence.items():
        if count == 1:
            boundary.update((i, j))

    if any(area <= 0 for area in areas):
        raise ValueError("Zero vertex area")

    vectors = [
        scale(vector, 1 / (2 * area))
        for vector, area in zip(vectors, areas)
    ]

    rates = [
        weight / (2 * area)
        for weight, area in zip(stiffness, areas)
    ]

    return {
        "vectors": vectors,
        "areas": areas,
        "boundary": boundary,
        "maximum_rate": max(rates),
        "triangles": triangles,
    }

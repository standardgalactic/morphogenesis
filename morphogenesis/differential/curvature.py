from collections import defaultdict, Counter
from math import pi, fsum

from .vector import (
    add,
    sub,
    scale,
    norm,
    angle,
    distance,
    triangle_area,
    cotangent,
)

from morphogenesis.operators.triangulation import triangulate
from morphogenesis.topology.analysis import analyze_topology


def analyze_geometry(vertices, faces):
    topology = analyze_topology(vertices, faces)

    if not topology["manifold"]:
        raise ValueError("Curvature analysis requires a manifold mesh")

    triangles = triangulate(vertices, faces)
    n = len(vertices)

    vertex_areas = [0.0] * n
    angle_sums = [0.0] * n
    edge_counts = Counter()
    edge_weights = defaultdict(float)

    total_area = 0.0
    degenerate_triangles = 0

    def edge(a, b):
        return tuple(sorted((a, b)))

    for i, j, k in triangles:
        a, b, c = vertices[i], vertices[j], vertices[k]

        area = triangle_area(a, b, c)

        if area == 0:
            degenerate_triangles += 1
            continue

        total_area += area

        for index in (i, j, k):
            vertex_areas[index] += area / 3.0

        ab = sub(b, a)
        ac = sub(c, a)

        ba = sub(a, b)
        bc = sub(c, b)

        ca = sub(a, c)
        cb = sub(b, c)

        angle_sums[i] += angle(ab, ac)
        angle_sums[j] += angle(ba, bc)
        angle_sums[k] += angle(ca, cb)

        edge_counts[edge(i, j)] += 1
        edge_counts[edge(j, k)] += 1
        edge_counts[edge(k, i)] += 1

        edge_weights[edge(j, k)] += cotangent(ab, ac)
        edge_weights[edge(k, i)] += cotangent(ba, bc)
        edge_weights[edge(i, j)] += cotangent(ca, cb)

    if degenerate_triangles:
        raise ValueError(
            f"Detected {degenerate_triangles} degenerate triangles"
        )

    boundary_vertices = set()

    for (i, j), count in edge_counts.items():
        if count == 1:
            boundary_vertices.update((i, j))

    defects = []
    gaussian = []

    for i in range(n):
        reference = pi if i in boundary_vertices else 2 * pi
        defect = reference - angle_sums[i]

        defects.append(defect)

        if i in boundary_vertices:
            gaussian.append(None)
        else:
            gaussian.append(defect / vertex_areas[i])

    laplacian = [(0.0, 0.0, 0.0) for _ in vertices]

    for (i, j), weight in edge_weights.items():
        difference = scale(
            sub(vertices[j], vertices[i]),
            weight,
        )

        laplacian[i] = add(laplacian[i], difference)
        laplacian[j] = sub(laplacian[j], difference)

    mean_curvature = []

    for i in range(n):
        if i in boundary_vertices:
            mean_curvature.append(None)
        else:
            H = norm(laplacian[i]) / (4 * vertex_areas[i])
            mean_curvature.append(H)

    interior_defect = fsum(
        defects[i]
        for i in range(n)
        if i not in boundary_vertices
    )

    boundary_defect = fsum(
        defects[i]
        for i in boundary_vertices
    )

    total_defect = fsum(defects)
    expected = 2 * pi * topology["euler_characteristic"]

    edge_lengths = [
        distance(vertices[i], vertices[j])
        for i, j in edge_counts
    ]

    valid_gaussian = [
        value for value in gaussian
        if value is not None
    ]

    valid_mean = [
        value for value in mean_curvature
        if value is not None
    ]

    def statistics(values):
        if not values:
            return None

        return {
            "min": min(values),
            "max": max(values),
            "mean": fsum(values) / len(values),
        }

    willmore = fsum(
        mean_curvature[i] ** 2 * vertex_areas[i]
        for i in range(n)
        if mean_curvature[i] is not None
    )

    return {
        "topology": topology,
        "triangles": len(triangles),
        "surface_area": total_area,
        "boundary_vertices": len(boundary_vertices),
        "interior_angle_defect": interior_defect,
        "boundary_angle_defect": boundary_defect,
        "total_angle_defect": total_defect,
        "expected_angle_defect": expected,
        "gauss_bonnet_residual": total_defect - expected,
        "geometric_euler_characteristic": total_defect / (2 * pi),
        "gaussian_curvature": statistics(valid_gaussian),
        "mean_curvature": statistics(valid_mean),
        "edge_length": statistics(edge_lengths),
        "interior_willmore_estimate": willmore,
        "vertex_data": {
            "areas": vertex_areas,
            "angle_defects": defects,
            "gaussian_curvature": gaussian,
            "mean_curvature": mean_curvature,
        },
    }

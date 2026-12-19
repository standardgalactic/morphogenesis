"""Exact-coordinate boundary extraction for orthogonal solids."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Box:
    xmin: float
    ymin: float
    zmin: float
    xmax: float
    ymax: float
    zmax: float

    def __post_init__(self):
        coordinates = (
            self.xmin, self.ymin, self.zmin,
            self.xmax, self.ymax, self.zmax,
        )

        if not all(isfinite(v) for v in coordinates):
            raise ValueError("Box coordinates must be finite")

        if not (
            self.xmin < self.xmax
            and self.ymin < self.ymax
            and self.zmin < self.zmax
        ):
            raise ValueError("Box must have positive volume")

    @property
    def volume(self):
        return (
            (self.xmax - self.xmin)
            * (self.ymax - self.ymin)
            * (self.zmax - self.zmin)
        )


def merge_coordinates(values, tolerance):
    """Merge numerically coincident coordinate planes."""

    result = []

    for value in sorted(set(values)):
        if not result or value - result[-1] > tolerance:
            result.append(value)

    return result


def coordinate_index(values, value, tolerance):
    index = min(
        range(len(values)),
        key=lambda i: abs(values[i] - value),
    )

    if abs(values[index] - value) > tolerance:
        raise ValueError("Coordinate cannot be resolved")

    return index


def extract_boundary(
    positive,
    negative=(),
    tolerance=1e-8,
    max_cells=100000,
    max_boxes=1024,
):
    """Extract the boundary of a union minus a union of boxes."""

    positive = tuple(positive)
    negative = tuple(negative)

    if not positive:
        raise ValueError("At least one positive box is required")

    if not isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Tolerance must be finite and positive")

    if max_cells < 1 or max_boxes < 1:
        raise ValueError("Computational limits must be positive")

    boxes = positive + negative

    if len(boxes) > max_boxes:
        raise ValueError("Box budget exceeded")

    xs = merge_coordinates(
        [v for b in boxes for v in (b.xmin, b.xmax)],
        tolerance,
    )

    ys = merge_coordinates(
        [v for b in boxes for v in (b.ymin, b.ymax)],
        tolerance,
    )

    zs = merge_coordinates(
        [v for b in boxes for v in (b.zmin, b.zmax)],
        tolerance,
    )

    nx = len(xs) - 1
    ny = len(ys) - 1
    nz = len(zs) - 1

    cell_count = nx * ny * nz

    if cell_count > max_cells:
        raise ValueError(
            f"Occupancy cell budget exceeded: {cell_count}"
        )

    occupied = set()

    def cells(box):
        i0 = coordinate_index(xs, box.xmin, tolerance)
        i1 = coordinate_index(xs, box.xmax, tolerance)

        j0 = coordinate_index(ys, box.ymin, tolerance)
        j1 = coordinate_index(ys, box.ymax, tolerance)

        k0 = coordinate_index(zs, box.zmin, tolerance)
        k1 = coordinate_index(zs, box.zmax, tolerance)

        if i0 >= i1 or j0 >= j1 or k0 >= k1:
            raise ValueError("Box collapsed under coordinate tolerance")

        for i in range(i0, i1):
            for j in range(j0, j1):
                for k in range(k0, k1):
                    yield i, j, k

    for box in positive:
        occupied.update(cells(box))

    for box in negative:
        occupied.difference_update(cells(box))

    vertices = []
    faces = []
    indices = {}

    def vertex(key):
        if key not in indices:
            i, j, k = key
            indices[key] = len(vertices)
            vertices.append((xs[i], ys[j], zs[k]))

        return indices[key]

    for i, j, k in sorted(occupied):
        a = (i, j, k)
        b = (i + 1, j, k)
        c = (i + 1, j + 1, k)
        d = (i, j + 1, k)

        e = (i, j, k + 1)
        f = (i + 1, j, k + 1)
        g = (i + 1, j + 1, k + 1)
        h = (i, j + 1, k + 1)

        boundaries = (
            ((i - 1, j, k), (a, e, h, d)),
            ((i + 1, j, k), (b, c, g, f)),
            ((i, j - 1, k), (a, b, f, e)),
            ((i, j + 1, k), (d, h, g, c)),
            ((i, j, k - 1), (a, d, c, b)),
            ((i, j, k + 1), (e, f, g, h)),
        )

        for neighbor, corners in boundaries:
            if neighbor not in occupied:
                faces.append(
                    tuple(vertex(key) for key in corners)
                )

    volume = sum(
        (xs[i + 1] - xs[i])
        * (ys[j + 1] - ys[j])
        * (zs[k + 1] - zs[k])
        for i, j, k in occupied
    )

    return {
        "vertices": vertices,
        "faces": faces,
        "grid_shape": (nx, ny, nz),
        "candidate_cells": cell_count,
        "occupied_cells": len(occupied),
        "material_volume": volume,
    }

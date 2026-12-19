"""Continuous architectural shells for rectilinear corridors."""

from dataclasses import dataclass
from math import isfinite

from morphogenesis.spatial.routing import (
    Rectangle,
    manhattan,
    simplify_path,
)


def footprint_rectangles(points, radius):
    """Construct a rectilinear footprint with square corner joins."""

    rectangles = []

    for a, b in zip(points, points[1:]):
        if a[0] == b[0]:
            lower, upper = sorted((a[1], b[1]))

            rectangles.append(
                Rectangle(
                    a[0] - radius,
                    lower,
                    a[0] + radius,
                    upper,
                )
            )

        elif a[1] == b[1]:
            lower, upper = sorted((a[0], b[0]))

            rectangles.append(
                Rectangle(
                    lower,
                    a[1] - radius,
                    upper,
                    a[1] + radius,
                )
            )

        else:
            raise ValueError("Corridor segments must be orthogonal")

    for x, y in points[1:-1]:
        rectangles.append(
            Rectangle(
                x - radius,
                y - radius,
                x + radius,
                y + radius,
            )
        )

    return tuple(rectangles)


def rectangles_overlap(a, b):
    return (
        max(a.xmin, b.xmin) < min(a.xmax, b.xmax)
        and max(a.ymin, b.ymin) < min(a.ymax, b.ymax)
    )


@dataclass(frozen=True)
class RoutedCorridor:
    name: str
    points: tuple
    width: float = 1.2
    height: float = 2.2
    thickness: float = 0.2
    elevation: float = 0.0

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Corridor requires a name")

        dimensions = (
            self.width,
            self.height,
            self.thickness,
        )

        if not all(isfinite(v) and v > 0 for v in dimensions):
            raise ValueError("Invalid corridor dimensions")

        if not isfinite(self.elevation):
            raise ValueError("Invalid elevation")

        points = tuple(
            tuple(float(v) for v in point)
            for point in self.points
        )

        if any(len(point) != 2 for point in points):
            raise ValueError("Points must be two-dimensional")

        if not all(isfinite(v) for point in points for v in point):
            raise ValueError("Points must be finite")

        points = simplify_path(points)

        if len(points) < 2:
            raise ValueError("Corridor requires two distinct points")

        radius = self.width / 2 + self.thickness

        for a, b in zip(points, points[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise ValueError("Corridor segments must be orthogonal")

            if manhattan(a, b) <= 2 * radius:
                raise ValueError(
                    "Segment is too short for the corridor envelope"
                )

        for a, b, c in zip(points, points[1:], points[2:]):
            if a[0] == b[0] == c[0] or a[1] == b[1] == c[1]:
                raise ValueError("Reversing corridor segments")

        if len(points) > 65:
            raise ValueError("Corridor waypoint limit exceeded")

        object.__setattr__(self, "points", points)

        segments = footprint_rectangles(points, radius)
        segments = segments[:len(points) - 1]

        for i, first in enumerate(segments):
            for j in range(i + 2, len(segments)):
                if rectangles_overlap(first, segments[j]):
                    raise ValueError(
                        "Nonadjacent corridor segments overlap"
                    )

    @property
    def length(self):
        return sum(
            manhattan(a, b)
            for a, b in zip(self.points, self.points[1:])
        )

    @property
    def bends(self):
        return len(self.points) - 2

    def footprint(self):
        return footprint_rectangles(
            self.points,
            self.width / 2 + self.thickness,
        )

    def collides(self, obstacles):
        return any(
            rectangles_overlap(part, obstacle)
            for part in self.footprint()
            for obstacle in obstacles
        )

    def manifest(self):
        return {
            "name": self.name,
            "points": self.points,
            "width": self.width,
            "height": self.height,
            "thickness": self.thickness,
            "elevation": self.elevation,
            "length": self.length,
            "bends": self.bends,
        }

    def mesh(self, max_cells=50000):
        """Extract the welded boundary of the corridor material."""

        outer = self.footprint()

        inner = footprint_rectangles(
            self.points,
            self.width / 2,
        )

        xs = sorted({
            coordinate
            for rectangle in outer + inner
            for coordinate in (rectangle.xmin, rectangle.xmax)
        })

        ys = sorted({
            coordinate
            for rectangle in outer + inner
            for coordinate in (rectangle.ymin, rectangle.ymax)
        })

        z = self.elevation

        zs = [
            z - self.thickness,
            z,
            z + self.height,
            z + self.height + self.thickness,
        ]

        nx = len(xs) - 1
        ny = len(ys) - 1
        nz = len(zs) - 1

        if nx * ny * nz > max_cells:
            raise ValueError("Corridor mesh cell budget exceeded")

        occupied = set()

        for i in range(nx):
            for j in range(ny):
                point = (
                    (xs[i] + xs[i + 1]) / 2,
                    (ys[j] + ys[j + 1]) / 2,
                )

                if not any(
                    r.contains_interior(point) for r in outer
                ):
                    continue

                passage = any(
                    r.contains_interior(point) for r in inner
                )

                for k in range(nz):
                    if k == 1 and passage:
                        continue

                    occupied.add((i, j, k))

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

        return vertices, faces

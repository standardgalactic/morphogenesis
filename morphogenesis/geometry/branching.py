"""Bounded, seed-reproducible branching skeletons and tapered strand meshes."""

from dataclasses import dataclass
from math import cos, sin, sqrt, tau
from random import Random


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def scale(a, s):
    return tuple(s*x for x in a)


def sub(a, b):
    return add(a, scale(b, -1))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def unit(a):
    length = sqrt(dot(a, a))
    if length < 1e-12:
        raise ValueError("Degenerate branch direction")
    return scale(a, 1/length)


def frame(t):
    ref = (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0)
    u = unit(cross(ref, t))
    return u, cross(t, u)


@dataclass(frozen=True)
class Style:
    depth: int
    forks: int
    length: float
    radius: float
    decay: float
    spread: float
    bend: float
    bias: float
    direction: tuple
    planar: bool = False


STYLES = {
    "winter_tree": Style(6, 2, 1.5, .16, .69, .73, .17, .19, (0, 0, 1)),
    "antler_coral": Style(4, 3, .49, .16, .74, .93, .24, .38, (0, 0, 1)),
    "exposed_roots": Style(5, 3, .65, .17, .67, 1.02, .22, .09, (0, 0, -1)),
    "gilded_filigree": Style(6, 2, .95, .08, .67, .61, .27, .0, (0, 0, 1), True),
}
MAX_BRANCHES = 512
MAX_DEPTH = 8
SIDES = 10
STEPS = 8


@dataclass(frozen=True)
class Branch:
    parent: int | None
    level: int
    points: tuple
    radius: float
    tip_radius: float


def predicted_count(forks, depth):
    if type(forks) is not int or not 2 <= forks <= 3:
        raise ValueError("Fork count must be 2 or 3")
    if type(depth) is not int or not 0 <= depth <= MAX_DEPTH:
        raise ValueError("Depth must be between 0 and 8")
    return (forks**(depth+1)-1)//(forks-1)


def grow(preset, seed=17, depth=None, forks=None):
    style = STYLES[preset]
    depth = style.depth if depth is None else depth
    forks = style.forks if forks is None else forks
    expected = predicted_count(forks, depth)
    if expected > MAX_BRANCHES:
        raise ValueError(f"Predicted {expected} branches exceeds budget {MAX_BRANCHES}")
    if type(seed) is not int or not 0 <= seed <= 2**32-1:
        raise ValueError("Seed must be an unsigned 32-bit integer")
    rng = Random(seed)
    branches = []

    def visit(parent, level, start, direction, length, radius):
        u, v = frame(direction)
        phase = rng.uniform(0, tau)
        if style.planar:
            # Planar ornaments bend in the XZ plane, with seed-controlled magnitude.
            bend_dir = (direction[2], 0, -direction[0])
            bend_dir = scale(bend_dir, rng.choice((-1, 1)))
        else:
            bend_dir = add(scale(u, cos(phase)), scale(v, sin(phase)))
        curvature = style.bend * rng.uniform(.55, 1)
        points = tuple(
            add(start, scale(add(scale(direction, k/STEPS),
                                 scale(bend_dir, curvature*(k/STEPS)**2)), length))
            for k in range(STEPS+1)
        )
        tip_radius = radius*((.74 if preset == "antler_coral" else .42) if level == depth else .82)
        index = len(branches)
        branches.append(Branch(parent, level, points, radius, tip_radius))
        if level == depth:
            return
        forward = unit(sub(points[-1], points[-2]))
        u, v = frame(forward)
        phase = rng.uniform(0, tau)
        for j in range(forks):
            angle = style.spread*rng.uniform(.80, 1.20)
            if preset == "winter_tree" and j == 0:
                angle *= .48
            if style.planar:
                p = (forward[2], 0, -forward[0])
                lateral = scale(p, -1 if j == 0 else 1)
                if forks == 3 and j == 2:
                    angle *= .16
            else:
                a = phase+tau*j/forks
                lateral = add(scale(u, cos(a)), scale(v, sin(a)))
            child_direction = unit(add(add(scale(forward, cos(angle)),
                                           scale(lateral, sin(angle))),
                                       scale(style.direction, style.bias)))
            # Child centerlines share the parent's exact endpoint.
            child_length = length*style.decay*rng.uniform(.87, 1.13)
            child_radius = radius*.97/sqrt(forks)
            visit(index, level+1, points[-1], child_direction, child_length, child_radius)

    visit(None, 0, (0, 0, 0), style.direction, style.length, style.radius)
    assert len(branches) == expected
    return tuple(branches)


def branch_mesh(branches):
    """Closed tapered tubes; overlapping at the joints, not a Boolean union."""
    vertices, faces = [], []
    for branch in branches:
        points = branch.points
        # Extend the child backwards into its parent to conceal the end cap.
        if branch.parent is not None:
            tangent = unit(sub(points[1], points[0]))
            points = (sub(points[0], scale(tangent, branch.radius*.55)),)+points[1:]
        n = len(points)
        offset = len(vertices)
        last_u = None
        for i, p in enumerate(points):
            t = unit(sub(points[min(i+1, n-1)], points[max(i-1, 0)]))
            # Transport the frame by projecting the preceding normal.
            if last_u is None:
                u, v = frame(t)
            else:
                u = unit(sub(last_u, scale(t, dot(last_u, t))))
                v = cross(t, u)
            last_u = u
            q = i/(n-1)
            radius = branch.radius*(1-q)+branch.tip_radius*q
            for j in range(SIDES):
                a = tau*j/SIDES
                vertices.append(add(p, scale(add(scale(u, cos(a)), scale(v, sin(a))), radius)))
        for i in range(n-1):
            for j in range(SIDES):
                k = (j+1)%SIDES
                a = offset+i*SIDES
                faces.append((a+j, a+k, a+SIDES+k, a+SIDES+j))
        faces.append(tuple(offset+j for j in reversed(range(SIDES))))
        faces.append(tuple(offset+(n-1)*SIDES+j for j in range(SIDES)))
    return vertices, faces


def metrics(branches):
    levels = {}
    length = 0.
    for b in branches:
        levels[b.level] = levels.get(b.level, 0)+1
        length += sum(sqrt(dot(sub(y, x), sub(y, x)))
                      for x, y in zip(b.points, b.points[1:]))
    depth = max(levels)
    return {"branches": len(branches), "depth": depth, "tips": levels[depth],
            "levels": levels, "centerline_length": length}

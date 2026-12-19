"""Bounded rectilinear routing through rectangular obstacle fields."""

from dataclasses import dataclass
from heapq import heappop, heappush
from math import isfinite


class RoutingError(ValueError):
    """No admissible route was found within the supplied constraints."""


@dataclass(frozen=True)
class Rectangle:
    xmin: float
    ymin: float
    xmax: float
    ymax: float

    def __post_init__(self):
        values = (
            self.xmin, self.ymin,
            self.xmax, self.ymax,
        )

        if not all(isfinite(v) for v in values):
            raise ValueError("Rectangle coordinates must be finite")

        if self.xmin >= self.xmax or self.ymin >= self.ymax:
            raise ValueError("Rectangle must have positive area")

    def expanded(self, margin):
        if not isfinite(margin) or margin < 0:
            raise ValueError("Invalid expansion margin")

        return Rectangle(
            self.xmin - margin,
            self.ymin - margin,
            self.xmax + margin,
            self.ymax + margin,
        )

    def contains_interior(self, point):
        x, y = point

        return (
            self.xmin < x < self.xmax
            and self.ymin < y < self.ymax
        )


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def segment_clear(a, b, obstacles):
    """Test an orthogonal segment against obstacle interiors."""

    if a == b:
        return not any(
            obstacle.contains_interior(a)
            for obstacle in obstacles
        )

    if a[0] == b[0]:
        x = a[0]
        lower, upper = sorted((a[1], b[1]))

        for obstacle in obstacles:
            if (
                obstacle.xmin < x < obstacle.xmax
                and max(lower, obstacle.ymin)
                < min(upper, obstacle.ymax)
            ):
                return False

    elif a[1] == b[1]:
        y = a[1]
        lower, upper = sorted((a[0], b[0]))

        for obstacle in obstacles:
            if (
                obstacle.ymin < y < obstacle.ymax
                and max(lower, obstacle.xmin)
                < min(upper, obstacle.xmax)
            ):
                return False

    else:
        raise ValueError("Segment must be orthogonal")

    return True


def simplify_path(points):
    """Remove repeated points and redundant collinear waypoints."""

    result = []

    for point in points:
        point = tuple(point)

        if result and point == result[-1]:
            continue

        result.append(point)

        while len(result) >= 3:
            a, b, c = result[-3:]

            collinear = (
                a[0] == b[0] == c[0]
                or a[1] == b[1] == c[1]
            )

            if (
                collinear
                and manhattan(a, c)
                == manhattan(a, b) + manhattan(b, c)
            ):
                result.pop(-2)
            else:
                break

    return tuple(result)


@dataclass(frozen=True)
class Route:
    points: tuple
    length: float
    bends: int
    candidate_nodes: int
    expanded_states: int
    cost: float

    def manifest(self):
        return {
            "points": self.points,
            "length": self.length,
            "bends": self.bends,
            "candidate_nodes": self.candidate_nodes,
            "expanded_states": self.expanded_states,
            "cost": self.cost,
        }


def route_rectilinear(
    start,
    finish,
    obstacles=(),
    clearance=0.0,
    bend_penalty=0.25,
    max_candidates=4096,
    max_expansions=20000,
    max_obstacles=64,
):
    """Find a bounded minimum-cost route on a rectilinear graph."""

    start = tuple(float(v) for v in start)
    finish = tuple(float(v) for v in finish)

    if len(start) != 2 or len(finish) != 2:
        raise ValueError("Endpoints must be two-dimensional")

    if not all(isfinite(v) for v in start + finish):
        raise ValueError("Endpoints must be finite")

    if not isfinite(clearance) or clearance < 0:
        raise ValueError("Clearance must be finite and nonnegative")

    if not isfinite(bend_penalty) or bend_penalty < 0:
        raise ValueError("Bend penalty must be finite and nonnegative")

    if min(max_candidates, max_expansions, max_obstacles) < 1:
        raise ValueError("Computational limits must be positive")

    obstacles = tuple(obstacles)

    if len(obstacles) > max_obstacles:
        raise RoutingError("Obstacle limit exceeded")

    obstacles = tuple(
        obstacle.expanded(clearance)
        for obstacle in obstacles
    )

    for point in (start, finish):
        if any(
            obstacle.contains_interior(point)
            for obstacle in obstacles
        ):
            raise RoutingError("Endpoint lies inside expanded obstacle")

    if start == finish:
        return Route((start,), 0.0, 0, 1, 0, 0.0)

    xs = {start[0], finish[0]}
    ys = {start[1], finish[1]}

    for obstacle in obstacles:
        xs.update((obstacle.xmin, obstacle.xmax))
        ys.update((obstacle.ymin, obstacle.ymax))

    xs = sorted(xs)
    ys = sorted(ys)

    if len(xs) * len(ys) > max_candidates:
        raise RoutingError("Candidate coordinate budget exceeded")

    nodes = {
        (x, y)
        for x in xs
        for y in ys
        if not any(
            obstacle.contains_interior((x, y))
            for obstacle in obstacles
        )
    }

    adjacency = {point: [] for point in nodes}

    def connect(a, b, axis):
        if segment_clear(a, b, obstacles):
            length = manhattan(a, b)

            adjacency[a].append((b, axis, length))
            adjacency[b].append((a, axis, length))

    for y in ys:
        row = [(x, y) for x in xs if (x, y) in nodes]

        for a, b in zip(row, row[1:]):
            connect(a, b, 0)

    for x in xs:
        column = [(x, y) for y in ys if (x, y) in nodes]

        for a, b in zip(column, column[1:]):
            connect(a, b, 1)

    # Direction is part of the search state because bends have a cost.
    # -1 denotes the absence of an incoming direction.

    initial = (start, -1)

    distances = {initial: 0.0}
    parents = {}

    queue = [
        (manhattan(start, finish), 0.0, initial)
    ]

    expansions = 0
    terminal = None

    while queue:
        _, cost, state = heappop(queue)

        if cost != distances.get(state):
            continue

        expansions += 1

        if expansions > max_expansions:
            raise RoutingError("Search expansion budget exceeded")

        point, previous_axis = state

        if point == finish:
            terminal = state
            break

        for neighbor, axis, length in sorted(adjacency[point]):
            turn = previous_axis != -1 and previous_axis != axis

            new_cost = (
                cost
                + length
                + bend_penalty * int(turn)
            )

            successor = (neighbor, axis)

            if new_cost >= distances.get(successor, float("inf")):
                continue

            distances[successor] = new_cost
            parents[successor] = state

            priority = new_cost + manhattan(neighbor, finish)

            heappush(
                queue,
                (priority, new_cost, successor),
            )

    if terminal is None:
        raise RoutingError("No admissible rectilinear route")

    points = []
    state = terminal

    while True:
        points.append(state[0])

        if state == initial:
            break

        state = parents[state]

    points = simplify_path(reversed(points))

    length = sum(
        manhattan(a, b)
        for a, b in zip(points, points[1:])
    )

    bends = max(0, len(points) - 2)

    return Route(
        points=points,
        length=length,
        bends=bends,
        candidate_nodes=len(nodes),
        expanded_states=expansions,
        cost=distances[terminal],
    )

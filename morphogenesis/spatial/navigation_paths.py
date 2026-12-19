"""Bounded weighted pathfinding over navigation graphs."""

from dataclasses import dataclass
from heapq import heappop, heappush


@dataclass(frozen=True)
class NavigationPath:
    rooms: tuple
    distance: float
    connections: int
    minimum_width: float | None
    minimum_height: float | None
    maximum_step: float

    def manifest(self):
        return {
            "rooms": self.rooms,
            "distance": self.distance,
            "connections": self.connections,
            "minimum_width": self.minimum_width,
            "minimum_height": self.minimum_height,
            "maximum_step": self.maximum_step,
        }


def shortest_navigation_path(
    graph,
    source,
    destination,
    excluded_edges=(),
    max_expansions=4096,
):
    """Return the shortest admissible path, or None."""

    if source not in graph.nodes:
        raise ValueError(f"Unknown source: {source}")

    if destination not in graph.nodes:
        raise ValueError(f"Unknown destination: {destination}")

    if max_expansions < 1:
        raise ValueError("Expansion budget must be positive")

    for name in (source, destination):
        if not graph.nodes[name]["clearance"]["admissible"]:
            return None

    excluded = {
        tuple(sorted(pair))
        for pair in excluded_edges
    }

    distances = {source: 0.0}
    parents = {}

    queue = [(0.0, source)]
    expansions = 0

    while queue:
        distance, name = heappop(queue)

        if distance != distances.get(name):
            continue

        expansions += 1

        if expansions > max_expansions:
            raise ValueError("Navigation expansion budget exceeded")

        if name == destination:
            break

        for neighbor, edge in graph.neighbors(name):
            if tuple(sorted((name, neighbor))) in excluded:
                continue

            candidate = distance + edge.distance

            if candidate >= distances.get(
                neighbor, float("inf")
            ):
                continue

            distances[neighbor] = candidate
            parents[neighbor] = (name, edge)

            heappush(queue, (candidate, neighbor))

    if destination not in distances:
        return None

    rooms = [destination]
    edges = []

    while rooms[-1] != source:
        parent, edge = parents[rooms[-1]]

        rooms.append(parent)
        edges.append(edge)

    rooms.reverse()
    edges.reverse()

    return NavigationPath(
        rooms=tuple(rooms),
        distance=distances[destination],
        connections=len(edges),
        minimum_width=min(
            (edge.clearance["width"] for edge in edges),
            default=None,
        ),
        minimum_height=min(
            (edge.clearance["height"] for edge in edges),
            default=None,
        ),
        maximum_step=max(
            (edge.clearance["step"] for edge in edges),
            default=0.0,
        ),
    )


def reachable_rooms(graph, source):
    """Return all admissible rooms reachable from a source."""

    if source not in graph.nodes:
        raise ValueError(f"Unknown source: {source}")

    if not graph.nodes[source]["clearance"]["admissible"]:
        return ()

    visited = set()
    stack = [source]

    while stack:
        name = stack.pop()

        if name in visited:
            continue

        visited.add(name)

        stack.extend(
            neighbor
            for neighbor, _ in graph.neighbors(name)
            if neighbor not in visited
        )

    return tuple(sorted(visited))


def alternative_navigation_path(
    graph,
    source,
    destination,
    max_expansions=4096,
    max_alternatives=128,
):
    """Find a shortest alternative room sequence."""

    primary = shortest_navigation_path(
        graph,
        source,
        destination,
        max_expansions=max_expansions,
    )

    if primary is None:
        return None

    pairs = tuple(zip(
        primary.rooms,
        primary.rooms[1:],
    ))

    if len(pairs) > max_alternatives:
        raise ValueError("Alternative route budget exceeded")

    alternatives = []

    for pair in pairs:
        candidate = shortest_navigation_path(
            graph,
            source,
            destination,
            excluded_edges=(pair,),
            max_expansions=max_expansions,
        )

        if candidate is not None:
            alternatives.append(candidate)

    if not alternatives:
        return None

    return min(
        alternatives,
        key=lambda path: (
            path.distance,
            path.rooms,
        ),
    )

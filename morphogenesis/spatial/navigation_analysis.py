"""Structural analysis of admissible architectural networks."""

from .navigation_paths import reachable_rooms


def navigation_components(
    graph,
    excluded_room=None,
    excluded_edge=None,
):
    """Find components of the admissible room network."""

    remaining = {
        name
        for name, record in graph.nodes.items()
        if record["clearance"]["admissible"]
        and name != excluded_room
    }

    components = []

    while remaining:
        seed = min(remaining)
        stack = [seed]
        component = set()

        while stack:
            name = stack.pop()

            if name not in remaining:
                continue

            remaining.remove(name)
            component.add(name)

            for neighbor, edge in graph.neighbors(name):
                if edge is excluded_edge:
                    continue

                if neighbor in remaining:
                    stack.append(neighbor)

        components.append(tuple(sorted(component)))

    return tuple(components)


def analyze_navigation(
    graph,
    entrance=None,
    max_removal_checks=1024,
):
    """Analyze accessibility, redundancy and structural vulnerability."""

    admissible = sorted(
        name
        for name, record in graph.nodes.items()
        if record["clearance"]["admissible"]
    )

    if len(admissible) + len(graph.edges) > max_removal_checks:
        raise ValueError("Navigation removal budget exceeded")

    components = navigation_components(graph)
    component_count = len(components)

    articulation_points = []

    for name in admissible:
        reduced = navigation_components(
            graph,
            excluded_room=name,
        )

        if len(reduced) > component_count:
            articulation_points.append(name)

    bridges = []

    for edge in graph.edges:
        reduced = navigation_components(
            graph,
            excluded_edge=edge,
        )

        if len(reduced) > component_count:
            bridges.append(tuple(sorted((
                edge.source,
                edge.destination,
            ))))

    bridges.sort()

    degrees = {
        name: len(graph.neighbors(name))
        for name in admissible
    }

    vertices = len(admissible)
    edges = len(graph.edges)

    if entrance is None and admissible:
        entrance = admissible[0]

    reachable = (
        reachable_rooms(graph, entrance)
        if entrance is not None
        else ()
    )

    total_rooms = len(graph.nodes)

    bottlenecks = sorted(
        (
            {
                "source": edge.source,
                "destination": edge.destination,
                "width_slack": edge.clearance["width_slack"],
                "height_slack": edge.clearance["height_slack"],
            }
            for edge in graph.edges
        ),
        key=lambda item: (
            min(
                item["width_slack"],
                item["height_slack"],
            ),
            item["source"],
            item["destination"],
        ),
    )

    return {
        "agent": graph.agent.name,
        "entrance": entrance,
        "total_rooms": total_rooms,
        "admissible_rooms": vertices,
        "admissible_connections": edges,
        "rejected_connections": len(graph.rejected),
        "components": component_count,
        "component_members": components,
        "cycle_rank": edges - vertices + component_count,
        "reachable_rooms": reachable,
        "reachable_count": len(reachable),
        "accessibility_ratio": (
            len(reachable) / total_rooms
            if total_rooms else 0.0
        ),
        "inaccessible_rooms": sorted(
            set(graph.nodes) - set(reachable)
        ),
        "articulation_points": articulation_points,
        "bridges": bridges,
        "degrees": degrees,
        "dead_ends": [
            name for name in admissible
            if degrees[name] == 1
        ],
        "isolated_rooms": [
            name for name in admissible
            if degrees[name] == 0
        ],
        "bottlenecks": bottlenecks,
    }

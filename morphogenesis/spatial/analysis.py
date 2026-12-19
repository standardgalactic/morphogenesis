from collections import deque


def connected_components(graph):
    remaining = set(graph.nodes)
    components = []

    while remaining:
        root = min(remaining)
        remaining.remove(root)

        queue = deque([root])
        component = []

        while queue:
            current = queue.popleft()
            component.append(current)

            for neighbor in graph.neighbors(current):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    queue.append(neighbor)

        components.append(
            tuple(sorted(component))
        )

    return components


def analyze_graph(graph):
    nodes = graph.nodes

    vertex_count = len(nodes)
    edge_count = len(graph.edges)

    components = connected_components(graph)

    component_count = len(components)

    degrees = {
        name: graph.degree(name)
        for name in sorted(nodes)
    }

    cycle_rank = (
        edge_count
        - vertex_count
        + component_count
    )

    connected = (
        vertex_count > 0
        and component_count == 1
    )

    return {
        "vertices": vertex_count,
        "edges": edge_count,
        "components": component_count,
        "component_members": components,
        "connected": connected,
        "cycle_rank": cycle_rank,
        "acyclic": cycle_rank == 0,
        "tree": connected and cycle_rank == 0,
        "degrees": degrees,
        "maximum_degree": max(
            degrees.values(),
            default=0,
        ),
        "leaves": [
            name
            for name,degree in degrees.items()
            if degree == 1
        ],
        "junctions": [
            name
            for name,degree in degrees.items()
            if degree >= 3
        ],
        "isolated": [
            name
            for name,degree in degrees.items()
            if degree == 0
        ],
    }


def breadth_first_tree(graph,root):
    if root not in graph.nodes:
        raise ValueError("Unknown root node")

    parents = {root: None}
    depths = {root: 0}

    queue = deque([root])
    order = []

    while queue:
        current = queue.popleft()
        order.append(current)

        for neighbor in graph.neighbors(current):
            if neighbor in parents:
                continue

            parents[neighbor] = current
            depths[neighbor] = depths[current]+1

            queue.append(neighbor)

    return {
        "root": root,
        "order": order,
        "parents": parents,
        "depths": depths,
        "unreachable": sorted(
            set(graph.nodes)-set(parents)
        ),
    }


def shortest_path(graph,source,destination):
    if destination not in graph.nodes:
        raise ValueError("Unknown destination node")

    tree = breadth_first_tree(graph,source)
    parents = tree["parents"]

    if destination not in parents:
        return None

    path = []
    current = destination

    while current is not None:
        path.append(current)
        current = parents[current]

    return list(reversed(path))

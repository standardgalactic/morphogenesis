from collections import defaultdict, deque


def components(graph):
    remaining = set(graph)
    result = []

    while remaining:
        root = remaining.pop()
        group = {root}
        queue = deque([root])

        while queue:
            current = queue.popleft()

            for neighbor in graph[current]:
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    group.add(neighbor)
                    queue.append(neighbor)

        result.append(group)

    return result


def analyze_topology(vertices, faces):
    V = len(vertices)
    F = len(faces)

    if not V or not F:
        raise ValueError("Mesh must contain vertices and faces")

    incidence = defaultdict(list)
    vertex_graph = {i: set() for i in range(V)}
    vertex_links = [defaultdict(list) for _ in range(V)]

    for fi, face in enumerate(faces):
        n = len(face)

        if n < 3 or len(set(face)) != n:
            raise ValueError(f"Invalid face {fi}")

        if any(v < 0 or v >= V for v in face):
            raise ValueError(f"Invalid vertex index in face {fi}")

        for i, a in enumerate(face):
            b = face[(i + 1) % n]
            p = face[(i - 1) % n]

            edge = tuple(sorted((a, b)))
            direction = 1 if a < b else -1

            incidence[edge].append((fi, direction))

            vertex_graph[a].add(b)
            vertex_graph[b].add(a)

            vertex_links[a][p].append(b)
            vertex_links[a][b].append(p)

    E = len(incidence)
    chi = V - E + F

    boundary_edges = [
        edge for edge, uses in incidence.items()
        if len(uses) == 1
    ]

    nonmanifold_edges = [
        edge for edge, uses in incidence.items()
        if len(uses) > 2
    ]

    boundary_graph = defaultdict(set)

    for a, b in boundary_edges:
        boundary_graph[a].add(b)
        boundary_graph[b].add(a)

    boundary_groups = components(boundary_graph)

    boundary_valid = all(
        len(neighbors) == 2
        for neighbors in boundary_graph.values()
    )

    nonmanifold_vertices = []

    for vertex, link in enumerate(vertex_links):
        if not link:
            nonmanifold_vertices.append(vertex)
            continue

        degrees = [len(neighbors) for neighbors in link.values()]
        connected = len(components(link)) == 1

        cycle = all(d == 2 for d in degrees)

        path = (
            degrees.count(1) == 2
            and all(d in (1, 2) for d in degrees)
        )

        if not connected or not (cycle or path):
            nonmanifold_vertices.append(vertex)

    manifold = (
        not nonmanifold_edges
        and not nonmanifold_vertices
        and boundary_valid
    )

    face_graph = {i: [] for i in range(F)}

    for uses in incidence.values():
        if len(uses) == 2:
            (a, da), (b, db) = uses

            relation = -da * db

            face_graph[a].append((b, relation))
            face_graph[b].append((a, relation))

    orientation = {}
    consistent = True

    for root in range(F):
        if root in orientation:
            continue

        orientation[root] = 1
        queue = deque([root])

        while queue:
            current = queue.popleft()

            for neighbor, relation in face_graph[current]:
                required = orientation[current] * relation

                if neighbor in orientation:
                    if orientation[neighbor] != required:
                        consistent = False
                else:
                    orientation[neighbor] = required
                    queue.append(neighbor)

    orientable = consistent if manifold else None
    connected_count = len(components(vertex_graph))

    b = len(boundary_groups) if boundary_valid else None

    genus = None
    crosscaps = None

    if manifold and connected_count == 1:
        if orientable:
            numerator = 2 - b - chi

            if numerator >= 0 and numerator % 2 == 0:
                genus = numerator // 2
        else:
            crosscaps = 2 - b - chi

    return {
        "vertices": V,
        "edges": E,
        "faces": F,
        "euler_characteristic": chi,
        "connected_components": connected_count,
        "boundary_edges": len(boundary_edges),
        "boundary_components": b,
        "nonmanifold_edges": len(nonmanifold_edges),
        "nonmanifold_vertices": len(nonmanifold_vertices),
        "manifold": manifold,
        "closed": manifold and not boundary_edges,
        "orientable": orientable,
        "genus": genus,
        "crosscaps": crosscaps,
    }

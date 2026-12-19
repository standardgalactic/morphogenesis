"""Bounded semantic cycle closure in an already realized corpus."""

from collections import deque
from copy import deepcopy
from dataclasses import replace
from itertools import product
from math import fsum, isfinite

from morphogenesis.architecture.connections import world_portal
from morphogenesis.architecture.consolidation import (
    room_volumes, corridor_volumes, consolidate_assembly,
)
from morphogenesis.architecture.entities import Portal, WALLS
from morphogenesis.architecture.furnished_room import FurnishedRoom
from morphogenesis.architecture.furnishing_clearance import rectangles_overlap
from morphogenesis.architecture.placement import Placement
from morphogenesis.architecture.routed_corridor import RoutedCorridor
from morphogenesis.spatial.graph import SpatialEdge
from morphogenesis.spatial.admissibility import evaluate_clearance
from morphogenesis.spatial.interior_space import analyze_interior_space
from morphogenesis.spatial.routing import Rectangle, simplify_path

from .records import CorpusError


def distances(adjacency, source):
    found = {source: 0}
    queue = deque([source])
    while queue:
        room = queue.popleft()
        for other in sorted(adjacency[room]):
            if other not in found:
                found[other] = found[room] + 1
                queue.append(other)
    return found


def affinity_cost(adjacency, relationships):
    paths = {room: distances(adjacency, room) for room in adjacency}
    return fsum(weight * paths[a][b] for a, b, weight in relationships)


def rectangle(box):
    return Rectangle(box.xmin, box.ymin, box.xmax, box.ymax)


def obstacles_for(assembly, endpoints):
    # Endpoint walls may touch the corridor only at its ends; all
    # unrelated geometry retains a small separation margin.
    return [
        rectangle(box) if name in endpoints else rectangle(box).expanded(0.05)
        for name, room in sorted(assembly.rooms.items())
        for box in room_volumes(room, assembly.placements[name])[0]
    ] + [
        rectangle(box).expanded(0.05)
        for name, corridor in sorted(assembly.corridors.items())
        for box in corridor_volumes(corridor, assembly.corridor_placements[name])[0]
    ]


def free_portals(assembly, furnished, name, other, agent):
    if not evaluate_clearance(agent, width=1.2, height=2.2, step=0)["admissible"]:
        return
    room = assembly.rooms[name]
    current = furnished[name]
    occupied = {p.wall for p in room.portals}

    for wall in WALLS:
        if wall in occupied:
            continue
        portal = Portal(other, wall, width=1.2, height=2.2)
        try:
            updated = replace(room, portals=(*room.portals, portal))
            candidate = FurnishedRoom(
                updated, portal_depth=current.portal_depth,
                portal_margin=current.portal_margin,
                max_furnishings=current.max_furnishings,
            )
            for item in current.furnishings:
                candidate.add(item)
            if analyze_interior_space(candidate, agent)["components"] != 1:
                continue
        except ValueError:
            continue

        frame = world_portal(updated, portal, assembly.placements[name])
        if abs(frame["position"][2]) > 1e-8:
            continue
        position = tuple(round(v, 8) for v in frame["position"][:2])
        normal = tuple(round(v) for v in frame["normal"][:2])
        if sum(abs(v) for v in normal) != 1:
            continue

        yield candidate, portal, position, normal


def direction(a, b):
    return tuple(0 if x == y else (1 if y > x else -1) for x, y in zip(a,b))


def feasible_routes(assembly, furnished, a, b, agent, name):
    """Enumerate centered, unused-wall endpoints and at most one bend."""
    obstacles = obstacles_for(assembly, (a, b))
    first = tuple(free_portals(assembly, furnished, a, b, agent))
    second = tuple(free_portals(assembly, furnished, b, a, agent))
    options = []

    for left, right in product(first, second):
        room_a, pa, start, na = left
        room_b, pb, finish, nb = right

        for bend in ((start[0], finish[1]), (finish[0], start[1])):
            points = simplify_path((start, bend, finish))
            if len(points) < 2:
                continue
            if direction(points[0], points[1]) != na:
                continue
            if direction(points[-2], points[-1]) != tuple(-v for v in nb):
                continue
            try:
                corridor = RoutedCorridor(name, points, width=pa.width,
                                          height=pa.height, thickness=0.2)
            except ValueError:
                continue

            if any(rectangles_overlap(part, obstacle)
                   for part in corridor.footprint() for obstacle in obstacles):
                continue

            options.append((corridor, room_a, room_b, pa, pb))

    # Deterministic selection: shortest route, then fewest bends, then walls.
    return sorted(options, key=lambda x: (x[0].length, x[0].bends,
                                           x[3].wall, x[4].wall))


def add_semantic_connections(realization, furnished, cartography, agent,
                             max_shortcuts=2, max_attempts=8):
    """Greedily add physically admissible cycles with positive hop benefit."""
    if (type(max_shortcuts) is not int or not 0 <= max_shortcuts <= 3
        or type(max_attempts) is not int or not 1 <= max_attempts <= 12):
        raise CorpusError("Invalid semantic connection budget")
    if cartography is None:
        raise CorpusError("Semantic connections require cartography")
    if agent is None:
        raise CorpusError("Semantic connections require an occupant profile")

    assembly = realization.assembly
    if len(assembly.rooms) > 16:
        raise CorpusError("Semantic connection room budget exceeded")

    adjacency = {name: set() for name in assembly.rooms}
    for (a,_), (b,_) in assembly.connections:
        adjacency[a].add(b)
        adjacency[b].add(a)

    relationships = []
    for pair in cartography["relationships"]:
        a, b = pair["rooms"]
        weight = pair["affinity"]
        if (a in adjacency and b in adjacency and a != b
            and isfinite(weight) and weight > 0):
            relationships.append((a, b, weight))

    relationships.sort()
    total_weight = fsum(w for _,_,w in relationships)
    before = affinity_cost(adjacency, relationships)
    initial_edges = len(assembly.connections)
    attempted = set()
    accepted = []
    rejected = []

    # The compiled graph remains the original tree. The physical graph
    # records every additional edge and retains the original construction plan.
    graph = deepcopy(realization.graph)
    assignments = deepcopy(realization.portal_assignments)

    while len(accepted) < max_shortcuts and len(attempted) < max_attempts:
        baseline = affinity_cost(adjacency, relationships)
        candidates = []
        for a,b,weight in relationships:
            key = tuple(sorted((a,b)))
            if b in adjacency[a] or key in attempted:
                continue
            adjacency[a].add(b)
            adjacency[b].add(a)
            gain = baseline - affinity_cost(adjacency, relationships)
            adjacency[a].remove(b)
            adjacency[b].remove(a)
            if gain > 1e-10:
                candidates.append((-gain, -weight, a, b))
        if not candidates:
            break

        negative_gain, _, a, b = min(candidates)
        attempted.add(tuple(sorted((a,b))))
        name = f"semantic_{len(accepted)+1:04d}"
        options = feasible_routes(assembly, furnished, a, b, agent, name)
        if not options:
            rejected.append({"rooms":[a,b],"reason":"no_clear_centered_route"})
            continue

        corridor, room_a, room_b, pa, pb = options[0]

        # Transactional geometric verification. No opening is retained if
        # the consolidated architecture cannot be generated.
        trial = deepcopy(assembly)
        trial.rooms[a] = room_a.room
        trial.rooms[b] = room_b.room
        trial.corridors[name] = corridor
        trial.corridor_placements[name] = Placement()
        endpoints = ((a, b), (b, a))
        trial.connections.append(endpoints)
        trial.used_portals.update(endpoints)
        trial.corridor_connections.append({
            "corridor": name, "source": endpoints[0], "destination": endpoints[1]
        })

        try:
            consolidate_assembly(trial)
        except ValueError:
            rejected.append({"rooms":[a,b],"reason":"consolidation_rejected"})
            continue

        assembly = trial
        furnished[a], furnished[b] = room_a, room_b
        assignments[a][b] = pa.wall
        assignments[b][a] = pb.wall
        graph.add_edge(SpatialEdge(a,b,length=corridor.length,
                                    width=pa.width,height=pa.height,
                                    relationship="semantic_affinity"))
        adjacency[a].add(b)
        adjacency[b].add(a)
        accepted.append({
            "rooms":[a,b], "corridor":name, "length":corridor.length,
            "bends":corridor.bends, "points":corridor.points,
            "weighted_hop_reduction":-negative_gain,
        })

    realization.assembly = assembly
    realization.graph = graph
    realization.portal_assignments = assignments

    after = affinity_cost(adjacency, relationships)
    return {
        "metric":"weighted_room_hops",
        "considered_relationships":len(relationships),
        "attempted_pairs":len(attempted),
        "initial_corridors":initial_edges,
        "final_corridors":len(assembly.connections),
        "cycles_added":len(accepted),
        "before_mean_hops":before/total_weight if total_weight else None,
        "after_mean_hops":after/total_weight if total_weight else None,
        "accepted":accepted,
        "rejected":rejected,
    }

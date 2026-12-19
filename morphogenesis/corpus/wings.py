"""Hierarchical collection wings along a collision-resistant gallery spine."""

from collections import defaultdict
from itertools import combinations
from math import fsum

from morphogenesis.spatial.graph import SpatialGraph, SpatialNode, SpatialEdge

from .allocation import AllocationPolicy, ceiling_division
from .cartography import analyze_cartography
from .records import CorpusError


MAX_WING_ROOMS = 32


def wing_policy(room_capacity=12, shelf_capacity=6):
    if (type(room_capacity) is not int or not 1 <= room_capacity <= 60
        or type(shelf_capacity) is not int or not 1 <= shelf_capacity <= 20
        or ceiling_division(room_capacity, shelf_capacity) > 16):
        raise CorpusError("Invalid wing book or shelf capacity")
    return AllocationPolicy(room_capacity, shelf_capacity, MAX_WING_ROOMS, 128)


def organize_wings(index, allocations, semantic_order=False, lexical_order=False):
    """Plan a bounded gallery spine with a dedicated linear wing per collection."""
    groups = defaultdict(list)
    for room in allocations:
        groups[room.collection].append(room.name)

    names = sorted(groups)
    if 1 + len(allocations) + ceiling_division(len(names), 2) > MAX_WING_ROOMS:
        raise CorpusError("Wing room budget exceeded")

    locations = {
        room: (collection, depth)
        for collection, rooms in groups.items()
        for depth, room in enumerate(rooms, 1)
    }
    evidence = None
    pairs = []

    if semantic_order or lexical_order:
        # Extract the room affinity evidence, not the binary tree placement.
        evidence = analyze_cartography(index, allocations, max_swaps=0,
                                       lexical_order=lexical_order)
        pairs = evidence["relationships"]

    def measures(order):
        slots = {collection:i//2 for i,collection in enumerate(order)}
        values = []
        adjacent = []

        for pair in pairs:
            a,b = pair["rooms"]
            ca,da = locations[a]
            cb,db = locations[b]
            hops = abs(da-db) if ca == cb else da+db+abs(slots[ca]-slots[cb])
            weight = pair["affinity"]
            values.append(hops*weight)
            if hops == 1:
                adjacent.append(weight)
        return fsum(values), fsum(adjacent)

    order = names[:]
    before, before_adjacency = measures(order)
    cost = before
    evaluations = 0
    accepted = 0

    # Swap whole collection wings, not books or individual reading rooms.
    for _ in range(8 if pairs else 0):
        best = None
        best_cost = cost - 1e-10
        for i,j in combinations(range(len(order)),2):
            if evaluations >= 512:
                break
            evaluations += 1
            order[i],order[j] = order[j],order[i]
            value,_ = measures(order)
            order[i],order[j] = order[j],order[i]
            if value < best_cost:
                best_cost,best = value,(i,j)
        if best is None:
            break
        i,j = best
        order[i],order[j] = order[j],order[i]
        cost = best_cost
        accepted += 1

    after, after_adjacency = measures(order)
    total_weight = fsum(p["affinity"] for p in pairs)

    if evidence is not None:
        evidence.update({
            "layout":"wings",
            "objective_relationships":len(pairs),
            "baseline_order":[r for name in names for r in groups[name]],
            "room_order":[r for name in order for r in groups[name]],
            "before_mean_hops":before/total_weight if total_weight else None,
            "after_mean_hops":after/total_weight if total_weight else None,
            "before_adjacency":before_adjacency,
            "after_adjacency":after_adjacency,
            "swap_evaluations":evaluations,
            "accepted_swaps":accepted,
        })

    graph = SpatialGraph()
    assignments = {}
    galleries = []

    def add(name, category, title):
        graph.add_node(SpatialNode(name, width=8.0, depth=8.0, height=3.0,
                                   category=category, content=title))
        assignments[name] = {}

    def connect(a,b,wall,relationship):
        graph.add_edge(SpatialEdge(a,b,length=4.0,relationship=relationship))
        assignments[a][b] = wall
        assignments[b][a] = "south"

    add("entrance","index","Corpus directory")
    previous = "entrance"

    for start in range(0,len(order),2):
        number = start//2+1
        gallery = f"gallery_{number:04d}"
        add(gallery,"gallery",f"Gallery {number:02d}")
        connect(previous,gallery,"north","gallery_access")
        previous = gallery
        wings = []

        for collection,wall in zip(order[start:start+2],("west","east")):
            parent = gallery
            for room in groups[collection]:
                add(room,collection,collection)
                connect(parent,room,wall if parent == gallery else "north",
                        "collection_access")
                parent = room
            wings.append({"collection":collection,"rooms":groups[collection],"side":wall})

        galleries.append({"name":gallery,"wings":wings})

    return graph, {
        "layout":"wings",
        "galleries":galleries,
        "collection_order":order,
        "portal_assignments":assignments,
    }, evidence

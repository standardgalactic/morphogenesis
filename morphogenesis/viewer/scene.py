"""Serialize realized architectural environments for interactive exploration."""

from math import atan2
from morphogenesis.architecture.consolidation import (
    consolidate_assembly,
    room_volumes,
    corridor_volumes,
    transformed_box,
)
from morphogenesis.spatial.admissibility import AGENT_PROFILES
from morphogenesis.spatial.navigability import build_navigation_graph


EPS = 1e-8


def rectangle(box):
    return [
        round(box.xmin, 8),
        round(box.ymin, 8),
        round(box.xmax, 8),
        round(box.ymax, 8),
    ]


def mesh_record(vertices, faces, kind, name):
    triangles = []

    for face in faces:
        if len(face) != 4:
            raise ValueError("Expected orthogonal quadrilateral")

        a, b, c, d = face

        triangles.extend([
            [a, b, c],
            [a, c, d],
        ])

    return {
        "name": name,
        "kind": kind,
        "vertices": vertices,
        "triangles": triangles,
    }


def build_scene(realized, max_triangles=100000):
    assembly = realized.realization.assembly
    compiled = realized.compiled

    agent = AGENT_PROFILES["pedestrian"]

    architecture = consolidate_assembly(assembly)

    meshes = [
        mesh_record(
            *architecture.mesh(),
            "architecture",
            "enclosure",
        )
    ]

    rooms = []
    corridors = []
    furnishings = []
    walkable = []
    obstacles = []

    def register_passages(boxes):
        for box in boxes:
            if (
                box.zmin <= EPS
                and box.zmax >= agent.required_height - EPS
            ):
                walkable.append(rectangle(box))

    for name, room in sorted(assembly.rooms.items()):
        placement = assembly.placements[name]
        center = placement.point((0, 0, 0))

        if abs(center[2]) > EPS:
            raise ValueError("Viewer requires a common floor elevation")

        _, interior = room_volumes(room, placement)

        register_passages(interior)

        node = compiled.graph.nodes[name]

        rooms.append({
            "name": name,
            "title": node.content or name,
            "center": center,
            "bounds": rectangle(interior[0]),
        })

    for name, corridor in sorted(assembly.corridors.items()):
        placement = assembly.corridor_placements[name]

        if abs(placement.point((0, 0, 0))[2]) > EPS:
            raise ValueError("Viewer requires level corridors")

        _, interior = corridor_volumes(corridor, placement)

        register_passages(interior)

        corridors.append({
            "name": name,
            "bounds": rectangle(interior[0]),
        })

    for name, room in sorted(realized.furnished_rooms.items()):
        placement = assembly.placements[name]

        for item in room.furnishings:
            box = item.bounds

            world = transformed_box(
                (
                    box.xmin, box.ymin, box.zmin,
                    box.xmax, box.ymax, box.zmax,
                ),
                placement,
            )

            bounds = rectangle(world)

            if world.zmin < agent.required_height and world.zmax > 0:
                obstacles.append(bounds)

            vertices, faces = item.mesh()

            vertices = [
                placement.point(vertex)
                for vertex in vertices
            ]

            meshes.append(
                mesh_record(
                    vertices,
                    faces,
                    "furnishing",
                    f"{name}/{item.name}",
                )
            )

            furnishings.append({
                "room": name,
                "name": item.name,
                "kind": item.kind,
                "bounds": bounds,
            })

    documents = []

    for binding in compiled.semantics.bindings.bindings:
        if binding.role != "document":
            continue

        entity = compiled.semantics.registry.get(binding.entity)

        documents.append({
            **entity.manifest(),
            "room": binding.room,
            "furnishing": binding.furnishing,
        })

    documents.sort(key=lambda d: (d["title"], d["identifier"]))

    navigation = build_navigation_graph(assembly, agent)

    spawn = navigation.nodes["entrance"]["position"]

    neighbors = navigation.neighbors("entrance")

    yaw = 0.0

    if neighbors:
        target = navigation.nodes[neighbors[0][0]]["position"]
        yaw = atan2(target[0] - spawn[0], target[1] - spawn[1])

    triangle_count = sum(len(m["triangles"]) for m in meshes)

    if triangle_count > max_triangles:
        raise ValueError("Viewer triangle budget exceeded")

    return {
        "schema_version": 1,
        "meshes": meshes,
        "rooms": rooms,
        "corridors": corridors,
        "furnishings": furnishings,
        "documents": documents,
        "navigation": navigation.manifest(),
        "semantic_fingerprint": compiled.semantics.manifest()["fingerprint"],
        "collision": {
            "radius": agent.required_width / 2,
            "height": agent.required_height,
            "walkable": walkable,
            "obstacles": obstacles,
        },
        "spawn": {
            "position": spawn,
            "yaw": yaw,
            "eye_height": 1.65,
        },
        "statistics": {
            "rooms": len(rooms),
            "corridors": len(corridors),
            "furnishings": len(furnishings),
            "documents": len(documents),
            "triangles": triangle_count,
        },
    }

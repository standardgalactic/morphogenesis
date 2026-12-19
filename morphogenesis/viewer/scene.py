"""Serialize realized architectural environments for interactive exploration."""

from math import atan2
from morphogenesis.architecture.consolidation import (
    consolidate_assembly,
    room_volumes,
    corridor_volumes,
    transformed_box,
)
from morphogenesis.architecture.bookshelves import articulate_bookshelf
from morphogenesis.spatial.admissibility import AGENT_PROFILES
from morphogenesis.spatial.navigability import build_navigation_graph


from .wayfinding import build_wayfinding, room_titles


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


def build_scene(realized, max_triangles=100000, detailed=True, discovery=None):
    assembly = realized.realization.assembly
    compiled = realized.compiled
    titles = room_titles(realized)

    agent = AGENT_PROFILES["pedestrian"]

    architecture = consolidate_assembly(assembly)

    meshes = [
        mesh_record(
            *architecture.mesh(),
            "architecture",
            "enclosure",
        )
    ]

    triangle_count = sum(len(m["triangles"]) for m in meshes)

    def append_mesh(mesh):
        nonlocal triangle_count
        triangle_count += len(mesh["triangles"])

        if triangle_count > max_triangles:
            raise ValueError("Viewer triangle budget exceeded")

        meshes.append(mesh)

    if triangle_count > max_triangles:
        raise ValueError("Viewer triangle budget exceeded")

    shelf_documents = {}

    for binding in compiled.semantics.bindings.bindings:
        if binding.role == "document":
            key = (binding.room, binding.furnishing)
            shelf_documents.setdefault(key, []).append(binding.entity)

    books = []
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

        rooms.append({
            "name": name,
            "title": titles[name],
            "center": center,
            "bounds": rectangle(interior[0]),
        })

    for name, corridor in sorted(assembly.corridors.items()):
        placement = assembly.corridor_placements[name]

        if abs(placement.point((0, 0, 0))[2]) > EPS:
            raise ValueError("Viewer requires level corridors")

        _, interior = corridor_volumes(corridor, placement)

        register_passages(interior)

        corridor_record = {
            "name": name,
            "bounds": rectangle(interior[0]),
        }
        if hasattr(corridor, "points"):
            corridor_record["parts"] = [rectangle(box) for box in interior]
            corridor_record["path"] = corridor.points
        corridors.append(corridor_record)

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

            if detailed and item.kind == "bookshelf":
                shelf = articulate_bookshelf(
                    item, shelf_documents.get((name, item.name), ())
                )

                for part in shelf.parts:
                    record = mesh_record(
                        [placement.point(v) for v in part.vertices],
                        part.faces,
                        part.kind,
                        f"{name}/{item.name}/{part.name}",
                    )

                    record["color"] = part.color
                    record["entity"] = part.entity
                    append_mesh(record)

                for book in shelf.books:
                    local = book.bounds

                    bounds3d = transformed_box(
                        (local.xmin, local.ymin, local.zmin,
                         local.xmax, local.ymax, local.zmax),
                        placement,
                    )

                    books.append({
                        "identifier": book.entity,
                        "room": name,
                        "furnishing": item.name,
                        "tier": book.tier + 1,
                        "bounds": [
                            bounds3d.xmin, bounds3d.ymin, bounds3d.zmin,
                            bounds3d.xmax, bounds3d.ymax, bounds3d.zmax,
                        ],
                    })
            else:
                vertices, faces = item.mesh()

                append_mesh(mesh_record(
                    [placement.point(v) for v in vertices],
                    faces, "furnishing", f"{name}/{item.name}",
                ))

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

    wayfinding = build_wayfinding(realized)

    return {
        "schema_version": 1,
        **({"wing_plan": compiled.wing_plan} if getattr(compiled, "wing_plan", None) is not None else {}),
        **({"semantic_connectivity": realized.connectivity}
           if getattr(realized, "connectivity", None) is not None else {}),
        **({"discovery": discovery} if discovery is not None else {}),
        **({"cartography": compiled.cartography}
           if compiled.cartography is not None else {}),
        "meshes": meshes,
        "rooms": rooms,
        "corridors": corridors,
        "furnishings": furnishings,
        "documents": documents,
        "books": books,
        "wayfinding": wayfinding,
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
            **({"galleries": compiled.prediction["galleries"],
                "reading_rooms": compiled.prediction["collection_rooms"]}
               if getattr(compiled, "wing_plan", None) is not None else {}),
            "rooms": len(rooms),
            "corridors": len(corridors),
            "furnishings": len(furnishings),
            "documents": len(documents),
            "books": len(books),
            "signs": len(wayfinding["signs"]),
            "triangles": triangle_count,
        },
    }

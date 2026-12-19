"""Physical realization of bounded corpus environments."""

from dataclasses import dataclass

from morphogenesis.spatial.realization import (
    realize_tree,
)

from morphogenesis.architecture.furnishings import (
    make_furnishing,
)

from morphogenesis.architecture.furnished_room import (
    FurnishedRoom,
)

from morphogenesis.architecture.furnishing_placement import (
    place_furnishing,
)

from morphogenesis.spatial.interior_space import (
    analyze_interior_space,
)

from .records import CorpusError
from .wings import MAX_WING_ROOMS
from .connectivity import add_semantic_connections


@dataclass
class RealizedCorpus:
    compiled: object
    realization: object
    furnished_rooms: dict
    connectivity: dict | None = None

    def mesh(self):
        vertices, faces = self.realization.mesh()

        vertices = list(vertices)
        faces = list(faces)

        assembly = self.realization.assembly

        for name, room in sorted(
            self.furnished_rooms.items()
        ):
            local_vertices, local_faces = room.mesh()

            placement = assembly.placements[name]

            world_vertices = [
                placement.point(vertex)
                for vertex in local_vertices
            ]

            offset = len(vertices)

            vertices.extend(world_vertices)

            faces.extend(
                tuple(index + offset for index in face)
                for face in local_faces
            )

        return vertices, faces

    def manifest(self):
        return {
            **({"semantic_connectivity": self.connectivity} if self.connectivity is not None else {}),
            "compiled": self.compiled.manifest(),
            "architecture": self.realization.manifest(),
            "furnished_rooms": {
                name: room.manifest()
                for name, room in sorted(
                    self.furnished_rooms.items()
                )
            },
        }


def realize_corpus(
    compiled,
    agent=None,
    max_rooms=None,
    max_shelves_per_room=16,
    semantic_connections=False,
    max_shortcuts=2,
):
    wing_plan = getattr(compiled, "wing_plan", None)
    if max_rooms is None:
        max_rooms = MAX_WING_ROOMS if wing_plan is not None else 16

    if semantic_connections and len(compiled.graph.nodes) > 16:
        raise CorpusError("Semantic connections currently support at most 16 total rooms")

    if len(compiled.graph.nodes) > max_rooms:
        raise CorpusError(
            "Physical realization room budget exceeded"
        )

    for allocation in compiled.allocations:
        if len(allocation.shelves) > max_shelves_per_room:
            raise CorpusError(
                "Physical shelf budget exceeded"
            )

    realization = realize_tree(
        compiled.graph,
        "entrance",
        max_nodes=max_rooms,
        portal_assignments=wing_plan["portal_assignments"] if wing_plan is not None else None,
    )

    furnished_rooms = {}

    for allocation in compiled.allocations:
        room = FurnishedRoom(
            realization.assembly.rooms[allocation.name],
            max_furnishings=max_shelves_per_room,
        )

        for shelf_name, keys in allocation.shelves:
            furnishing = make_furnishing(
                "bookshelf",
                shelf_name,
                content=f"{len(keys)} corpus records",
            )

            place_furnishing(
                room,
                furnishing,
            )

        if agent is not None:
            analysis = analyze_interior_space(
                room,
                agent,
            )

            if analysis["components"] != 1:
                raise CorpusError(
                    "Disconnected furnished interior: "
                    f"{allocation.name}"
                )

        furnished_rooms[allocation.name] = room

    connectivity = None
    if semantic_connections:
        connectivity = add_semantic_connections(
            realization, furnished_rooms, compiled.cartography, agent,
            max_shortcuts=max_shortcuts,
        )

    return RealizedCorpus(compiled, realization, furnished_rooms, connectivity)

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


@dataclass
class RealizedCorpus:
    compiled: object
    realization: object
    furnished_rooms: dict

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
    max_rooms=16,
    max_shelves_per_room=16,
):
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

    return RealizedCorpus(
        compiled,
        realization,
        furnished_rooms,
    )

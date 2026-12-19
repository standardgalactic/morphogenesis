from morphogenesis.architecture.placement import Placement

from morphogenesis.architecture.connections import (
    align_portals,
)

from morphogenesis.architecture.collision import (
    rooms_overlap,
)

from morphogenesis.architecture.rooms import (
    realize_room,
)

from morphogenesis.operators.composition import (
    concatenate,
)


class Assembly:

    def __init__(self):
        self.rooms = {}
        self.placements = {}
        self.connections = []
        self.used_portals = set()

    def add(self, room, placement=None):
        if placement is None:
            placement = Placement()

        if room.name in self.rooms:
            raise ValueError("Duplicate room name")

        for name, existing in self.rooms.items():
            if rooms_overlap(
                room,
                placement,
                existing,
                self.placements[name],
            ):
                raise ValueError(
                    f"Room collision: "
                    f"{room.name} and {name}"
                )

        self.rooms[room.name] = room
        self.placements[room.name] = placement

        return placement

    def connect(
        self,
        fixed_name,
        fixed_portal_name,
        moving_room,
        moving_portal_name,
    ):
        fixed_room = self.rooms[fixed_name]

        a = (
            fixed_name,
            fixed_portal_name,
        )

        b = (
            moving_room.name,
            moving_portal_name,
        )

        if (
            a in self.used_portals
            or b in self.used_portals
        ):
            raise ValueError(
                "Portal already connected"
            )

        fixed_portal = fixed_room.get_portal(
            fixed_portal_name
        )

        moving_portal = moving_room.get_portal(
            moving_portal_name
        )

        placement = align_portals(
            fixed_room,
            fixed_portal,
            self.placements[fixed_name],
            moving_room,
            moving_portal,
        )

        self.add(moving_room,placement)

        self.connections.append((a,b))
        self.used_portals.update((a,b))

        return placement

    def mesh(self):
        meshes = []

        for name,room in self.rooms.items():
            vertices,faces = realize_room(room)

            meshes.append(
                self.placements[name].mesh(
                    vertices,faces
                )
            )

        return concatenate(meshes)

    def manifest(self):
        return {
            "rooms": [
                {
                    "name": name,
                    "width": room.width,
                    "depth": room.depth,
                    "height": room.height,
                    "thickness": room.thickness,
                    "translation": (
                        self.placements[name]
                        .translation
                    ),
                    "yaw": (
                        self.placements[name].yaw
                    ),
                }
                for name,room in self.rooms.items()
            ],
            "connections": self.connections,
        }

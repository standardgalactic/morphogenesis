from dataclasses import asdict

from .routed_corridor import RoutedCorridor

from morphogenesis.architecture.assembly import (
    Assembly,
)

from morphogenesis.architecture.placement import (
    Placement,
)

from morphogenesis.architecture.connections import (
    align_portals,
)

from morphogenesis.architecture.corridors import (
    Corridor,
)

from morphogenesis.architecture.corridor_placement import (
    place_corridor,
)

from morphogenesis.architecture.corridor_collision import (
    corridor_room_overlap,
    corridors_overlap,
)

from morphogenesis.operators.composition import (
    concatenate,
)


class ConnectedAssembly(Assembly):

    def __init__(self):
        super().__init__()

        self.corridors = {}
        self.corridor_placements = {}
        self.corridor_connections = []

    def add(self,room,placement=None):
        if any(isinstance(c, RoutedCorridor) for c in self.corridors.values()):
            raise ValueError("Add rooms before terminal routed connections")
        if placement is None:
            placement = Placement()

        for name,corridor in self.corridors.items():
            if corridor_room_overlap(
                corridor,
                self.corridor_placements[name],
                room,
                placement,
            ):
                raise ValueError(
                    f"Room intersects corridor: {name}"
                )

        return super().add(room,placement)

    def connect_corridor(
        self,
        fixed_name,
        fixed_portal_name,
        moving_room,
        moving_portal_name,
        length=4.0,
        thickness=0.2,
        name=None,
    ):
        if any(isinstance(c, RoutedCorridor) for c in self.corridors.values()):
            raise ValueError("Add straight corridors before terminal routed connections")

        fixed_room = self.rooms[fixed_name]

        fixed_portal = fixed_room.get_portal(
            fixed_portal_name
        )

        moving_portal = moving_room.get_portal(
            moving_portal_name
        )

        a = (fixed_name,fixed_portal_name)
        b = (moving_room.name,moving_portal_name)

        if a in self.used_portals:
            raise ValueError("Portal already connected")

        if b in self.used_portals:
            raise ValueError("Portal already connected")

        if name is None:
            name = (
                f"{fixed_name}__"
                f"{moving_room.name}"
            )

        if name in self.corridors:
            raise ValueError("Duplicate corridor name")

        corridor = Corridor(
            name=name,
            length=length,
            width=fixed_portal.width,
            height=fixed_portal.height,
            thickness=thickness,
        )

        placement = place_corridor(
            fixed_room,
            fixed_portal,
            self.placements[fixed_name],
            corridor,
        )

        moving_placement = align_portals(
            fixed_room,
            fixed_portal,
            self.placements[fixed_name],
            moving_room,
            moving_portal,
            gap=length,
        )

        for room_name,room in self.rooms.items():
            if corridor_room_overlap(
                corridor,
                placement,
                room,
                self.placements[room_name],
            ):
                raise ValueError(
                    f"Corridor intersects room: "
                    f"{room_name}"
                )

        for other_name,other in self.corridors.items():
            if corridors_overlap(
                corridor,
                placement,
                other,
                self.corridor_placements[other_name],
            ):
                raise ValueError(
                    f"Corridor intersection: "
                    f"{other_name}"
                )

        if corridor_room_overlap(
            corridor,
            placement,
            moving_room,
            moving_placement,
        ):
            raise ValueError(
                "Corridor intersects destination"
            )

        # All corridor constraints have been checked.
        # Room insertion performs its own validation.

        self.add(
            moving_room,
            moving_placement,
        )

        self.corridors[name] = corridor

        self.corridor_placements[name] = placement

        self.corridor_connections.append({
            "corridor": name,
            "source": a,
            "destination": b,
        })

        self.connections.append((a,b))
        self.used_portals.update((a,b))

        return moving_placement

    def mesh(self):
        meshes = [super().mesh()]

        for name,corridor in self.corridors.items():
            vertices,faces = corridor.mesh()

            meshes.append(
                self.corridor_placements[name].mesh(
                    vertices,faces
                )
            )

        return concatenate(meshes)

    def manifest(self):
        result = super().manifest()

        result["corridors"] = [
            {
                **asdict(corridor),
                "length": corridor.length,
                "translation": (
                    self.corridor_placements[name]
                    .translation
                ),
                "yaw": (
                    self.corridor_placements[name].yaw
                ),
            }
            for name,corridor in self.corridors.items()
        ]

        result["corridor_connections"] = [
            dict(connection)
            for connection in self.corridor_connections
        ]

        return result

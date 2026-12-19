"""Architectural assemblies supporting geometric cycle closure."""

from copy import deepcopy
from math import isclose, isfinite

from .connected_assembly import ConnectedAssembly
from .corridors import Corridor
from .corridor_placement import place_corridor
from .corridor_collision import (
    corridor_room_overlap,
    corridors_overlap,
)
from .closure import ClosureError, analyze_closure


class CyclicAssembly(ConnectedAssembly):

    def __init__(self):
        super().__init__()
        self.closures = []

    def close_corridor(
        self,
        first_name,
        first_portal_name,
        second_name,
        second_portal_name,
        thickness=0.2,
        name=None,
        expected_length=None,
        tolerance=1e-8,
    ):
        """Join two existing rooms without moving either room."""

        if first_name == second_name:
            raise ClosureError(
                "Cannot close a corridor onto the same room"
            )

        if first_name not in self.rooms:
            raise ClosureError(
                f"Unknown room: {first_name}"
            )

        if second_name not in self.rooms:
            raise ClosureError(
                f"Unknown room: {second_name}"
            )

        first_key = (first_name, first_portal_name)
        second_key = (second_name, second_portal_name)

        if first_key in self.used_portals:
            raise ClosureError("Source portal already occupied")

        if second_key in self.used_portals:
            raise ClosureError("Destination portal already occupied")

        first_room = self.rooms[first_name]
        second_room = self.rooms[second_name]

        first_portal = first_room.get_portal(
            first_portal_name
        )

        second_portal = second_room.get_portal(
            second_portal_name
        )

        first_placement = self.placements[first_name]
        second_placement = self.placements[second_name]

        geometry = analyze_closure(
            first_room,
            first_portal,
            first_placement,
            second_room,
            second_portal,
            second_placement,
            tolerance=tolerance,
        )

        length = geometry["length"]

        if expected_length is not None:
            if (
                not isfinite(expected_length)
                or expected_length <= 0
            ):
                raise ClosureError(
                    "Expected length must be finite and positive"
                )

            if not isclose(
                length,
                expected_length,
                rel_tol=0.0,
                abs_tol=tolerance,
            ):
                raise ClosureError(
                    f"Closure length {length} differs from "
                    f"expected length {expected_length}"
                )

        name = name or (
            f"{first_name}__{second_name}__closure"
        )

        if name in self.corridors:
            raise ClosureError(
                f"Duplicate corridor: {name}"
            )

        corridor = Corridor(
            name=name,
            length=length,
            width=geometry["width"],
            height=geometry["height"],
            thickness=thickness,
        )

        placement = place_corridor(
            first_room,
            first_portal,
            first_placement,
            corridor,
        )

        for room_name, room in self.rooms.items():
            if corridor_room_overlap(
                corridor,
                placement,
                room,
                self.placements[room_name],
            ):
                raise ClosureError(
                    f"Closure intersects room {room_name}"
                )

        for corridor_name, existing in self.corridors.items():
            if corridors_overlap(
                corridor,
                placement,
                existing,
                self.corridor_placements[corridor_name],
            ):
                raise ClosureError(
                    f"Closure intersects corridor {corridor_name}"
                )

        # Mutate the assembly only after all checks succeed.

        self.corridors[name] = corridor
        self.corridor_placements[name] = placement

        self.connections.append(
            (first_key, second_key)
        )

        self.corridor_connections.append({
            "corridor": name,
            "source": first_key,
            "destination": second_key,
        })

        self.used_portals.update(
            (first_key, second_key)
        )

        self.closures.append({
            "corridor": name,
            "source": first_key,
            "destination": second_key,
            "geometry": geometry,
        })

        return placement

    def connectivity(self):
        """Calculate connectivity of the realized room network."""

        adjacency = {
            name: set()
            for name in self.rooms
        }

        for first, second in self.connections:
            a, b = first[0], second[0]
            adjacency[a].add(b)
            adjacency[b].add(a)

        remaining = set(adjacency)
        components = 0

        while remaining:
            components += 1
            stack = [min(remaining)]

            while stack:
                name = stack.pop()

                if name not in remaining:
                    continue

                remaining.remove(name)
                stack.extend(adjacency[name] & remaining)

        vertices = len(self.rooms)
        edges = len(self.connections)

        return {
            "vertices": vertices,
            "edges": edges,
            "components": components,
            "cycle_rank": edges - vertices + components,
            "closures": len(self.closures),
        }

    def manifest(self):
        manifest = super().manifest()

        manifest["closures"] = deepcopy(self.closures)
        manifest["connectivity"] = self.connectivity()

        return deepcopy(manifest)

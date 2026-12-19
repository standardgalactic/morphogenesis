"""Compile architectural assemblies into consolidated solid boundaries."""

from dataclasses import dataclass
from math import pi

from .routed_corridor import RoutedCorridor, footprint_rectangles

from morphogenesis.geometry.solid_boundary import (
    Box,
    extract_boundary,
)


def transformed_box(bounds, placement, tolerance=1e-8):
    """Transform an orthogonal local box into world coordinates."""

    quarter_turns = round(placement.yaw / (pi / 2))

    if abs(placement.yaw - quarter_turns * pi / 2) > tolerance:
        raise ValueError(
            "Consolidation requires orthogonal room orientations"
        )

    xmin, ymin, zmin, xmax, ymax, zmax = bounds

    points = [
        placement.point((x, y, z))
        for x in (xmin, xmax)
        for y in (ymin, ymax)
        for z in (zmin, zmax)
    ]

    return Box(
        min(p[0] for p in points),
        min(p[1] for p in points),
        min(p[2] for p in points),
        max(p[0] for p in points),
        max(p[1] for p in points),
        max(p[2] for p in points),
    )


def room_volumes(room, placement):
    """Return exterior and subtractive volumes for a room."""

    w = room.width / 2
    d = room.depth / 2
    h = room.height
    t = room.thickness

    positive = [
        transformed_box(
            (-w - t, -d - t, -t,
             w + t, d + t, h + t),
            placement,
        )
    ]

    negative = [
        transformed_box(
            (-w, -d, 0.0, w, d, h),
            placement,
        )
    ]

    for portal in room.portals:
        lower = portal.offset - portal.width / 2
        upper = portal.offset + portal.width / 2

        z0 = portal.sill
        z1 = portal.sill + portal.height

        if portal.wall == "north":
            bounds = (
                lower, d, z0,
                upper, d + t, z1,
            )

        elif portal.wall == "south":
            bounds = (
                lower, -d - t, z0,
                upper, -d, z1,
            )

        elif portal.wall == "east":
            bounds = (
                w, lower, z0,
                w + t, upper, z1,
            )

        elif portal.wall == "west":
            bounds = (
                -w - t, lower, z0,
                -w, upper, z1,
            )

        else:
            raise ValueError(
                f"Unknown portal wall: {portal.wall}"
            )

        negative.append(
            transformed_box(bounds, placement)
        )

    return positive, negative


def corridor_volumes(corridor, placement):
    """Return exterior and passage volumes for a corridor."""
    if isinstance(corridor, RoutedCorridor):
        # Routed coordinates are already in world space.
        if any(abs(v) > 1e-8 for v in placement.translation) or abs(placement.yaw) > 1e-8:
            raise ValueError("Routed corridors require identity placement")

        z = corridor.elevation
        def volumes(rectangles, low, high):
            return [Box(r.xmin, r.ymin, low, r.xmax, r.ymax, high)
                    for r in rectangles]

        return (
            volumes(corridor.footprint(), z-corridor.thickness,
                    z+corridor.height+corridor.thickness),
            volumes(footprint_rectangles(corridor.points, corridor.width/2),
                    z, z+corridor.height),
        )

    w = corridor.width / 2
    l = corridor.length / 2
    h = corridor.height
    t = corridor.thickness

    positive = [
        transformed_box(
            (-w - t, -l, -t,
             w + t, l, h + t),
            placement,
        )
    ]

    negative = [
        transformed_box(
            (-w, -l, 0.0,
             w, l, h),
            placement,
        )
    ]

    return positive, negative


@dataclass
class ConsolidatedArchitecture:
    vertices: list
    faces: list
    statistics: dict

    def mesh(self):
        return self.vertices, self.faces

    def manifest(self):
        return dict(self.statistics)


def consolidate_assembly(
    assembly,
    tolerance=1e-8,
    max_cells=100000,
    max_boxes=1024,
):
    """Compile a room-and-corridor assembly into a unified boundary."""

    positive = []
    negative = []

    for name, room in sorted(assembly.rooms.items()):
        outer, inner = room_volumes(
            room,
            assembly.placements[name],
        )

        positive.extend(outer)
        negative.extend(inner)

    for name, corridor in sorted(
        getattr(assembly, "corridors", {}).items()
    ):
        outer, inner = corridor_volumes(
            corridor,
            assembly.corridor_placements[name],
        )

        positive.extend(outer)
        negative.extend(inner)

    result = extract_boundary(
        positive,
        negative,
        tolerance=tolerance,
        max_cells=max_cells,
        max_boxes=max_boxes,
    )

    vertices = result.pop("vertices")
    faces = result.pop("faces")

    statistics = {
        "rooms": len(assembly.rooms),
        "corridors": len(getattr(assembly, "corridors", {})),
        "positive_boxes": len(positive),
        "negative_boxes": len(negative),
        "vertices": len(vertices),
        "faces": len(faces),
        **result,
    }

    return ConsolidatedArchitecture(
        vertices=vertices,
        faces=faces,
        statistics=statistics,
    )

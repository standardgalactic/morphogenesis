"""Spatial admissibility constraints for furnishings."""

from math import isfinite

from morphogenesis.spatial.routing import Rectangle


def rectangles_overlap(a, b, tolerance=1e-8):
    return (
        min(a.xmax, b.xmax)
        - max(a.xmin, b.xmin) > tolerance
        and
        min(a.ymax, b.ymax)
        - max(a.ymin, b.ymin) > tolerance
    )


def furnishings_overlap(a, b, tolerance=1e-8):
    vertical_overlap = (
        min(a.z + a.height, b.z + b.height)
        - max(a.z, b.z)
    )

    return (
        vertical_overlap > tolerance
        and rectangles_overlap(
            a.footprint,
            b.footprint,
            tolerance,
        )
    )


def portal_clearance(
    room,
    portal,
    depth=1.2,
    margin=0.15,
):
    """Protected floor region extending inward from a portal."""

    if not isfinite(depth) or depth <= 0:
        raise ValueError("Invalid clearance depth")

    if not isfinite(margin) or margin < 0:
        raise ValueError("Invalid clearance margin")

    w = room.width / 2
    d = room.depth / 2

    lower = portal.offset - portal.width / 2 - margin
    upper = portal.offset + portal.width / 2 + margin

    if portal.wall == "north":
        return Rectangle(
            lower, max(-d, d - depth),
            upper, d,
        )

    if portal.wall == "south":
        return Rectangle(
            lower, -d,
            upper, min(d, -d + depth),
        )

    if portal.wall == "east":
        return Rectangle(
            max(-w, w - depth), lower,
            w, upper,
        )

    if portal.wall == "west":
        return Rectangle(
            -w, lower,
            min(w, -w + depth), upper,
        )

    raise ValueError(
        f"Unknown portal wall: {portal.wall}"
    )


def evaluate_furnishing(
    room,
    furnishing,
    existing=(),
    portal_depth=1.2,
    portal_margin=0.15,
    tolerance=1e-8,
):
    """Evaluate containment, collisions and portal protection."""

    rect = furnishing.footprint

    w = room.width / 2
    d = room.depth / 2

    reasons = []

    if (
        rect.xmin < -w - tolerance
        or rect.xmax > w + tolerance
        or rect.ymin < -d - tolerance
        or rect.ymax > d + tolerance
        or furnishing.z < -tolerance
        or furnishing.z + furnishing.height
        > room.height + tolerance
    ):
        reasons.append("outside_room")

    for other in existing:
        if furnishing.name == other.name:
            reasons.append(
                f"duplicate_name:{other.name}"
            )

        if furnishings_overlap(
            furnishing, other, tolerance
        ):
            reasons.append(
                f"furnishing_collision:{other.name}"
            )

    for portal in room.portals:
        protected = portal_clearance(
            room,
            portal,
            depth=portal_depth,
            margin=portal_margin,
        )

        if rectangles_overlap(
            rect, protected, tolerance
        ):
            reasons.append(
                f"portal_obstruction:{portal.name}"
            )

    return {
        "admissible": not reasons,
        "furnishing": furnishing.name,
        "reasons": reasons,
    }

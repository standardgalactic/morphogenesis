"""World-space signage derived from architectural and semantic bindings."""

from collections import Counter

from morphogenesis.architecture.connections import world_portal
from morphogenesis.architecture.bookshelves import bookshelf_facing


MAX_SIGNS = 256


def sign_quad(center, normal, width, height):
    """Counterclockwise corners as seen from the sign's readable side."""
    nx, ny, _ = normal
    right = (-ny, nx, 0)

    return [
        (
            center[0] + right[0] * h * width / 2,
            center[1] + right[1] * h * width / 2,
            center[2] + v * height / 2,
        )
        for h, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def room_titles(realized):
    nodes = realized.compiled.graph.nodes

    names = {
        name: node.content or name
        for name, node in sorted(nodes.items())
    }

    totals = Counter(names.values())
    seen = Counter()

    for name, title in names.items():
        seen[title] += 1

        if totals[title] > 1:
            names[name] = f"{title} / Room {seen[title]}"

    return names


def build_wayfinding(realized):
    assembly = realized.realization.assembly
    titles = room_titles(realized)

    signs = []
    portals = []
    shelf_counts = {}
    semantic_pairs = {
        frozenset(link["rooms"])
        for link in (getattr(realized, "connectivity", None) or {}).get("accepted", ())
    }

    for binding in realized.compiled.semantics.bindings.bindings:
        if binding.role == "document":
            key = (binding.room, binding.furnishing)
            shelf_counts[key] = shelf_counts.get(key, 0) + 1

    def add_sign(
        kind, room, label, center, normal,
        width, height, **extra
    ):
        if len(signs) >= MAX_SIGNS:
            raise ValueError("Wayfinding signage budget exceeded")

        identifier = f"sign_{len(signs):04d}"

        signs.append({
            "id": identifier,
            "kind": kind,
            "room": room,
            "label": label,
            "position": center,
            "normal": normal,
            "quad": sign_quad(center, normal, width, height),
            **extra,
        })

        return identifier

    connections = sorted(
        tuple(sorted((tuple(a), tuple(b))))
        for a, b in assembly.connections
    )

    for a, b in connections:
        for (name, portal_name), (destination, _) in ((a, b), (b, a)):
            room = assembly.rooms[name]
            portal = room.get_portal(portal_name)
            placement = assembly.placements[name]

            frame = world_portal(room, portal, placement)

            x, y, z = frame["position"]
            nx, ny, _ = frame["normal"]

            # Convert the exterior portal frame to the interior wall.
            x -= nx * (room.thickness + 0.008)
            y -= ny * (room.thickness + 0.008)

            title = titles[destination]
            semantic = {"semantic": True} if frozenset((name, destination)) in semantic_pairs else {}
            free = room.height - (portal.sill + portal.height)
            height = min(0.26, free * 0.65)
            identifier = None

            if height >= 0.08:
                identifier = add_sign(
                    "portal", name, title,
                    (x, y, z + portal.height + free / 2),
                    (-nx, -ny, 0),
                    min(1.8, portal.width), height,
                    destination=destination,
                    **semantic,
                )

            portals.append({
                "room": name,
                "destination": destination,
                "portal": portal_name,
                "position": (x, y, z + portal.height / 2),
                "sign": identifier,
                **semantic,
            })

    for name, room in sorted(realized.furnished_rooms.items()):
        placement = assembly.placements[name]

        for item in room.furnishings:
            if item.kind != "bookshelf":
                continue

            facing = bookshelf_facing(item)
            front = item.y + facing * (item.depth / 2 + 0.008)

            center = placement.point((
                item.x, front, item.z + item.height * 0.96,
            ))

            normal = placement.direction((0, facing, 0))

            add_sign(
                "shelf", name, item.name.replace("_", " ").title(),
                center, normal,
                min(0.8, item.width * 0.8),
                min(0.12, item.height * 0.07),
                furnishing=item.name,
                context=titles[name],
                count=shelf_counts.get((name, item.name), 0),
            )

    return {
        "signs": signs,
        "portals": portals,
    }

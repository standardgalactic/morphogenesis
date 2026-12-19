"""Bounded procedural camera and luminaire placement."""

from math import ceil, hypot


def camera_clear(room, obstacles, position, margin=0.30):
    x, y, _ = position
    a, b, c, d = room["bounds"]

    return (
        a + margin <= x <= c - margin
        and b + margin <= y <= d - margin
        and not any(
            box[0]-margin <= x <= box[2]+margin
            and box[1]-margin <= y <= box[3]+margin
            for box in obstacles
        )
    )


def plan_camera(room, height, scene):
    name = room["name"]
    obstacles = scene["collision"]["obstacles"]
    eye = min(1.65, height * 0.65)

    shelves = [
        s for s in scene["wayfinding"]["signs"]
        if s["kind"] == "shelf" and s["room"] == name
    ]

    shelves.sort(key=lambda s: (-s["count"], s["id"]))

    for shelf in shelves:
        x, y, _ = shelf["position"]
        nx, ny, _ = shelf["normal"]
        target = (x, y, min(1.1, height * 0.5))

        for distance in (3.0, 2.3, 1.6):
            for side in (1.0, -1.0, 0.0):
                position = (
                    x + nx*distance - ny*side,
                    y + ny*distance + nx*side,
                    eye,
                )

                if camera_clear(room, obstacles, position):
                    return {
                        "room": name,
                        "title": room["title"],
                        "position": position,
                        "target": target,
                        "lens_mm": 30,
                        "subject": shelf["furnishing"],
                    }

    x, y, _ = room["center"]

    portals = [
        p for p in scene["wayfinding"]["portals"]
        if p["room"] == name
    ]

    target = (
        portals[0]["position"] if portals
        else (x, y+1, eye)
    )

    for dx, dy in ((0,0), (1,0), (-1,0), (0,1), (0,-1)):
        position = (x+dx, y+dy, eye)

        if (
            camera_clear(room, obstacles, position)
            and hypot(
                position[0]-target[0],
                position[1]-target[1]
            ) > 0.1
        ):
            return {
                "room": name,
                "title": room["title"],
                "position": position,
                "target": target,
                "lens_mm": 28,
                "subject": "room",
            }

    raise ValueError(f"No admissible camera position: {name}")


def build_photometric_plan(realized, scene, max_lights=128):
    if type(max_lights) is not int or max_lights < 1:
        raise ValueError("Invalid light budget")

    assembly = realized.realization.assembly

    lights = []
    cameras = []

    def light_grid(name, kind, width, length, height, placement):
        nx = max(1, ceil(width / 4))
        ny = max(1, ceil(length / 4))

        count = nx * ny

        if len(lights) + count > max_lights:
            raise ValueError("Luminaire budget exceeded")

        power = 18 * (width * length) / count
        size = min(1.0, width * 0.28, length * 0.28)
        drop = min(0.12, height * 0.08)

        for i in range(nx):
            for j in range(ny):
                x = width * ((i + 0.5) / nx - 0.5)
                y = length * ((j + 0.5) / ny - 0.5)

                lights.append({
                    "name": f"{name}/light_{i}_{j}",
                    "space": name,
                    "kind": kind,
                    "position": placement.point((x,y,height-drop)),
                    "power": power,
                    "size": size,
                    "color": (1.0, 0.88, 0.73),
                })

    for room in scene["rooms"]:
        name = room["name"]
        entity = assembly.rooms[name]

        light_grid(
            name, "room", entity.width, entity.depth,
            entity.height, assembly.placements[name],
        )

        cameras.append(plan_camera(room, entity.height, scene))

    for name, corridor in sorted(assembly.corridors.items()):
        light_grid(
            name, "corridor", corridor.width, corridor.length,
            corridor.height, assembly.corridor_placements[name],
        )

    return {
        "schema_version": 1,
        "semantic_fingerprint": scene["semantic_fingerprint"],
        "lights": lights,
        "cameras": cameras,
        "statistics": {
            "lights": len(lights),
            "cameras": len(cameras),
            "triangles": scene["statistics"]["triangles"],
        },
    }

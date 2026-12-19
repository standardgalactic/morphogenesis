def portal_frame(room, portal):
    x = room.width/2
    y = room.depth/2
    t = room.thickness

    z = portal.sill

    if portal.wall == "north":
        position = (
            portal.offset,
            y+t,
            z,
        )
        normal = (0,1,0)
        horizontal = (1,0,0)

    elif portal.wall == "south":
        position = (
            portal.offset,
            -y-t,
            z,
        )
        normal = (0,-1,0)
        horizontal = (-1,0,0)

    elif portal.wall == "east":
        position = (
            x+t,
            portal.offset,
            z,
        )
        normal = (1,0,0)
        horizontal = (0,-1,0)

    elif portal.wall == "west":
        position = (
            -x-t,
            portal.offset,
            z,
        )
        normal = (-1,0,0)
        horizontal = (0,1,0)

    else:
        raise ValueError("Invalid portal wall")

    return {
        "position": position,
        "normal": normal,
        "horizontal": horizontal,
        "vertical": (0,0,1),
        "width": portal.width,
        "height": portal.height,
    }


def compatible(a, b, tolerance=1e-9):
    return (
        abs(a.width-b.width) <= tolerance
        and abs(a.height-b.height) <= tolerance
    )

def footprint(room, placement):
    x = room.width/2 + room.thickness
    y = room.depth/2 + room.thickness

    return [
        placement.point((a,b,0))[:2]
        for a,b in (
            (-x,-y),
            (x,-y),
            (x,y),
            (-x,y),
        )
    ]


def vertical_interval(room, placement):
    z = placement.translation[2]

    return (
        z-room.thickness,
        z+room.height+room.thickness,
    )


def axes(polygon):
    from math import hypot

    result = []

    for a,b in zip(
        polygon,
        polygon[1:]+polygon[:1],
    ):
        dx = b[0]-a[0]
        dy = b[1]-a[1]

        length = hypot(dx,dy)

        result.append((
            -dy/length,
            dx/length,
        ))

    return result


def project(polygon, axis):
    values = [
        x*axis[0]+y*axis[1]
        for x,y in polygon
    ]

    return min(values),max(values)


def interval_overlap(a,b,tolerance=1e-9):
    return (
        min(a[1],b[1])
        - max(a[0],b[0])
        > tolerance
    )


def rooms_overlap(
    room_a,
    placement_a,
    room_b,
    placement_b,
    tolerance=1e-9,
):
    if not interval_overlap(
        vertical_interval(
            room_a,placement_a
        ),
        vertical_interval(
            room_b,placement_b
        ),
        tolerance,
    ):
        return False

    a = footprint(room_a,placement_a)
    b = footprint(room_b,placement_b)

    for axis in axes(a)+axes(b):
        if not interval_overlap(
            project(a,axis),
            project(b,axis),
            tolerance,
        ):
            return False

    return True

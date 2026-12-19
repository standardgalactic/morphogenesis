from morphogenesis.architecture.collision import (
    axes,
    project,
    interval_overlap,
    footprint,
    vertical_interval,
)


def corridor_footprint(corridor,placement):
    x = corridor.width/2+corridor.thickness
    y = corridor.length/2

    return [
        placement.point((a,b,0))[:2]
        for a,b in (
            (-x,-y),
            (x,-y),
            (x,y),
            (-x,y),
        )
    ]


def corridor_vertical_interval(
    corridor,
    placement,
):
    z = placement.translation[2]

    return (
        z-corridor.thickness,
        z+corridor.height+corridor.thickness,
    )


def polygons_overlap(a,b,tolerance=1e-9):
    for axis in axes(a)+axes(b):
        if not interval_overlap(
            project(a,axis),
            project(b,axis),
            tolerance,
        ):
            return False

    return True


def corridor_room_overlap(
    corridor,
    corridor_placement,
    room,
    room_placement,
):
    if not interval_overlap(
        corridor_vertical_interval(
            corridor,corridor_placement
        ),
        vertical_interval(
            room,room_placement
        ),
    ):
        return False

    return polygons_overlap(
        corridor_footprint(
            corridor,corridor_placement
        ),
        footprint(
            room,room_placement
        ),
    )


def corridors_overlap(
    a,placement_a,
    b,placement_b,
):
    if not interval_overlap(
        corridor_vertical_interval(
            a,placement_a
        ),
        corridor_vertical_interval(
            b,placement_b
        ),
    ):
        return False

    return polygons_overlap(
        corridor_footprint(a,placement_a),
        corridor_footprint(b,placement_b),
    )

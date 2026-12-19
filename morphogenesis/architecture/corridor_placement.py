from math import atan2, pi

from morphogenesis.architecture.placement import (
    Placement,
)

from morphogenesis.architecture.connections import (
    world_portal,
)


def place_corridor(
    room,
    portal,
    room_placement,
    corridor,
):
    if abs(portal.width-corridor.width) > 1e-9:
        raise ValueError("Corridor width mismatch")

    if abs(portal.height-corridor.height) > 1e-9:
        raise ValueError("Corridor height mismatch")

    frame = world_portal(
        room,
        portal,
        room_placement,
    )

    nx,ny,nz = frame["normal"]

    yaw = atan2(ny,nx)-pi/2

    center = tuple(
        p+n*corridor.length/2
        for p,n in zip(
            frame["position"],
            frame["normal"],
        )
    )

    return Placement(
        translation=center,
        yaw=yaw,
    )

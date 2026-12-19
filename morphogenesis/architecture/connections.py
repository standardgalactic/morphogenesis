from math import atan2, isfinite

from morphogenesis.architecture.placement import Placement

from morphogenesis.architecture.portals import (
    portal_frame,
    compatible,
)


def world_portal(room, portal, placement):
    local = portal_frame(room, portal)

    normal = placement.direction(
        local["normal"]
    )

    nx, ny, nz = normal

    return {
        "position": placement.point(
            local["position"]
        ),
        "normal": normal,
        "horizontal": (-ny,nx,0),
        "vertical": (0,0,1),
        "width": portal.width,
        "height": portal.height,
    }


def align_portals(
    fixed_room,
    fixed_portal,
    fixed_placement,
    moving_room,
    moving_portal,
    gap=0.0,
):
    if not isfinite(gap) or gap < 0:
        raise ValueError("Invalid portal gap")

    if not compatible(
        fixed_portal,
        moving_portal,
    ):
        raise ValueError(
            "Incompatible portal dimensions"
        )

    target = world_portal(
        fixed_room,
        fixed_portal,
        fixed_placement,
    )

    source = portal_frame(
        moving_room,
        moving_portal,
    )

    nx,ny,nz = target["normal"]
    sx,sy,sz = source["normal"]

    yaw = (
        atan2(-ny,-nx)
        - atan2(sy,sx)
    )

    rotation = Placement(yaw=yaw)

    rotated = rotation.point(
        source["position"]
    )

    destination = tuple(
        p+gap*n
        for p,n in zip(
            target["position"],
            target["normal"],
        )
    )

    translation = tuple(
        a-b
        for a,b in zip(
            destination,
            rotated,
        )
    )

    return Placement(
        translation=translation,
        yaw=yaw,
    )

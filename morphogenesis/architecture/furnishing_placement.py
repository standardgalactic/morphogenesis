"""Bounded deterministic furnishing placement."""

from dataclasses import replace
from math import floor, isfinite

from .furnished_room import FurnishingError


def candidate_positions(
    room,
    furnishing,
    spacing=0.5,
    wall_margin=0.1,
    max_candidates=4096,
):
    if not isfinite(spacing) or spacing <= 0:
        raise FurnishingError("Invalid candidate spacing")

    if not isfinite(wall_margin) or wall_margin < 0:
        raise FurnishingError("Invalid wall margin")

    if type(max_candidates) is not int or max_candidates < 1:
        raise FurnishingError("Invalid candidate budget")

    xmin = (
        -room.width / 2
        + furnishing.width / 2
        + wall_margin
    )

    xmax = (
        room.width / 2
        - furnishing.width / 2
        - wall_margin
    )

    ymin = (
        -room.depth / 2
        + furnishing.depth / 2
        + wall_margin
    )

    ymax = (
        room.depth / 2
        - furnishing.depth / 2
        - wall_margin
    )

    if xmin > xmax or ymin > ymax:
        return ()

    nx = floor((xmax - xmin) / spacing) + 1
    ny = floor((ymax - ymin) / spacing) + 1

    if (nx + 1) * (ny + 1) > max_candidates:
        raise FurnishingError(
            "Placement candidate budget exceeded"
        )

    xs = sorted(set(
        [xmin + i * spacing for i in range(nx)]
        + [xmax]
    ))

    ys = sorted(set(
        [ymin + i * spacing for i in range(ny)]
        + [ymax]
    ))

    candidates = [
        (x, y)
        for x in xs
        for y in ys
    ]

    candidates.sort(
        key=lambda point: (
            min(
                point[0] - xmin,
                xmax - point[0],
                point[1] - ymin,
                ymax - point[1],
            ),
            point[1],
            point[0],
        )
    )

    return tuple(candidates)


def place_furnishing(
    furnished_room,
    furnishing,
    spacing=0.5,
    wall_margin=0.1,
    max_candidates=4096,
):
    """Place a furnishing at the first admissible candidate."""

    candidates = candidate_positions(
        furnished_room.room,
        furnishing,
        spacing=spacing,
        wall_margin=wall_margin,
        max_candidates=max_candidates,
    )

    for index, (x, y) in enumerate(candidates, 1):
        candidate = replace(
            furnishing,
            x=x,
            y=y,
        )

        report = furnished_room.evaluate(candidate)

        if report["admissible"]:
            furnished_room.add(candidate)

            return {
                "furnishing": candidate.manifest(),
                "candidates_examined": index,
                "candidate_count": len(candidates),
            }

    raise FurnishingError(
        f"No admissible placement for {furnishing.name}"
    )

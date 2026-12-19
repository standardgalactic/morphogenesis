"""Obstacle-aware construction of rectilinear corridors."""

from math import isfinite

from morphogenesis.spatial.routing import (
    RoutingError,
    route_rectilinear,
)

from .routed_corridor import RoutedCorridor


def construct_routed_corridor(
    name,
    start,
    finish,
    obstacles=(),
    width=1.2,
    height=2.2,
    thickness=0.2,
    margin=0.1,
    elevation=0.0,
    bend_penalty=0.25,
    max_candidates=4096,
    max_expansions=20000,
):
    if not isfinite(margin) or margin < 0:
        raise ValueError("Margin must be finite and nonnegative")

    obstacles = tuple(obstacles)

    clearance = width / 2 + thickness + margin

    route = route_rectilinear(
        start,
        finish,
        obstacles=obstacles,
        clearance=clearance,
        bend_penalty=bend_penalty,
        max_candidates=max_candidates,
        max_expansions=max_expansions,
    )

    try:
        corridor = RoutedCorridor(
            name=name,
            points=route.points,
            width=width,
            height=height,
            thickness=thickness,
            elevation=elevation,
        )
    except ValueError as exc:
        raise RoutingError(
            f"Route cannot support corridor geometry: {exc}"
        ) from exc

    if corridor.collides(obstacles):
        raise RoutingError(
            "Constructed corridor intersects an obstacle"
        )

    return route, corridor

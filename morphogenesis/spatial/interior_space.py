"""Agent-relative free-space decomposition inside furnished rooms."""

from math import fsum

from .routing import Rectangle

from morphogenesis.geometry.solid_boundary import (
    merge_coordinates,
)


def analyze_interior_space(
    furnished_room,
    agent,
    max_cells=20000,
    tolerance=1e-8,
):
    """Analyze positive-area configuration-space components."""

    room = furnished_room.room
    rho = agent.radius + agent.margin

    xmin = -room.width / 2 + rho
    xmax = room.width / 2 - rho

    ymin = -room.depth / 2 + rho
    ymax = room.depth / 2 - rho

    if (
        xmin >= xmax
        or ymin >= ymax
        or room.height < agent.required_height
    ):
        return {
            "agent": agent.name,
            "configuration_area": 0.0,
            "free_area": 0.0,
            "free_ratio": 0.0,
            "components": 0,
            "component_areas": [],
            "largest_component_ratio": 0.0,
            "candidate_cells": 0,
            "free_cells": 0,
            "obstacles": 0,
        }

    obstacles = []

    for item in furnished_room.furnishings:
        if item.z >= agent.required_height:
            continue

        expanded = item.footprint.expanded(rho)

        x0 = max(xmin, expanded.xmin)
        x1 = min(xmax, expanded.xmax)

        y0 = max(ymin, expanded.ymin)
        y1 = min(ymax, expanded.ymax)

        if x1 > x0 and y1 > y0:
            obstacles.append(
                Rectangle(x0, y0, x1, y1)
            )

    xs = merge_coordinates(
        [xmin, xmax]
        + [
            value
            for rect in obstacles
            for value in (rect.xmin, rect.xmax)
        ],
        tolerance,
    )

    ys = merge_coordinates(
        [ymin, ymax]
        + [
            value
            for rect in obstacles
            for value in (rect.ymin, rect.ymax)
        ],
        tolerance,
    )

    nx = len(xs) - 1
    ny = len(ys) - 1

    candidate_cells = nx * ny

    if candidate_cells > max_cells:
        raise ValueError(
            "Interior cell budget exceeded"
        )

    free = set()

    for i in range(nx):
        x = (xs[i] + xs[i + 1]) / 2

        for j in range(ny):
            y = (ys[j] + ys[j + 1]) / 2

            if not any(
                rect.contains_interior((x, y))
                for rect in obstacles
            ):
                free.add((i, j))

    def area(cell):
        i, j = cell

        return (
            (xs[i + 1] - xs[i])
            * (ys[j + 1] - ys[j])
        )

    remaining = set(free)
    component_areas = []

    while remaining:
        stack = [min(remaining)]
        selected = []

        while stack:
            cell = stack.pop()

            if cell not in remaining:
                continue

            remaining.remove(cell)
            selected.append(cell)

            i, j = cell

            for neighbor in (
                (i - 1, j),
                (i + 1, j),
                (i, j - 1),
                (i, j + 1),
            ):
                if neighbor in remaining:
                    stack.append(neighbor)

        component_areas.append(
            fsum(area(cell) for cell in selected)
        )

    component_areas.sort(reverse=True)

    configuration_area = (
        (xmax - xmin) * (ymax - ymin)
    )

    free_area = fsum(component_areas)

    return {
        "agent": agent.name,
        "configuration_area": configuration_area,
        "free_area": free_area,
        "free_ratio": free_area / configuration_area,
        "components": len(component_areas),
        "component_areas": component_areas,
        "largest_component_ratio": (
            component_areas[0] / free_area
            if free_area > 0
            else 0.0
        ),
        "candidate_cells": candidate_cells,
        "free_cells": len(free),
        "obstacles": len(obstacles),
    }

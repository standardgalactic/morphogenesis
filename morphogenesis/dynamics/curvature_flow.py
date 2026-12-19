from math import isfinite

from morphogenesis.differential.vector import (
    add,
    sub,
    scale,
    dot,
    cross,
    norm,
)

from morphogenesis.differential.laplacian import (
    cotangent_laplacian,
)

from morphogenesis.differential.measurements import (
    surface_area,
    signed_volume,
    centroid,
)

from morphogenesis.operators.triangulation import triangulate
from morphogenesis.topology.analysis import analyze_topology


def triangle_normal(vertices, triangle):
    i, j, k = triangle

    return cross(
        sub(vertices[j], vertices[i]),
        sub(vertices[k], vertices[i]),
    )


def admissible_step(previous, candidate, triangles):
    for triangle in triangles:
        old_normal = triangle_normal(previous, triangle)
        new_normal = triangle_normal(candidate, triangle)

        old_area = norm(old_normal)
        new_area = norm(new_normal)

        if not isfinite(new_area):
            return False

        if new_area <= old_area * 1e-6:
            return False

        if dot(old_normal, new_normal) <= 0:
            return False

    return True


def curvature_flow(
    vertices,
    faces,
    duration,
    max_dt=0.001,
    safety=0.2,
    fixed_boundary=True,
    preserve_volume=False,
    max_steps=100000,
    callback=None,
):
    if duration < 0 or max_dt <= 0:
        raise ValueError("Invalid temporal parameters")

    if not 0 < safety <= 1:
        raise ValueError("Invalid safety factor")

    topology = analyze_topology(vertices, faces)

    if not topology["manifold"]:
        raise ValueError("Require manifold geometry")

    if preserve_volume and not (
        topology["closed"]
        and topology["orientable"]
        and topology["connected_components"] == 1
    ):
        raise ValueError(
            "Volume preservation requires a connected, "
            "closed, orientable surface"
        )

    current = [tuple(vertex) for vertex in vertices]

    # Freeze triangulation throughout the evolution.
    triangles = triangulate(current, faces)

    initial_volume = (
        signed_volume(current, triangles)
        if preserve_volume else None
    )

    if preserve_volume and abs(initial_volume) < 1e-15:
        raise ValueError("Invalid initial volume")

    time = 0.0
    step = 0

    history = [{
        "step": step,
        "time": time,
        "area": surface_area(current, triangles),
    }]

    if callback:
        callback(step, time, current, triangles)

    while time < duration and step < max_steps:
        operator = cotangent_laplacian(current, triangles)

        rate = operator["maximum_rate"]

        dt = min(
            max_dt,
            safety / rate if rate > 0 else max_dt,
            duration - time,
        )

        boundary = (
            operator["boundary"]
            if fixed_boundary else set()
        )

        accepted = False

        for _ in range(30):
            candidate = [
                vertex if i in boundary else
                add(vertex, scale(vector, dt))
                for i, (vertex, vector) in enumerate(
                    zip(current, operator["vectors"])
                )
            ]

            if preserve_volume:
                volume = signed_volume(candidate, triangles)

                if volume * initial_volume <= 0:
                    dt *= 0.5
                    continue

                factor = (initial_volume / volume)**(1/3)
                center = centroid(candidate)

                candidate = [
                    add(
                        center,
                        scale(sub(vertex, center), factor),
                    )
                    for vertex in candidate
                ]

            if admissible_step(current, candidate, triangles):
                accepted = True
                break

            dt *= 0.5

        if not accepted or time + dt == time:
            raise RuntimeError("Unable to find admissible step")

        current = candidate
        time += dt
        step += 1

        history.append({
            "step": step,
            "time": time,
            "dt": dt,
            "area": surface_area(current, triangles),
        })

        if callback:
            callback(step, time, current, triangles)

    return {
        "vertices": current,
        "faces": triangles,
        "time": time,
        "steps": step,
        "completed": time >= duration,
        "history": history,
    }

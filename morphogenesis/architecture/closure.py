"""Geometric admissibility of connections between existing rooms."""

from math import dist, fsum, isclose, isfinite

from .connections import world_portal


class ClosureError(ValueError):
    """Existing portals cannot be joined by a straight corridor."""


def dot(a, b):
    return fsum(x * y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def scale(vector, factor):
    return tuple(factor * x for x in vector)


def analyze_closure(
    first_room,
    first_portal,
    first_placement,
    second_room,
    second_portal,
    second_placement,
    tolerance=1e-8,
):
    """Determine the geometry of a straight portal connection."""

    if not isfinite(tolerance) or tolerance <= 0:
        raise ValueError("Tolerance must be finite and positive")

    a = world_portal(
        first_room,
        first_portal,
        first_placement,
    )

    b = world_portal(
        second_room,
        second_portal,
        second_placement,
    )

    for dimension in ("width", "height"):
        if not isclose(
            a[dimension],
            b[dimension],
            rel_tol=0.0,
            abs_tol=tolerance,
        ):
            raise ClosureError(
                f"Incompatible portal {dimension}"
            )

    opposition_error = dist(
        a["normal"],
        scale(b["normal"], -1.0),
    )

    if opposition_error > tolerance:
        raise ClosureError(
            "Portal normals are not opposing"
        )

    displacement = subtract(
        b["position"],
        a["position"],
    )

    length = dot(displacement, a["normal"])

    if length <= tolerance:
        raise ClosureError(
            "Portals do not face across a positive gap"
        )

    axial = scale(a["normal"], length)
    residual = subtract(displacement, axial)

    alignment_error = dist(
        residual,
        (0.0, 0.0, 0.0),
    )

    if alignment_error > tolerance:
        raise ClosureError(
            "Portal centers are not axially aligned"
        )

    return {
        "length": length,
        "width": a["width"],
        "height": a["height"],
        "source_position": a["position"],
        "destination_position": b["position"],
        "opposition_error": opposition_error,
        "alignment_error": alignment_error,
    }

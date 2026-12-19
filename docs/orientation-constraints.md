# Architectural Orientation Constraints

Author: Flyxion

Geometric validity does not necessarily imply
architectural validity.

An inverted vaulted passage can preserve its topology,
surface area and material volume while violating its
intended architectural orientation.

## Upright frames

The upright frame operator projects a specified up
direction onto the plane perpendicular to the local
trajectory tangent.

The resulting coordinate frame preserves vertical
orientation along horizontal trajectories.

Inclined trajectories use the projected up direction.

Trajectories parallel to the up direction are rejected
because the projection becomes degenerate.

## Operator selection

Sweep, hollow sweep, shell sweep and loft operators
accept a configurable frame generator.

Parallel transport remains the default.

Architectural forms requiring a distinguished upward
direction explicitly select upright frames.

## Validation

Regression tests verify frame orthogonality, horizontal
curvature, inclined trajectories, degeneracy rejection
and the orientation of generated vaulted structures.

## Limitations

Upright frames do not minimize rotational twist in
the general three-dimensional case.

Near-vertical trajectories may be numerically sensitive.

Orientation validation does not establish navigability,
structural integrity or global geometric embeddedness.

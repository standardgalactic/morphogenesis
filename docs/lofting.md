# Cross-sectional Lofting

Author: Flyxion

Lofting constructs spatial forms by interpolating
between planar cross-sectional keyframes transported
along a spatial trajectory.

## Construction

Profiles are normalized to counterclockwise winding,
resampled by perimeter length, and cyclically aligned.

Cross-sectional interpolation is parameterized by
cumulative path length.

Discrete parallel transport supplies the moving
coordinate frames.

## Validation

Analytical benchmarks include constant-profile prisms
and square frustums.

Topological validation distinguishes closed solid
lofts from open tubular surfaces.

## Limitations

Perimeter resampling does not necessarily preserve
original polygonal corners.

Cyclic correspondence minimizes geometric distance,
not semantic feature correspondence.

Interpolated profiles may become self-intersecting.

Global mesh intersections are not currently detected.

Hollow lofts and closed trajectories remain separate
construction problems.

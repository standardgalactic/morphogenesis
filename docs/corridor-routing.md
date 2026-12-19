# Corridor Routing

## Purpose

Corridor routing separates abstract spatial connectivity
from the geometric trajectory of a connection.

A connection may be realized by an orthogonal path that
avoids existing architectural obstacles.

## Configuration space

Rectangular obstacles are expanded by the sum of the
corridor half-width, wall thickness, and clearance margin.

The resulting configuration space permits centerline
routing while accounting for finite corridor dimensions.

## Rectilinear visibility graph

Candidate coordinates are derived from endpoint positions
and expanded obstacle boundaries.

Admissible intersections become graph vertices.

Consecutive visible vertices along horizontal and vertical
coordinate lines are connected by weighted edges.

This avoids dependence on a uniformly sampled spatial grid.

## Optimization

The route objective combines Manhattan path length with
a nonnegative bend penalty.

The search state includes the incoming direction.

A* search uses Manhattan distance as its heuristic.

Optimality applies to the constructed visibility graph,
not to unrestricted continuous architectural geometry.

## Geometric realization

The corridor footprint is the union of rectangular segment
envelopes and square corner regions.

Interior passage geometry is subtracted from the exterior
footprint between the floor and ceiling elevations.

A bounded occupancy decomposition identifies solid material.

Exposed faces are extracted with shared vertex indices,
eliminating internal faces between occupied cells.

For simple open-ended corridors, the material boundary
is expected to be a closed orientable genus-one surface.

## Validation

The constructed footprint is checked against the original
obstacle rectangles independently of centerline routing.

Topology analysis checks manifoldness, orientability,
closure, and genus.

## Computational bounds

Default limits:

- 64 obstacles.
- 4096 candidate coordinate intersections.
- 20000 expanded search states.
- 65 corridor waypoints.
- 50000 occupancy cells.

The experimental catalogue has a five-second execution limit.

## Limitations

Obstacles are axis-aligned rectangles in a horizontal plane.

The implementation does not yet enforce portal approach
directions or integrate routed corridors into room assemblies.

A minimum segment length is imposed conservatively.

Nonadjacent segment overlap is rejected.

A geometrically inadmissible shortest route is rejected
rather than automatically searching for alternative routes.

General polygonal obstacles, vertical routing, curved
corridors, and multilevel circulation remain future work.

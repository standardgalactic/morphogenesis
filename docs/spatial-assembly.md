# Architectural Assembly

Author: Flyxion

Architectural assembly constructs environments from
independently specified rooms and portal relationships.

## Placement

Rooms have rigid spatial placements consisting of
translation and rotation about the vertical axis.

## Connections

Compatible portals are aligned by matching threshold
positions and opposing outward normals.

The placement of a new room is derived from its
connection to an existing room.

## Collision constraints

The separating axis theorem detects overlapping
rectangular room footprints.

Vertical intervals distinguish spatially separated
floors.

Touching exterior envelopes are permitted.

## Transactional construction

A proposed connection is validated before the new
room and its relationship are recorded.

Rejected placements leave the assembly unchanged.

## Semantic organization

Sequential, radial and branching environments are
constructed using the same geometric operators.

The assembly manifest preserves room identities,
placements and portal connectivity.

## Limitations

Rooms are rectangular and remain upright.

Connections currently attach new rooms to an
existing assembly, producing tree structures.

Corridors, cyclic connections and general graph
embedding remain future extensions.

Adjacent architectural components are not welded.

Coincident surfaces may remain at room interfaces.

Collision detection uses exterior envelopes rather
than exact mesh intersection.

The system is intended for virtual environments.

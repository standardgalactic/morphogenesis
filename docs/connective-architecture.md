# Connective Architecture

Author: Flyxion

Corridors are independently specified architectural
entities mediating relationships between rooms.

## Geometry

A corridor consists of a rectangular material shell
surrounding an unobstructed longitudinal passage.

Interior dimensions and material thickness are
specified independently.

The boundary mesh contains sixteen vertices and
sixteen quadrilateral faces.

## Placement

Corridors extend along the outward normal of a
source portal.

Destination rooms are placed at the opposite end
through rigid portal alignment.

## Admissibility

Room-corridor and corridor-corridor intersections
are checked using rectangular exterior envelopes.

Rejected construction operations do not modify
the existing assembly under ordinary validation
failures.

## Semantic representation

Corridors possess identities, dimensions, placements,
and explicit source and destination relationships.

The environment manifest preserves this information
independently of the generated mesh.

## Limitations

Corridors are straight and rectangular.

Connections are not yet welded into unified meshes.

Portal alignment does not constitute a complete
navigability proof.

Elevated portals may require stairs or ramps.

Collision detection is conservative and operates
on exterior envelopes.

Cyclic graph embedding and automatic corridor
routing remain future developments.

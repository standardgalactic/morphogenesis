# Spatial Realization

## Purpose

Spatial realization translates declarative spatial graphs into
geometrically situated architectural environments.

The graph specifies organizational relationships independently
of their physical realization.

## Construction procedure

1. Validate graph connectivity and acyclicity.
2. Establish a rooted breadth-first construction order.
3. Assign incident edges to local room walls.
4. Construct rooms with compatible portal dimensions.
5. Place the root room.
6. Recursively attach rooms through corridors.
7. Validate geometric admissibility during construction.
8. Preserve the original graph and realized assembly in a manifest.

## Admissibility

The current implementation supports connected trees with at most
four incident edges per node.

Each wall supports one centered portal. Non-root rooms reserve
their southern wall for the parent connection.

Existing architectural collision checks are applied during
construction.

A topologically admissible graph is not necessarily geometrically
realizable under this placement strategy.

## Determinism

Neighbor ordering, breadth-first traversal, portal assignment,
and corridor naming are deterministic.

Identical input graphs and roots should produce identical
architectural manifests and mesh geometry.

## Computational bounds

Realization is limited to 128 nodes by default.

The algorithm performs no unrestricted search, optimization,
or backtracking.

The catalogue benchmark has a five-second execution limit.

## Limitations

The current implementation does not support cyclic connectivity,
multiple portals on a single wall, alternative placement search,
bent corridor routing, or consolidated architectural boundaries.

Collision rejection establishes failure of the selected placement
strategy, not impossibility of all geometric realizations.

## Future development

Subsequent stages will introduce cyclic connectivity, bounded
placement alternatives, corridor routing, navigability analysis,
recursive spatial grammars, and corpus-driven architecture.

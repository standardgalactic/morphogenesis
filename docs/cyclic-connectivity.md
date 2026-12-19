# Cyclic Connectivity

## Purpose

Cyclic connectivity extends architectural assemblies beyond
hierarchical trees by permitting connections between rooms
that have already been positioned.

## Geometric closure

A straight corridor between existing portals requires:

- Compatible portal dimensions.
- Opposing outward normals.
- Axially aligned portal centers.
- Positive separation.
- Collision-free corridor geometry.
- Unoccupied endpoint portals.

An optional expected length constrains the admissible separation.

Existing room placements remain unchanged during closure.

## Topological invariants

For a graph with V vertices, E edges, and C connected
components, the independent cycle rank is:

    beta_1 = E - V + C

The rectangular gallery has four rooms, four corridors,
and one independent cycle.

The double gallery has six rooms, seven corridors,
and two independent cycles.

These invariants describe the room connectivity graph,
not the topology of the consolidated architectural mesh.

## Transactional construction

All geometric and occupancy checks precede mutation
of the assembly.

A rejected closure must preserve the existing manifest,
room placements, corridor registry, and portal occupancy.

## Computational bounds

The closure algorithm performs direct geometric tests.

It introduces no iterative optimization or unbounded
placement search.

The experimental catalogue has a five-second execution limit.

## Limitations

The current implementation supports straight closure only.

It does not automatically realize arbitrary cyclic graphs,
route corridors around obstacles, or resolve inconsistent
geometric constraints through placement optimization.

Architectural boundaries remain composed of separate
mesh components.

## Subsequent development

Corridor routing will generalize closure to nonaligned
portals through bounded pathfinding and orthogonal
geometric construction.

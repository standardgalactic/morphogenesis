# Boundary Consolidation

## Purpose

Boundary consolidation transforms independently constructed
architectural components into unified material boundaries.

Coincident internal faces are removed through volumetric
occupancy rather than post hoc vertex welding.

## Solid representation

Architectural material is represented by the difference
between exterior volumes and interior passage volumes.

Rooms contribute exterior envelopes, interior cavities,
and portal apertures.

Corridors contribute exterior envelopes and passages.

## Coordinate decomposition

The decomposition uses actual box boundary coordinates
rather than a uniformly sampled voxel grid.

Numerically coincident coordinate planes are merged
within a configurable tolerance.

Occupied cells are identified by set union and difference.

Faces are emitted only at occupied-to-unoccupied interfaces.

## Topological correspondence

For an enclosed connected architectural environment
whose interior and exterior domains are regular
neighborhoods of its connectivity graph:

    g = E - V + 1

Both boundary components have genus g.

The complete material boundary has Euler characteristic:

    chi = 4 - 4g

These predictions are tested against tree-shaped
and cyclic architectural environments.

## Volume conservation

The signed volume of the consolidated surface is
compared with the sum of occupied cell volumes.

Exterior boundaries have positive orientation.
Interior cavity boundaries have negative orientation.

## Computational bounds

The default occupancy budget is 100000 cells.
The default box budget is 1024 volumes.

The experimental catalogue has a five-second
execution limit.

## Limitations

Consolidation currently supports orthogonal room
placements and straight corridor assemblies.

Unused portals remain open to the exterior.

The algorithm does not yet consolidate routed corridors
or arbitrary nonorthogonal architectural components.

Boundary extraction does not guarantee manifoldness
for arbitrary intersecting or touching solid inputs.

Topology validation is therefore required.

Coordinate decomposition may increase polygon counts.

Subsequent coplanar face merging can reduce
unnecessary surface subdivisions.

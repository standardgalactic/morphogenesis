# Portal-based Architecture

Author: Flyxion

Architectural entities are specified independently
of their geometric realization.

A room contains interior dimensions, wall thickness,
and explicitly named portals.

A portal specifies an opening, a wall assignment,
a horizontal displacement, dimensions, and elevation.

## Connection interfaces

Every portal has an exterior threshold position,
an outward normal, and local horizontal and vertical
coordinate directions.

These interfaces support subsequent spatial assembly
through geometric alignment.

## Realization

Walls are partitioned into rectangular cells.

Cells inside portal openings are omitted.

Floors, ceilings, and corner elements complete the
architectural envelope.

## Validation

Portal bounds and overlapping openings are checked.

Material volume is compared against an analytical
expression for rectangular architectural envelopes.

## Limitations

Adjacent wall cells are independent solids.

Coincident internal faces are not removed.

Portal compatibility currently checks dimensions only.

Global collision detection and navigability analysis
remain separate development stages.

The geometry is intended for virtual environments,
not certified structural construction.

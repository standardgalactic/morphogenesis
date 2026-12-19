# Architectural Articulation

Architectural articulation refines coarse spatial entities into
semantically differentiated geometric assemblies.

Bookshelves are represented by a consolidated wooden frame, individual
book jackets and separate page blocks.

Each book inherits the persistent semantic identifier of its
corresponding corpus document. Dimensions and colours are derived
deterministically from this identifier.

## Envelope preservation

Detailed geometry is constrained to the original furnishing envelope.

This preserves the collision representation, architectural clearance
constraints and room-level navigation graph under geometric refinement.

## Detail levels

The viewer supports both articulated and proxy representations:

    python3 -m morphogenesis.viewer examples/corpus/research.json

    python3 -m morphogenesis.viewer examples/corpus/research.json --proxy

## Computational limits

A bookshelf contains at most 64 individually represented books,
distributed across four compartments.

The scene retains its global triangle and serialization budgets.

## Asset generation

The architecture catalogue generates representative bookshelves
containing zero, one, twenty and sixty-four books.

The optional Blender backend exports a twenty-book example as
both a Blender project and a GLB asset.

## Limitations

Book dimensions and materials are procedural rather than measurements
of physical publications.

Individual bookshelf orientation uses the furnishing's position
relative to the room's local center.

The original conservative collision envelope is preserved even
where the articulated geometry contains empty compartments.

Book-level interaction and precise accessibility of each shelf
are subsequent developments.

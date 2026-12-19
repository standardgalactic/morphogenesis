# Spatial Wayfinding

Wayfinding establishes a correspondence between semantic destinations
and physically situated navigational indications.

Directional signage is derived from connected architectural portals.
Each sign inherits the destination's semantic title and is situated
above the opening on the interior wall surface.

Bookshelf plaques display furnishing identifiers and document counts.

## Rendering

All signs are represented by oriented quadrilaterals and collected
into a single texture atlas.

The browser renders signage using depth-tested WebGL geometry.
Signs are readable only from their designated facing direction.

## Destination refinement

A selected document determines a sequence of navigational targets:

    room -> portal -> corridor endpoint -> bookshelf -> book

The active sign and selected book are highlighted without changing
the architectural collision representation.

## Invariants

Wayfinding preserves architectural geometry, furnishing placement,
navigation connectivity and semantic identifiers.

The signage generator enforces a maximum of 256 signs.

The collision representation does not include the thin visual plaques.

## Limitations

Directional indications describe the bearing to the next target,
not a continuous obstacle-avoiding pedestrian trajectory.

The current implementation navigates the room graph and identifies
individual books. It does not yet calculate precise approaches
to bookshelves around intervening furniture.

Sign rendering is currently specific to the WebGL viewer.

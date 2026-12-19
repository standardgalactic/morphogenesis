# Semantic Inspection

Semantic inspection associates visible geometric objects with
persistent corpus entities through ray-triangle intersection.

The nearest intersected surface determines the object under
inspection. Intervening geometry occludes more distant objects.

Looking directly at a book displays its title. Pressing Enter
opens its semantic record, including the stored abstract,
collection, tags and source reference.

## Contextual identification

Bookshelf identifiers remain local to their containing rooms.
Displayed plaques include their containing collection.

Repeated collection room titles are differentiated by an ordinal.

## Computational limits

The inspection system builds bounding volumes for groups of
at most 32 triangles.

The normal interaction distance is 3.5 metres.

Continuous inspection queries are limited to 10 Hz.
An explicit inspection request evaluates a fresh ray.

## Semantic provenance

Document descriptions are obtained from supplied corpus abstracts.
Missing descriptions are explicitly identified rather than invented
by the interactive viewer.

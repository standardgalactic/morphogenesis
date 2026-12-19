# Corpus Integration

## Purpose

Morphogenesis compiles curated intellectual
organizations into semantic spatial environments.

Corpus integration does not recursively convert
arbitrary filesystem contents into architecture.

## Input formats

JSON record lists and tab-separated indexes
are supported.

Required fields:

    key
    title
    collection

Optional fields:

    kind
    source
    abstract
    categories
    tags
    references

TSV collection-valued fields use semicolon-separated
values.

## Identity and provenance

Document identities derive from persistent source
keys and a corpus namespace.

Titles, classifications, and architectural locations
may change without changing document identities.

Source paths and URLs are preserved as metadata.

Referenced documents are not downloaded.

## Collection aggregation

Documents are assigned to primary collections.

Collections are divided into rooms according to
a configurable representational capacity.

Documents within rooms are assigned to virtual
bookshelves.

Additional categories and references remain
semantic relationships.

## Predictive admissibility

Room and bookshelf populations are calculated
before allocation.

Default compilation limits:

- 16 MiB input file.
- 10000 input records.
- 40000 input references.
- 10000 compiled semantic entities.
- 50000 compiled semantic relations.
- 50000 compiled semantic bindings.
- 128 architectural rooms.
- 2048 virtual bookshelves.

Default allocation capacities:

- 200 documents per room.
- 20 documents per bookshelf.

## Spatial organization

Collection rooms form a deterministic binary tree.

The maximum organizational degree is three.

Organizational validity does not guarantee
collision-free architectural realization.

## Semantic compilation

Documents and collections become semantic entities.

Collection membership and explicit document
references become semantic relationships.

Collections are indexed at the entrance and
represented in their assigned rooms.

Documents are associated with virtual bookshelves.

## Physical realization

Physical realization is a separate operation.

Default physical limits:

- 16 architectural rooms.
- 16 bookshelves per room.

Declared bookshelves are instantiated as geometric
furnishings.

Placement respects room containment, furnishing
collisions, and protected portal regions.

Optional agent-relative analysis rejects
disconnected furnished interiors.

## Command-line usage

    python3 -m morphogenesis.corpus index.json

    python3 -m morphogenesis.corpus index.tsv --realize

## Limitations

Collection classification must be supplied.

Allocation uses deterministic key ordering.

Adding or removing documents can change shelf
and room assignments.

Spatial identities are not yet incrementally stable.

Bookshelf capacities are semantic rather than
physical measures of book storage.

Large organizational trees may fail geometric
realization because of room or corridor collisions.

Interior connectivity does not yet certify every
portal-to-furnishing route.

The combined architectural and furnishing mesh
is not a consolidated material boundary.

Input validation is intended for controlled
local corpus indexes.

## Subsequent development

Interactive realization will expose architectural
geometry, semantic bindings, document retrieval,
and navigational relationships through an
explorable interface.

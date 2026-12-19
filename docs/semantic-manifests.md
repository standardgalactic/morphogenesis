# Semantic Manifests

## Purpose

Semantic manifests associate intellectual objects
with their architectural representations.

Semantic identity is independent of geometric
position and architectural organization.

## Semantic entities

An entity records a persistent identifier, title,
kind, source, description, categories, and tags.

Identifiers may be derived from a persistent
source key using SHA-256.

Changing a title does not change an identifier
derived from an unchanged source key.

## Semantic relationships

Entities may participate in directed, typed
relationships.

The semantic graph is not restricted to trees.

## Spatial bindings

A binding associates a semantic entity with
a room or furnishing and a representational role.

Bindings form a many-to-many relation.

A document may appear in multiple locations
without being duplicated in the registry.

## Serialization

Semantic manifests use a versioned JSON schema.

Canonical serialization provides deterministic
content fingerprints.

Manifest reconstruction validates references,
schema version, and fingerprint consistency.

Fingerprints are not digital signatures.

## Semantic retrieval

Lexical retrieval searches titles and metadata.

Title matches receive greater weight than
metadata matches.

Results can be filtered by kind and category.

The implementation does not use embeddings
or probabilistic semantic similarity.

## Coverage

Semantic coverage measures the proportion of
registered entities represented spatially.

Spatial occupation measures the proportion
of rooms containing semantic representations.

Multiply located and unrepresented entities
are explicitly recorded.

## Semantic navigation

A semantic object may be associated with
several architectural locations.

Navigation selects the nearest accessible
representation using agent-relative pathfinding.

Navigation currently terminates at the room,
not at the individual furnishing.

## Computational bounds

Default limits:

- 10000 semantic entities.
- 50000 semantic relationships.
- 50000 spatial bindings.
- 128 candidate destination rooms per search.
- 4096 path expansions per destination.

The experimental catalogue has a five-second
execution limit.

## Limitations

Registry queries currently use linear scans.

Source keys must be managed externally.

Declared furnishing targets are not necessarily
instantiated physical furnishing objects.

Manifest validation is intended for controlled
local data, not hostile untrusted input.

Schema migration and incremental updates are
not yet implemented.

## Subsequent development

Corpus integration will derive semantic entities,
relationships, and spatial organizations from
curated document indexes.

# Recursive Spatial Grammars

## Purpose

Recursive spatial grammars generate architectural
organizations from reusable production rules.

They separate organizational specification from
geometric realization.

## Grammar structure

A grammar contains named rules and a root symbol.

Each rule defines a room template and a collection
of child productions.

Productions specify child symbols, labels,
multiplicities, and attachment parameters.

Recursive references are permitted under an
explicit expansion depth limit.

## Expansion prediction

The number of generated rooms is calculated
before graph materialization.

For symbol s and remaining depth d:

    N(s, 0) = 1

    N(s, d) = 1 + sum(m_i * N(s_i, d - 1))

Repeated subproblems are memoized.

Predictions exceeding the node budget are rejected
before architectural entities are constructed.

## Hierarchical identity

Generated room names preserve organizational ancestry.

Each node records its originating grammar symbol,
parent, expansion depth, and semantic category.

Repeated productions receive deterministic
numerical suffixes.

Generated sibling-name collisions are rejected.

## Semantic inheritance

A room inherits its parent's category when its
template does not specify an explicit category.

Explicit categories override inherited categories.

Content fields are local to the corresponding
room template.

## Graph compilation

Grammar expansion produces an ordinary SpatialGraph.

The initial grammar formalism generates rooted trees.

A successful expansion satisfies:

    E = V - 1

    beta_1 = 0

The resulting graph is compatible with existing
topology, realization, and navigation modules.

## Computational bounds

Default expansion limits:

- 512 generated rooms.
- 32 recursive expansion levels.

The experimental catalogue has a five-second
execution limit.

## Architectural validation

The experimental pipeline verifies grammar expansion,
spatial realization, boundary consolidation,
surface topology, and agent-relative navigability.

## Limitations

A valid grammar expansion does not guarantee
collision-free architectural realization.

The current placement algorithm may reject large
or densely branching organizations.

Recursive grammars currently generate trees,
not arbitrary cyclic or cross-linked graphs.

Depth truncation is deterministic rather than
controlled by conditional production rules.

The implementation does not yet provide stochastic
productions, geometric optimization, incremental
expansion, or corpus-driven rule generation.

## Subsequent development

Architectural furnishings will introduce spatial
contents within generated rooms.

Semantic manifests will associate architectural
entities with external documents and collections.

Corpus integration will derive grammar specifications
from curated organizational indexes.

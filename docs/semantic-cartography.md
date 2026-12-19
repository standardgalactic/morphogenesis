# Semantic Cartography

Semantic cartography transforms intellectual relationships into
spatial proximity while preserving the architecture's topological
structure and the corpus's persistent semantic identities.

## Representation

Room profiles aggregate normalized collection names, categories
and tags. Frequencies are normalized by the number of documents
assigned to each room.

Weighted Jaccard similarity measures overlap between room profiles.

Explicit document references supply supplementary affinity evidence.

The combined affinity score is not itself a distance metric.

## Optimization

The architectural graph is represented as a fixed binary tree.

Collection rooms are permuted among the existing tree slots.

The optimization objective is the affinity-weighted mean
graph distance between rooms.

Bounded pairwise exchanges are accepted only when they improve
the objective.

## Invariants

The process preserves document identifiers, semantic manifests,
bookshelf assignments, room membership and graph size.

Physical admissibility remains the responsibility of the existing
architectural realization pipeline.

## Usage

Semantic ordering is optional:

    python3 -m morphogenesis.viewer examples/corpus/cartography.json \
        --semantic-order

The same option is supported by the corpus compiler and
headless Blender library experiment.

## Computational limits

Cartographic optimization is bounded by room count, metadata
count, profile size, reference count, swap count and evaluation
count.

Large corpus experiments compile semantic and spatial
representations without automatically generating physical geometry.

## Limitations

Metadata overlap is a proxy for intellectual relatedness.

The optimizer does not claim to find a global optimum or infer
relationships absent from the supplied corpus.

Graph distance measures room-to-room connections rather than
continuous physical distance.

The metadata and reference weighting constants are provisional.

# Interactive Realization

Morphogenesis exports realized spatial corpora as interactive environments
using a versioned scene representation and native WebGL.

The browser consumes the consolidated architectural boundary and transformed
furnishing meshes produced by the Python geometry pipeline.

Semantic identities, document locations, source references and navigation
relationships are preserved during serialization.

## Exploration

Generate an interactive scene:

    python3 -m morphogenesis.viewer examples/corpus/research.json \
        --namespace flyxion

Serve the viewer locally:

    python3 -m http.server 8765 --bind 127.0.0.1 --directory viewer

## Collision model

The occupant is approximated by a horizontal square clearance footprint.
Movement is evaluated against the union of admissible interior volumes
and rejected when its swept footprint intersects furniture or leaves
that union.

Axis-separated movement permits sliding along architectural boundaries.

## Limitations

The initial viewer supports level, orthogonal environments, stationary
furnishings and desktop keyboard exploration.

Bookshelves support articulated geometry and optional proxy representations.
Room-level routes do not establish arbitrary furniture-level reachability.

Scene generation is bounded by the existing architectural realization
limits, the consolidation cell budget, a triangle budget and a
serialization size limit.

The browser requires no external rendering libraries or remote services.
Generated scene contents are excluded from version control.

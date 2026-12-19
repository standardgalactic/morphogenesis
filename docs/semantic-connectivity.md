# Semantic Connectivity

The lexical cartography arranges collection rooms on a binary tree.
Semantic connectivity augments the already realized tree with physical
corridors selected from the positive room affinities reported by
cartography (at most 64 reported relationships).

Each candidate connects two previously nonadjacent collection rooms.
The greedy priority is the decrease in the total affinity-weighted
shortest-path hop count over the reported relationships. A candidate is
accepted only if a straight or one-bend orthogonal corridor can connect
centered portals on previously unused walls. The corridor envelope must
not overlap the endpoint rooms and must retain a small separation margin
from unrelated rooms and passages, the new doorways must preserve
existing furnishings and connected interior free space, the occupant
must fit the passage, and the consolidated architecture must succeed.
Failed candidates do not leave open doorways or partial corridors.

The augmentation works on the completed tree and preserves existing
room placements, furnishing placements, original corridor connections,
corpus identifiers and bibliographic relations. The compiled graph
remains the tree; the spatial realization graph records the additional
physical edges. Its construction plan remains the original tree plan.
Routed connections are a terminal augmentation, not a new strategy for
placing rooms.

The scene serializes each bent corridor as the union of its rectilinear
walkable rectangles plus a centerline path. Its navigation guidance
targets the bend before the final doorway. The geometric collision
kernel checks the complete swept occupant footprint along those parts.

## Run

```sh
time timeout -k 1s 5s python3 -m morphogenesis.viewer \
    manifests/corpus/expanded.json --namespace flyxion --semantic-connections
```

This option implies lexical cartography and relational discovery.
The default is at most two new connections, with up to eight candidate
pairs. `--max-shortcuts` accepts 0 through 3. There are at most 16 rooms.
An absence of geometrically feasible links is a valid result. Neither
the lexical objective nor the bounded candidate search promises a
global optimum or minimum physical travel time. This stage searches only
straight and one-bend paths, not arbitrary obstacle detours.

The report distinguishes attempted, rejected and accepted pairs and
gives the weighted mean room-hop count before and after augmentation.
The existing lexical-only and default viewers remain available.

## Tests

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests \
    -p 'test_semantic_connectivity.py' -v
time timeout -k 1s 5s python3 -m morphogenesis.viewer \
    examples/corpus/cartography.json --namespace connectivity --semantic-connections
time timeout -k 1s 5s node tests/test_semantic_connectivity.js
time timeout -k 1s 5s node tests/test_viewer_collision.js
```

The synthetic fixture has six collections and a seven-room tree. Two
one-bend connections create two independent cycles, reducing the
weighted mean hop count from approximately 1.318 to 1.0. The JavaScript
regression walks from room center to room center through each new
corridor and checks guidance in both directions.

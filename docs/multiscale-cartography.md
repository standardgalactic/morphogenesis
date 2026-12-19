# Multiscale Cartography

The wing layout treats a collection as an architectural district rather than
as a single room. The entrance opens into a northward gallery spine.
Each successive gallery connects to at most two collection wings, extending
west and east. A wing consists of one or more consecutive reading rooms.
Each reading room retains the compiler's normal semantic bindings and
bookshelf allocation. Galleries have navigation nodes but contain no books.

The layout is optional; the default tree layout and its allocation policy
remain unchanged. The new layout uses twelve documents per reading room
and six per shelf by default. Collections of arbitrary relative sizes
are split into bounded room allocations; the original document identifiers
are independent of the choice of layout or capacity. Room identifiers
remain deterministic for a given allocation; their physical positions
may change when wings are reordered.

For C nonempty collections and R reading rooms, the total room count is
1 + ceil(C/2) + R. This count includes the entrance and galleries, and
is predicted before the environment is built. Wing layouts have a
maximum of 32 total rooms and 128 shelves, with CLI capacities limited
to 60 documents per room, 20 per shelf and 16 shelves per room.
These are upper bounds, not promises that every combination will fit;
normal geometric, furnishing, navigation and serialization checks
remain active.

## Semantic placement

With semantic ordering, whole collection wings can exchange positions.
Reading rooms inside each wing remain consecutive. The objective uses the
up to 64 strongest positive room relationships exported by the existing
cartographic analysis. The distance between two rooms in the same wing
is the difference in their depths. For rooms in distinct wings it is
the sum of their depths plus the difference between their gallery
positions. These distances count edges in the actual gallery graph,
not hypothetical binary-tree edges. The reported objective is a
weighted mean over these selected relationships, and does not claim
to minimize metric walking distance or find the global optimum.
The search permits at most eight accepted swaps and 512 evaluations.

The physical shortcut stage remains available for at most sixteen
total rooms. It can add cycles if the existing geometric admissibility
conditions are met. No additional shortcut is guaranteed.

## Usage

```sh
python3 -m morphogenesis.viewer examples/corpus/cartography.json \
    --layout wings --lexical-order
```

To subdivide a small corpus more visibly:

```sh
python3 -m morphogenesis.viewer examples/corpus/cartography.json \
    --layout wings --room-capacity 3 --shelf-capacity 3 --lexical-order
```

Run the bounded benchmark with:

```sh
time timeout -k 1s 5s python3 experiments/corpus/wing_catalogue.py
```

The benchmark constructs and serializes synthetic scenes of up to 200
documents and checks the 32-room boundary. It prints progress before
each case and writes a numerical baseline to the generated manifests
directory. It neither renders Blender images nor reads local documents.

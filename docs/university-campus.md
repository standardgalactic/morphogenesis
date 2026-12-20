# University Campus

The campus planner partitions a validated corpus by subject into
independently loadable library buildings. Large collections are divided
into bounded, successive buildings. The campus manifest retains every
document key and all cross-building reference edges. Each local library
receives the references that can be resolved inside that building; the
existing library viewer cannot yet navigate across buildings by citation.

The site plan arranges conceptual building plots along a central avenue.
The SVG plan is a navigation hub, not an exterior 3D scene, and plot
dimensions do not correspond to the actual generated interior footprint.
A built plot or its directory entry opens that building's existing 3D
viewer. An added Campus link returns to the hub.

## Plan, then build

```sh
time timeout -k 1s 5s python3 -m morphogenesis.campus \
    manifests/corpus/campus-acquired.json
```

This creates manifests/university/campus.json and index.html, and lists
all building identifiers, work counts and titles. No 3D scenes are
generated during planning. The default capacity is 60 documents per
building; accepted capacities are 1–120, with at most 32 buildings.

Copy one printed building identifier into the next command:

```sh
time timeout -k 2s 25s python3 -m morphogenesis.campus \
    manifests/corpus/campus-acquired.json --build BUILDING_ID
```

Use the same capacity and namespace for planning and building. At most
three explicit --build options are permitted per invocation. Each
building is compiled through the existing viewer CLI with the wings
layout, 30 books per room and 15 per shelf. The default child-process
timeout is 15 seconds; --seconds-per-building permits 1–30 seconds.
These are upper bounds, not performance guarantees.

Generated building directories incorporate a fingerprint of their
corpus, namespace and local Python/viewer source files. A previously
successful matching revision is reused. A failed export does not replace
an existing revision; the temporary staging directory is removed.
Old revisions remain on disk and are not linked by the current plan.
The complete corpus is never passed into a single viewer invocation.

Serve locally:

```sh
python3 -m http.server 8001 --bind 127.0.0.1 --directory manifests/university
```

Open http://localhost:8001/. The output is under ignored manifests/
by default; no publication happens automatically. Review the corpus
before moving any generated pages to a public destination.

## Controls

The interior viewer also accepts J/K/L/; in the same directional order
as Vim's H/J/K/L: left/down/up/right respectively. These turn the camera,
while WASD remains walking and strafing. Arrow keys and touch controls
remain available.

## Tests and limits

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_campus.py -v
node --check viewer/viewer.js
```

Tests exercise deterministic partitioning, cross-building references,
budget rejection, staging, a mocked viewer export and the directory
hub. A real building export requires the locally installed corpus and
viewer compiler. The outer walkable campus, physical door transitions,
museum displays, and campus-wide content search are subsequent milestones.

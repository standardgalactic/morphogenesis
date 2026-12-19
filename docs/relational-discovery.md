# Relational Discovery

Discovery translates existing stable document identities, explicit
references, and title/abstract TF-IDF scores into navigable book links.
It never adds inferred citations, changes collection membership, or
creates new rooms or corridors.

Generate a scene with discovery:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.viewer \
    manifests/corpus/expanded.json --namespace flyxion --lexical-order
```

Lexical ordering now automatically includes discovery. To keep the
default room arrangement while adding related books, use `--discover`
without `--lexical-order`. Either option performs bounded lexical
analysis; when both ordering and discovery are enabled, the scores are
computed independently for those two operations. The existing default
viewer generation is otherwise unchanged.

Select a document in the directory and click Read abstract, or click a
physical book in the viewport. With mouse capture active, click or press
Enter to examine the book under the crosshair. Clicking empty space
captures the mouse. The Related works section appears if there are matching documents.
Clicking an entry selects it as the navigation destination, closes the
inspection dialog if open, and activates the existing room route,
wayfinding cues and book highlight. Directory filters reset to make
the new destination visible. There is no teleportation.

Each document displays up to six links, ranked with explicit references
first and then by decreasing lexical similarity. Both directions of
an explicit reference are labelled separately (References and
Referenced by). Incoming and outgoing citations and lexical similarity
can coexist in one link. The default lexical threshold is 0.05, a
heuristic, not a calibrated confidence value. The highest ranked links
can be asymmetric when a document has more neighbors than the display
limit. The computed lexical similarities themselves are symmetric.

The scene contains the bounded discovery manifest keyed by the same
stable identifiers as physical books. Scenes generated without discovery
continue to function normally and omit the Related works section.

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p 'test_discovery.py' -v
time timeout -k 1s 5s node tests/test_discovery.js
```

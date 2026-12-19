# Lexical Affinity

Corpus records retain their curated collections, categories, tags, stable
identifiers and explicit references. A new optional analysis computes
symmetric lexical affinities from titles and abstracts without introducing
citation relations or mutating the corpus.

The tokenization discards simple TeX command names, uses lowercase English
alphabetic tokens of length three or more, and drops a small stopword list.
Title tokens count three times before logarithmic term-frequency weighting.
Smoothed inverse document frequency and cosine similarity give a score
between zero and one. An empty vector or disjoint vocabulary produces
zero affinity. Missing abstracts use titles only. This is approximate
lexical evidence, not a semantic embedding or verification of a citation.

The analysis accepts at most 200 records and one million title and abstract
characters, and rejects workloads exceeding five million sparse-vector
term comparisons before evaluating the cosine pairs. It neither scans
document bodies nor retrieves URLs.

```sh
time timeout -k 1s 5s python3 -m morphogenesis.corpus.affinity \
    manifests/corpus/expanded.json
```

The default output, `manifests/corpus/affinity.json`, records positive
document pairs separately from the canonical corpus and reports its
evidence type, coverage, vocabulary and budget measurements.

## Architectural ordering

```sh
time timeout -k 1s 5s python3 -m morphogenesis.viewer \
    manifests/corpus/expanded.json --namespace flyxion --lexical-order
```

Lexical ordering supplements the existing metadata-only semantic
cartography. Room-to-room lexical affinity is the mean cosine across all
document pairs in the two rooms, including zero-affinity pairs. The
optimization objective then uses 0.375 times weighted Jaccard metadata
similarity, 0.375 times lexical affinity and 0.25 times the presence of
an explicit reference. These are heuristic coefficients, not calibrated
semantic probabilities. Existing `--semantic-order` and default behavior
remain unchanged. Room memberships, document identity, citations, and
the underlying tree topology are preserved. Only the assignment of
collection rooms to tree positions is optimized, not new corridors
or the placement of books within a room.

Mean hop counts before and after refer to the same hybrid objective.
A non-improving ordering is left unchanged; the bounded local search
does not guarantee a global optimum.

Run the targeted regressions and the synthetic metadata benchmark:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p 'test_affinity.py' -v
time timeout -k 1s 5s python3 -m unittest discover -s tests -p 'test_cartography.py' -v
time timeout -k 1s 5s python3 experiments/corpus/affinity_catalogue.py
```

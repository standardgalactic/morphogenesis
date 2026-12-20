# Morphological Selection

A seeded machinery generator can produce many valid recipes, but
validation alone does not decide which assets deserve further work.
This module separates ranking from search and rendering. It evaluates
a saved catalogue using deterministic, adjustable objective functions
and chooses a subset balancing quality and dissimilarity. No language
model, network service, Blender, or new geometry computation is needed
for the default selection workflow.

## Select from a catalogue

```sh
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.select \
    manifests/mechanics/generated/seed-42/catalogue.json \
    --count 6 --profile balanced --diversity 0.45
```

This writes `selection.json` alongside the input catalogue. The JSON
contains the full quality ranking and the chosen subset, with the
normalized metric weights, individual metrics, raw measurements, recipe
names, content fingerprints, quality and nearest-selected distance.
The command prints the shortlist. It does not move or change the
original recipes, recompile meshes, or render assets.

The requested selection count must be between one and the available
number of accepted candidates (at most 32). The default is six.
Use `--output` to choose a different report if the default already
exists. Existing reports are not overwritten. A partially completed
generation catalogue may be selected from if it contains sufficient
accepted entries.

Only fully validated catalogue entries are eligible by default.
A plan-only catalogue may be selected using `--allow-planned`, but its
geometry complexity and economy use conservative predictions in
place of actual counts. Mixed validation levels are rejected to avoid
comparing predictions and measurements.

## Measurable features

Let P be the mesh component count, V the vertex count, C the transform
channel count, K the number of clip keys, R the total number of pose
records, D the maximum graph depth from the root driver, and F the
number of distinct geometry-producing mechanism families. The abstract
ratio component is excluded from F.

| Metric | Normalization | Interpretation |
| --- | --- | --- |
| complexity | (P/120 + V/100000)/2 | Geometric detail proxy |
| hierarchy | D/12 | Depth of motion dependencies |
| variety | F/6 | Coverage of current geometric families |
| motion | C/240 | Number of animated transform channels |
| regularity | Equal typed-subtree sibling pairs / all sibling pairs | Repetition of structural branches |
| economy | 1 - (V/100000 + R/28920 + K/241)/3 | Preference for lower data and sampling cost |
| packing | Sum of station XY envelope areas / bounding XY rectangle area | Layout compactness proxy |

If no sibling pair exists, regularity is zero. This descriptor ignores
physical size and material phase; it is not a measurement of geometric
mirror symmetry. Similarly, motion counts channels rather than speed,
energy or amplitude. Geometric complexity and economy are based on
mesh/data counts rather than aesthetics or actual measured runtime.
Fixed normalization makes objective scores comparable across different
catalogues using the same metric definitions and validation level.
These weights and denominators express computational objectives,
not universal or statistically calibrated beauty scores.

The packing measure refers only to the non-overlapping, conservative
station envelopes in the current generated two-column display layout.
It does not measure the packing fraction of solid material or establish
a mechanically compact or manufacturable machine.

## Objectives

The built-in weight profiles are:

| Profile | Weights |
| --- | --- |
| balanced | complexity .25, hierarchy .20, variety .25, motion .15, regularity .05, economy .10 |
| elaborate | complexity .40, hierarchy .25, motion .25, variety .10 |
| economical | economy .55, variety .20, hierarchy .15, regularity .10 |
| compact | packing .55, economy .25, variety .20 |

Quality is the weighted average of the selected normalized metrics.
Custom weights replace the named profile rather than modifying it:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.select \
    manifests/mechanics/generated/seed-42/catalogue.json \
    --count 4 --weight variety=2 --weight hierarchy=1 \
    --weight economy=1 --diversity 0.6 \
    --output manifests/mechanics/generated/seed-42/selection-custom.json
```

Weights must be nonnegative and finite, with at least one positive
weight. Their sum is normalized to one.

## Diversity

A station graph is a typed rooted forest. Descriptor multisets count
node types, typed edges and canonical rooted subtree signatures.
Parameter descriptors record explicitly supplied parameter names and
values, associated with their typed path and subtree. These are
invariant to the ordering and names of nodes. They characterize recipes,
not actual visual similarity; different parameter encodings may describe
the same physical shape.

Dissimilarity is a weighted combination of multiset Jaccard distances:
70% structural descriptors, 30% parameter descriptors. It lies in
[0,1]. The first selected recipe maximizes quality. Each subsequent
recipe maximizes

    (1 - diversity) * quality + diversity * minimum_distance_to_selected

The default diversity parameter is 0.45. At zero, selection is simply
quality ranking; at one, every selection after the first maximizes the
minimum descriptor distance from the current subset. Ties are resolved
by quality and then the stable recipe fingerprint. This greedy rule is
deterministic but is not guaranteed to find a globally optimal subset.

## Spatial selection

New catalogues record station-envelope packing during their original
geometry validation, without another mesh build. Older catalogues
remain compatible with the balanced, elaborate and economical profiles.
For the compact profile, explicitly reconstruct only the old entries
that lack spatial measurements:

```sh
time timeout -k 2s 20s python3 -m morphogenesis.mechanics.select \
    manifests/mechanics/generated/seed-42/catalogue.json \
    --count 6 --profile compact --measure-spatial \
    --output manifests/mechanics/generated/seed-42/selection-compact.json
```

Review progress and rough ETA after each entry. This reconstruction
is independent of Blender, checks actual geometry counts against the
catalogue, and does not modify the original catalogue. Omit
`--measure-spatial` for catalogues generated with the new version.
The selection layer verifies recipe fingerprints and animation plans;
it otherwise uses the local generator's recorded mesh metadata.

## Reference experiment

For the previously generated twenty machines (seed 42, fully validated),
the balanced profile selected six machines in 0.169 seconds wall-clock,
including Python startup. The compact profile reconstructed the old
catalogue's missing measurements in 4.152 seconds. A compact selection
from a newer six-machine catalogue took 0.155 seconds wall-clock
without rebuilding geometry.

| Diversity | Mean objective quality | Minimum pair distance | Mean pair distance |
| ---: | ---: | ---: | ---: |
| 0.00 | 0.3445 | 0.5613 | 0.8076 |
| 0.45 | 0.3151 | 0.7318 | 0.9188 |
| 1.00 | 0.2587 | 0.8633 | 0.9654 |

These are reference measurements for this particular batch and objective.
They show the expected trade-off between objective quality and
descriptor diversity, not improved artwork or physical performance.

The balanced shortlist, in order, was 013, 014, 010, 019, 002, 017.
To inspect the first selected machine without rendering the others:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.compile_machine \
    manifests/mechanics/generated/seed-42/machine_42_013.json

time timeout -k 2s 30s ./scripts/blender-run \
    experiments/mechanics/composed_machine.py \
    manifests/mechanics/machine_42_013.machine.json \
    --preview --size 512 --samples 16
```

## Tests

```sh
time timeout -k 1s 5s python3 -m unittest discover \
    -s tests -p test_morphological_selection.py -v
```

The nine tests check metric bounds, graph descriptor invariance,
branch regularity, distance, deterministic selection, the effect of
diversity, backwards compatibility, packing and input rejection.

## Scope

Selection is independent of the geometric validity tests. It ranks
already accepted prototypes rather than replacing validation, and it
does not prove physical fit, mechanical advantage, gravitational
realism or artistic value. It makes the selection criteria explicit so
they can be modified and compared experimentally.

The same score and diversity criteria can guide heritable variation
in [Evolutionary Machinery](evolutionary-machinery.md).

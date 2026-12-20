# Seeded Machinery

The mechanism generator searches a space of declarative motion graphs
using a local seeded pseudorandom number generator. It does not call a
language model, use a network service, or start Blender. Its output is a
catalogue of validated configurations, not an automatically rendered
collection. The existing compiler and renderer remain independently
invocable.

## Generate

From the repository root, start with a small batch:

```sh
time timeout -k 2s 30s python3 -m morphogenesis.mechanics.generate \
    --seed 42 --count 6 --max-stations 5 --max-keys 241
```

The new output directory defaults to
`manifests/mechanics/generated/seed-42`. Each accepted recipe is saved
as a standalone JSON file, for example `machine_42_006.json`.
The catalogue records the recipe, its canonical SHA-256 fingerprint
(excluding its assigned name), rational-cycle plan, conservative
geometry prediction and measured validation results. A different seed
selects a different sequence of proposals.

To generate a fresh batch of twenty machines with the same seed, use
a different output directory:

```sh
time timeout -k 2s 30s python3 -m morphogenesis.mechanics.generate \
    --seed 42 --count 20 --max-stations 5 --max-keys 241 \
    --time-budget 25 \
    --output manifests/mechanics/generated/seed-42-batch20
```

The default output directory and any explicitly supplied output
directory must not already exist. No recipe from an earlier experiment
is overwritten. Recipes and catalogue checkpoints are written after
each accepted candidate; a hard interruption can leave the catalogue
marked running and, at most, an additional recipe not yet indexed.
An exhausted search returns exit status 2 and retains its partial
catalogue. Invalid arguments or filesystem errors return status 1.

## Search controls

| Option | Default | Meaning |
| --- | ---: | --- |
| --seed | 42 | Nonnegative integer up to 2^31-1 |
| --count | 6 | Target accepted recipes (1–32) |
| --min-stations | 2 | Lower station count (1–8) |
| --max-stations | 5 | Upper station count (1–8) |
| --max-keys | 241 | Maximum animation keys |
| --max-parts | 120 | Maximum mesh components |
| --max-vertices | 100000 | Conservative vertex budget |
| --max-faces | 100000 | Conservative polygon budget |
| --frames-per-turn | 36 | Driver sampling (24–120) |
| --fps | 24 | Frame rate (12–60) |
| --max-attempts | 8 × count | Maximum candidates, capped at 256 |
| --time-budget | 20 | Soft wall-clock seconds (up to 120) |
| --kinds | all | Allowed component kinds |
| --plan-only | off | Skip 3D construction and motion sampling |

The time limit is checked between attempts, not during a mesh operation;
the shell timeout is the independent hard stop. Progress is flushed
after each attempt with the acceptance count, rejection reason if any,
elapsed time and a rough remaining-time estimate. A proposal may
exhaust a budget rather than producing the requested count.

A restricted experiment is possible without changing Python:

```sh
time timeout -k 2s 15s python3 -m morphogenesis.mechanics.generate \
    --seed 543 --count 5 --max-stations 4 --max-keys 145 \
    --kinds gear_train geneva slider_crank eccentric_cam \
    --time-budget 10
```

## Admissibility

The generator samples from discrete, dimensionally bounded parameter
families. For each proposed graph it chooses a source from the driver
or earlier rotational output, so it never proposes a dependency cycle
or tries to drive rotation from a linear output. Logical ratio
components always feed an immediately following geometric station.
Parallel branches from the driver are allowed.

The graph compiler first computes an exact conservative period from
rational rotor windings. A separate geometry estimate counts components,
animation channels and pose records and bounds vertex and polygon
counts. For geared components the bound follows the length of their
two-dimensional tooth contours. Other current reference components
are bounded by 512 vertices and faces per part. This intentionally
overestimates small meshes and can reject a valid machine under a tight
budget. When adding another geometry implementation, update this
estimator and its tests as necessary.

The normal search then compiles the candidate using the actual motion
and mesh generators, checks topology and cycle closure, and confirms
the geometry counts do not exceed the prediction. The compiler also
checks angular steps and measures midpoint interpolation errors.
Candidates rejected by either stage are counted with their reasons.
Only accepted recipes are written, with duplicates suppressed by their
canonical recipe fingerprint. Full packages are not retained unless
the user invokes the compiler separately.

The `--plan-only` mode accepts candidates on the basis of graph and
budget prediction alone and marks them planned, not mesh-and-motion
validated. It can be used for cheap exploratory searches. The same seed
and settings produce the same proposal sequence for the same code and
compatible Python runtime. A short time budget may truncate the
sequence, and plan-only and full-validation acceptance can differ.

## Compile and render an individual result

```sh
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.compile_machine \
    manifests/mechanics/generated/seed-42/machine_42_006.json

time timeout -k 2s 30s ./scripts/blender-run \
    experiments/mechanics/composed_machine.py \
    manifests/mechanics/machine_42_006.machine.json \
    --preview --size 512 --samples 16
```

This generates the mesh-and-motion package, animated GLB, native
Blender file, and one still preview. It does not render every frame or
every recipe. The generated configuration can also be edited manually.

## Reference benchmark

Seed 42, twenty accepted recipes, two to five stations, 36 intervals
per driver turn, 241 maximum keys:

| Stage | Result |
| --- | ---: |
| Proposals | 38 |
| Accepted | 20 |
| Rejected before mesh construction (key budget) | 18 |
| Plan-only batch, wall time | 0.205 s |
| Fully validated batch, wall time | 4.187 s |
| Six-recipe fully validated batch, wall time | 1.560 s |
| Selected machine 006, compilation | 0.431 s |
| Selected machine 006, Blender export and 512px/16-sample preview | 5.918 s |

Machine 006 consists of a three-gear train, an orrery and a slider-crank.
It has 48 mesh components, 21,306 vertices, 73 pose samples and 34
synchronized GLB channels. The Blender key residual was 1.884e-6.

Run the generator's tests independently:

```sh
time timeout -k 1s 5s python3 -m unittest discover \
    -s tests -p test_machine_generator.py -v
```

The scope remains prescribed rigid kinematics. The generator does not
invent new component families, route physical shafts, optimize
mechanical advantage, certify contact or detect all interferences.
A validated recipe is a bounded visual and kinematic prototype, not
a physically certified machine design.

To rank a generated catalogue and choose a diverse subset for rendering,
see [Morphological Selection](morphological-selection.md).

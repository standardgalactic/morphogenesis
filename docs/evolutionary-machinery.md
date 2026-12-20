# Evolutionary Machinery

The machinery compiler, seeded generator and morphological selector
provide independent operations for construction, admissibility and
selection. Evolution adds heritable variation and lineage without
requiring new Python code for each asset.

The generic search engine is `morphogenesis/evolutionary_search.py`.
It has no dependency on machinery, mesh data, Blender, a filesystem,
or a network service. Its callbacks define genotype mutation,
identity, evaluation, survivor selection and optional persistence.
The concrete machinery adapter is
`morphogenesis/mechanics/evolve.py`.

## A bounded evolutionary experiment

Begin with an existing fully validated catalogue, such as the twenty
machines generated with seed 42. From the repository root:

```sh
time timeout -k 2s 30s python3 -m morphogenesis.mechanics.evolve \
    manifests/mechanics/generated/seed-42/catalogue.json \
    --seed 73 --population 4 --generations 3 --offspring 4 \
    --max-attempts 96 --time-budget 20
```

The selection module chooses four distinct eligible founders using
the chosen objective and diversity. For each generation the algorithm
samples parents uniformly from the unchanged population of the previous
generation, proposes single-parent mutations and validates each child.
No child becomes a parent before survivor selection.

The survivor pool is the union of the previous population and all
admissible children in the generation. The existing morphological
selection rule selects the requested number of survivors. Because
it selects the highest objective score first, the maximum quality in
the surviving population cannot decrease during a run with fixed
weights. Mean quality may decrease because of diversity selection.
Neither property establishes an improvement in physical performance
or artistic quality.

## Mutation vocabulary

| Mutation | Change |
| --- | --- |
| parameters | Resample the selected mechanism's dimension and tooth-count parameters from the existing bounded families |
| replace | Replace a station's mechanism kind and parameters with a compatible kind |
| rewire | Change a station's rotational source without introducing a cycle |
| add | Add a geometry-producing station driven by an existing rotation |
| insert_ratio | Insert an abstract rotational transmission along a dependency edge |
| remove | Remove a leaf station if it does not orphan an abstract ratio |

Each mutation preserves the parent's recipe, makes one change and
records its old/new information. Structural restrictions ensure that
only rotation outputs drive rotational inputs, cycles cannot be
created by rewiring, and abstract ratios cannot be left as unused
terminal stations.

Every candidate is subject to the existing period prediction,
geometry-budget checks, closed orientable manifold mesh validation,
key sampling and material-pose closure tests. A candidate can fail
even when its graph is structurally typed. Rejections are recorded
with parent, generation, mutation and reason; a previously attempted
genotype is not evaluated repeatedly.

The genotype identity hash is canonical over the typed dependency
forest, supplied parameter values, frame rate and sampling density.
It ignores arbitrary station identifiers and declaration order.
This deliberately treats changes in derived station layout arising
only from declaration order as duplicates. Explicit default
parameters and omitted defaults may still hash differently.
A separate recipe fingerprint preserves the original serialized
configuration identity and is compatible with the generator/selector.

## Controls and budgets

| Option | Default | Limit or meaning |
| --- | ---: | --- |
| --seed | 73 | Independent mutation seed |
| --population | 4 | 1–16 surviving individuals |
| --generations | 3 | 1–8 generations |
| --offspring | 4 | 1–16 accepted children per generation |
| --max-attempts | 96 | 1–256 total mutation attempts |
| --time-budget | 20 | Soft seconds limit, up to 120 |
| --profile | balanced | Existing morphological objective profile |
| --diversity | 0.45 | Trade-off between objective and novelty |
| --weight | unset | Repeatable custom metric=weight values |
| --min-stations / --max-stations | inherited | 1–8 |
| --max-keys / --max-parts | inherited | Bounded by compiler limits |
| --max-vertices / --max-faces | inherited | Conservative geometry budgets |
| --kinds | inherited | Allowed mechanisms |

The combined pool cannot exceed 32 candidates and the total
archive cannot exceed 128 accepted genomes. The original catalogue's
animation and mesh limits are inherited unless explicitly overridden.
Only fully validated founder catalogues are supported. A compactness
profile requires spatial metadata from catalogues generated after the
morphological-selection update.

The soft time limit is checked between mutation attempts; founder
ranking and an indivisible mesh compilation may add time. Use the
outer shell timeout as the hard limit. Progress and a rough ETA
are printed after each attempt. If attempts or time run out, the
run selects survivors from any available partial generation,
records the incomplete status, preserves the archive and returns
exit status 2. An invalid invocation returns status 1.

## The persistent archive

The default output directory is
`manifests/mechanics/evolution/seed-73`. An existing directory
is never overwritten; provide `--output` to retain multiple runs.

- `evo_73_001.json`, etc.: every accepted genome, including founders
  and descendants that later failed survivor selection.
- `lineage.json`: complete accepted ancestry with parent identifiers,
  birth generation, mutation descriptions, evaluation reports,
  rejected attempts and generation histories. It records the input
  catalogue path and its SHA-256 hash, the search limits and weights.
- `catalogue.json`: the current selected population, in the same
  catalogue format used by the independent generator and selector.

The files are checkpointed after each attempt and after survivor
selection, using atomic replacement for each JSON file. A hard
interruption can leave some accepted children marked pending,
with the population catalogue still describing the previous
completed selection. The manifest records this explicitly; it is not
an exact resume checkpoint containing the pseudorandom generator state.
The current population can be used as the founder catalogue of a
new, independent run, retaining provenance through the original
lineage file and source-catalogue hash.

```sh
time timeout -k 2s 20s python3 -m morphogenesis.mechanics.evolve \
    manifests/mechanics/evolution/seed-73/catalogue.json \
    --seed 74 --population 4 --generations 1 --offspring 2
```

## Reference run

With the earlier twenty-machine catalogue (seed 42), the evolution
seed 73, four founders and three generations of four accepted
children completed in 5.904 seconds wall-clock. Sixteen mutations
were attempted, twelve passed and four exceeded the key budget.

| Generation | Survivors | Accepted children | Best objective | Mean objective |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 4 | 0 | .3966 | .3489 |
| 1 | 4 | 4 | .3966 | .3350 |
| 2 | 4 | 4 | .3966 | .3350 |
| 3 | 4 | 4 | .4141 | .3585 |

The best descendant, `evo_73_014`, was born in generation 3
from surviving founder 002. It adds an orrery to the founder's
gear train, planetary transmission and two eccentric cams. It
contains 68 mesh components, 26,858 vertices and 145 animation
samples. Its clip duration is six seconds. These are reference
results, not a promise that every run increases the initial best
score. All scores are computed against the chosen objective.

Compile and render the selected descendant independently:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.compile_machine \
    manifests/mechanics/evolution/seed-73/evo_73_014.json

time timeout -k 2s 30s ./scripts/blender-run \
    experiments/mechanics/composed_machine.py \
    manifests/mechanics/evo_73_014.machine.json \
    --preview --size 512 --samples 16
```

## Verification

```sh
time timeout -k 1s 5s python3 -m unittest discover \
    -s tests -p test_evolutionary_machinery.py -v
```

The nine tests exercise the generic engine on non-mechanical
genotypes, identity invariance, single-parent ancestry, all six
mutation operators, deterministic search, budget rejection,
checkpointing, survivor elitism and catalogue interoperability.

This is a first evolutionary search over discrete design parameters
and typed kinematic graphs. It does not introduce crossover,
evolution of generator code, physical simulation, collision
certification or unbounded autonomous execution. Its separation
of operators makes adaptations to other procedural asset families
possible, but those adapters have not yet been implemented.

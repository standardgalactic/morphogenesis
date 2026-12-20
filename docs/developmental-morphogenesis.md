# Developmental morphogenesis

A developmental recipe describes how an organism constructs itself rather than
enumerating its finished parts. Three branch states (axis, lateral and tip)
have ordered successor lists and local costs, length decay, angular spread and
upward tropism. A tip has no successors. A lineage can change the production
rules themselves without rewriting the Python implementation.

## Discrete resource ledger

Each branch consumes its state's integer cost from its allocation. If it has
successors and has not reached the age limit, the remaining resource is divided
among its successors, first reserving their minimum costs and then dividing any
surplus equally (earlier successors receive any remainder). If the complete
production cannot be afforded, the branch terminates instead. Unspent resources
at terminal branches are retired, not redistributed.

For each developmental stage, incoming allocation equals expenditure plus
retired resource plus allocation passed to the next stage. For the whole
organism, initial resource equals total expenditure plus total retired
resource. The grammar is evaluated breadth-first and predicts mesh size before
geometry allocation. Resource is restricted to 12–240 units, age to 2–7,
successors to at most three per rule, and geometry to 30,000 vertices and
30,000 faces.

The geometry adapter creates tapering curved branches and colored terminal
buds. An explicit tip has a warm-colored terminal organ; other terminal states
have green buds. A specified stage exports only the growth present by that
age; earlier branches retain their positions as later ones are added. All
stages are prefixes of a precomputed developmental plan, not independent
simulations.

## Local experiments

From the repository root:

```bash
time timeout -k 1s 5s python3 -m morphogenesis.developmental.grammar \
    configurations/developmental/floral_tree.json

time timeout -k 2s 30s python3 -m morphogenesis.developmental.evolution \
    --founder configurations/developmental/floral_tree.json

time timeout -k 2s 30s ./scripts/blender-run experiments/assets/developmental.py \
    configurations/developmental/floral_tree.json --preview --size 384 --samples 16
```

The exporter accepts `--stage 2` for an earlier stage and generates .blend,
.glb and a JSON manifest. A preview is optional and creates only one image.

The search reuses the generic evolutionary engine. It varies successor
insertion/removal/replacement, rule cost, decay, spread, tropism, initial
resource and maximum age. Seeded geometry is held constant across the search.
Selection preserves the strongest objective performer and balances other
survivors against a grammar-distance measure. Balanced, floral and economical
profiles are explicitly heuristic; they do not measure biological fitness.
A recipe name is not part of its genotype identity.

The default search has four founders, three generations, three children per
generation, at most 72 mutation attempts and a 20-second cooperative time
budget. An external timeout is still recommended. Progress is printed per
attempt and lineage and catalogue files are checkpointed. By default outputs
go to `manifests/developmental/evolution/seed-91`; choose a fresh
`--output` directory rather than overwrite an existing experiment.

## Reference run

The supplied floral tree produces 27 branches, 17 terminal organs, 3,654
vertices and 3,574 faces; it spends 47 of 96 resources. The seeded search
with this recipe archived 13 genomes in 11 mutation attempts, including two
duplicates rejected. Its best objective was 0.633455 throughout to four decimal
places. The final highest-scoring recipe was growth_91_006, with 28 branches
and 19 terminal organs. This run verifies search and reproducibility, not
substantial fitness improvement. On the test machine the search took 1.09 s,
the six dedicated tests took 0.53 s and a 384-square, 16-sample CPU preview
including export and Blender startup took 7.07 s.

## Limitations

This is a synthetic resource-accounting model, not physiological simulation.
It does not simulate photosynthesis, biomechanical loading, competition for
light or vascular transport. Individual components are checked for closed,
orientable manifold topology, but overlap is allowed and the result is not
certified to be an intersection-free or welded solid. Growth stages are
individual static exports rather than an animated developmental sequence.

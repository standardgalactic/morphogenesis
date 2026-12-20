# Environmentally conditioned development

A developmental genotype specifies potential productions. Their realized
geometry depends on the surrounding environment. This experiment keeps the
floral-tree genome fixed and varies three local conditions: point attraction,
spherical obstacles and endpoint spacing.

The environment is a small JSON document with a name, a list of lights
(position and strength), a list of obstacles (position and radius), and a
minimum tip_spacing. Coordinates are in model units. At most eight lights
and eight obstacles are accepted; strengths are bounded to 0–4, obstacle
radii to 0.01–4 and spacing to 0–0.5.

## Local rules

At a child branch's origin, a light contributes a directional vector
strength * displacement / (1 + squared_distance)^1.5. The sum of these
vectors biases the natural developmental direction. It does not deflect
the root. This is a softened attraction field, not a simulation of optical
irradiance or photosynthesis.

A proposed branch is rejected if any centerline segment, expanded by
the maximum tube radius, approaches or intersects an obstacle. This
includes the backward extension used by the mesh adapter at parent
joints. The capsule is a conservative bound, so some geometrically
possible branches may be excluded. Terminal organs are likewise tested
using bounding spheres; they may be suppressed independently. The
environment does not bend branches around obstructions actively.

An optional spacing rule excludes branches whose endpoints are too close
to previously admitted endpoints other than their immediate parent.
Breadth-first production order resolves competition deterministically.
This rule does not enforce separation of entire branches.

A rejected production retires its complete resource allocation exactly
once, including the allocation of all potential descendants. Earlier
admitted branches remain unchanged. Unspent natural terminal resources
and environmentally rejected resources are reported separately. Every
stage balances incoming allocation against expenditures, both categories
of retired resource, and allocation passed to the future stage.

The random phase of each potential branch is fixed before environmental
admission. Thus pruning does not alter random draws for other branches.
The empty environment reproduces the original grammar mesh exactly.

## Run the reference experiment

```bash
time timeout -k 1s 5s python3 experiments/developmental/environment_catalogue.py \
    --output manifests/developmental/environment-catalogue.json

time timeout -k 2s 30s ./scripts/blender-run experiments/assets/developmental.py \
    configurations/developmental/floral_tree.json \
    --environment configurations/developmental/environments/canopy.json \
    --preview --size 384 --samples 16
```

The catalogue does not start Blender. It generates and validates five
bounded meshes and reports per-environment timings. The optional output
stores the entire comparison, including stage ledgers. The exporter
writes a separately named blend, GLB, manifest and optional preview for
each environment. The environmental constraints are not part of the
exported mesh. The complete conditioned organism is currently supported;
intermediate stage exports use the original unconditional grammar.

| Environment | Branches | Buds | Environment-retired resource | Mean endpoint x |
|---|---:|---:|---:|---:|
| open | 27 | 17 | 0 | 0.3199 |
| east_light | 27 | 17 | 0 | 1.6588 |
| west_light | 27 | 17 | 0 | -0.9658 |
| canopy | 11 | 7 | 47 | 1.5568 |
| crowded | 22 | 12 | 6 | 0.3447 |

All meshes were individually checked for closed orientable manifold
components. Canopy growth spent 17 units, naturally retired 32, and retired
47 in rejected production allocations: 96 total. Its conservative minimum
obstacle clearance was approximately 0.0146 model units.

Reference machine wall times: 0.31 s for the five-environment catalogue,
0.47 s for seven new regression tests and 6.00 s for one Blender export
and 384-square, 16-sample CPU preview.

## Scope

The algorithm is a deterministic, bounded genotype-to-phenotype map, not
a biological model. Environmental state is static, attraction does not
model shadowing, and rejected resource is not recycled. Buds and branches
may intersect one another. Mesh topology is checked, but the organism is
not certified as a welded intersection-free solid.

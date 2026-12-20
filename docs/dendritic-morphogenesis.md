# Dendritic Morphogenesis

A branching skeleton is a rooted tree with a deterministic sequence of
curved centerlines, controlled by a seed. Each branch terminates at its
children's shared origin. The geometry kernel uses only the standard
library; Blender performs mesh export, materials and optional rendering.

| Preset | Growth style | Default depth | Forks | Branches |
| --- | --- | ---: | ---: | ---: |
| winter_tree | Asymmetric upright tree | 6 | 2 | 127 |
| antler_coral | Short, thick, outward-forking growth | 4 | 3 | 121 |
| exposed_roots | Downward, spreading roots | 5 | 3 | 364 |
| gilded_filigree | Planar ornamental tree | 6 | 2 | 127 |

Depth zero contains only the trunk. For branching factor b and maximum
depth d, the exact number of branches is (b^(d+1)-1)/(b-1), with b^d
terminal tips. Growth exceeding 512 branches is rejected before any
geometry is generated, including in the Blender command-line interface.

Each centerline is a quadratic curve with seeded bend direction and
magnitude. Child directions combine the parent tangent, a transverse
vector and a style-specific directional bias. Lengths decay stochastically
and radii decrease by 0.97/sqrt(b) relative to their parent's starting
radius. This is an area-inspired scaling heuristic, not a physical model
of plant or vascular growth.

The branch mesh is a tapered capped sweep with eight longitudinal
intervals and ten radial sides. A transported frame limits sudden
cross-section rotations. Children extend slightly into their parent
at the joint; the meshes remain independent closed components. Topology
tests verify the boundary of each component, not a watertight Boolean
union of the whole tree. Arbitrary branches may intersect; there is no
collision avoidance, load analysis, resource competition, or foliage
simulation.

## Local usage

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_branching.py -v
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/branching.py
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/branching.py \
    --only antler_coral --preview antler_coral
```

For a larger planar gold ornament with a different seed:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/branching.py \
    --only gilded_filigree --preview gilded_filigree --seed 42 --depth 7
```

The seed is an unsigned 32-bit integer. Depth is 0–8 and forks is 2–3,
subject to the total branch budget. Parameter overrides require --only.
Customized exports have deterministic suffixes that distinguish them
from the default assets. Outputs are written to assets/branching/
(.blend and .glb), manifests/branching/ (parameters, skeleton metrics and
boundary topology), and renders/branching/ (optional PNG images).

Exports contain only the asset; the studio is created afterwards.
Preview settings default to 384 pixels, 16 samples and four CPU threads,
capped at 512 pixels and 32 samples. Only one preview is rendered per
invocation. Progress and an export ETA are printed, and an external
timeout bounds the total execution time.

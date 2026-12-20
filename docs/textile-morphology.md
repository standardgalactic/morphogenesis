# Textile Morphology

Textile assets use explicit strands instead of texture maps or surface
displacement. Each strand is a swept polygonal tube, with capped ends
for open paths and a periodic seam for closed paths. Geometry generation
uses the Python standard library; Blender is only needed for export and
rendering.

## Presets

| Preset | Construction | Parameters |
| --- | --- | --- |
| plain_weave | Alternating warp and weft crossings | count (4–20) |
| twill_weave | Diagonal two-over, two-under crossings | count (4–20) |
| woven_shell | Radially alternating stakes and hoops with decorative rims | stakes (even, 12–32), rows (4–12) |
| braided_ring | Parallel phase-shifted helices on a toroidal path | turns (1–8), strands (2–4) |

The panel crossing sign is `(-1)^(i+j)` for plain weave, and is positive
when `(i-j) mod 4 < 2` for twill. Each family receives opposite elevations
at the crossing. Half-cosine interpolation joins the elevations with
stationary slopes at the lattice sites.

A shell alternates the radial displacement of vertical stakes and periodic
hoops. The shell is open at both ends; the decorative rims intentionally
contact or intersect the ends of the stakes. Each strand is a separate
topological component, rather than a Boolean union.

A braided ring uses major radius R, minor radius A and a phase phi equal
to turns times the toroidal angle plus the strand's phase offset. Its
centerline is ((R+A cos(phi)) cos(t), (R+A cos(phi)) sin(t), A sin(phi)).
The integer number of turns ensures the strand returns to its starting
position and forms a closed loop.

Topology checks verify closed, orientable, manifold strand boundaries.
For N strands of which L are periodic loops, the total Euler
characteristic is 2(N-L). Tests also check edge winding and crossing
clearance at the planar lattice sites. These checks do not certify
global geometric separation, collision-free weaving, fabrication
tolerances, or physical textile mechanics.

## Local experiments

Run the targeted geometry tests first:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_textiles.py -v
```

Export all four defaults without rendering:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/textiles.py
```

Export and preview one asset:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/textiles.py \
    --only woven_shell --preview woven_shell
```

Explore a four-strand, seven-turn braid:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/textiles.py \
    --only braided_ring --preview braided_ring --strands 4 --turns 7
```

Parameter overrides require --only and get deterministic filename
suffixes. Each invocation exports .blend and .glb into assets/textiles/
and writes a topology and parameter manifest into manifests/textiles/.
Preview images go into renders/textiles/. Lighting, camera and ground
are added after asset export so they do not contaminate the mesh files.
The default preview is 384 by 384 pixels, 16 samples, four CPU threads.
A single invocation renders at most one image, capped at 512 pixels and
32 samples. The external timeout bounds the entire invocation.

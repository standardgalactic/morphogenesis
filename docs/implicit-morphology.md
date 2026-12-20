# Implicit morphology

An implicit surface is given by an equation f(x,y,z)=0 rather than an
explicit list of mesh vertices. This experiment uses three periodic
trigonometric fields, commonly employed as nodal approximations to
triply periodic minimal surfaces:

```
G = sin(x)cos(y) + sin(y)cos(z) + sin(z)cos(x)
P = cos(x) + cos(y) + cos(z)
D = sin(x)sin(y)sin(z) + sin(x)cos(y)cos(z)
  + cos(x)sin(y)cos(z) + cos(x)cos(y)sin(z)
```

Coordinates are scaled by 2*pi/period, with a small fixed phase shift.
The actual solid is the band |f| <= band intersected with a sphere
or cube. The use of a maximum combines the two inequalities into a
single scalar field. Band measures a field value, not a metric wall
thickness. The clipped, thickened, discretized objects are not exact
minimal surfaces.

The extractor divides each grid cube into six consistently arranged
tetrahedra. For every sign-changing tetrahedron, linear interpolation
on its edges identifies the zero polygon. Intersection vertices are
shared by their grid edge, and each polygon is triangulated with
outward winding. A strictly positive sampled domain boundary ensures
that the extracted zero polygon never extends across that boundary.
This uses ordinary Python and does not depend on a marching-cubes
package.

An exact sphere serves as a volume and topology regression test.
Periodic specimens are tested for closed manifold topology and
orientation. Sampling resolution, clipping and band width affect
topology; tiny disconnected fragments may occur in other parameter
combinations. Surface extraction is not a proof of geometric
self-intersection absence or manufacturability.

Run the mathematical tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_implicit.py -v
```

Generate four specimens:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/assets/implicit.py
```

Render a single specimen:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/implicit.py \
    --only gyroid_orb --preview gyroid_orb
```

Other presets are schwarz_orb, diamond_orb and gyroid_cube.
Options --resolution, --period and --band allow direct exploration
of the parameter space. These are subject to the sampling and
geometry budget in ImplicitForm. Maximum resolution is 36 cells per
axis; preview resolution is capped at 512 pixels square, with 32
samples and four CPU threads. No image is rendered by default.

Asset files carry their grid resolution and any explicit band or period
override in their names. Outputs appear in assets/implicit,
manifests/implicit and renders/implicit. Only the mesh and material are
saved in the .blend and .glb exports; camera and studio lighting are
added for the optional preview afterward.

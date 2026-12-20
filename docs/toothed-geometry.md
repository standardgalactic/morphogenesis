# Toothed Geometry

The first mechanical experiment produces parameterized external involute
spur gears and a static reference pair. The mathematical kernel does
not import Blender. Its output is a closed annular mesh extruded from
a periodically repeated tooth sector.

## Reference geometry

For tooth count N, module m and reference pressure angle alpha, the
pitch radius is mN/2, the base radius is the pitch radius times cos(alpha),
the outside radius is the pitch radius plus m, and the root radius is
the pitch radius minus 1.25m. These are reference full-depth proportions,
not a manufacturing specification.

An involute can be written in polar coordinates using t, the unwinding
parameter. Its radius is rb sqrt(1+t^2), where rb is the base radius;
its angular displacement is t-arctan(t). At a particular radius r,
t=sqrt((r/rb)^2-1). Sampling is performed uniformly in t between the
first valid involute radius and the tip. Left and right flanks are
reflections, positioned so that the angular tooth thickness on the
pitch circle is the reference circular thickness divided by the pitch
radius. The reference circular thickness is m(pi/2-backlash_ratio).

When the root is below the base circle, the implementation uses a
short sloping polygonal transition, not an extrapolated involute or
a generated trochoidal cutter fillet. The top land and root-space
arcs are also polygonal approximations.

The bore is a polygonal through-hole. Its angular samples correspond
to the outer profile, and each pair of successive samples bounds four
quadrilateral faces. With one connected component and no boundary edges,
the extruded annular surface has genus one and Euler characteristic zero.
Regression tests verify face winding and signed volume against the
difference of planar polygon areas multiplied by gear width.

## Reference assembly

The default pair comprises a 20-tooth brass pinion and a 40-tooth
steel wheel on parallel Z axes. The center separation is the sum
of reference pitch radii, and the phase is set with a pinion tooth
facing the other gear's tooth space. Its ideal external gear ratio
is -20/40 = -0.5. These values are recorded in the manifest for later
kinematic experiments.

This is a static reference assembly. Tooth contact, interference over
a rotation, load capacity, tolerances and lubrication are not certified.
The backlash parameter reduces the reference tooth thickness of each
individual gear; it is not a measured operating backlash. Do not use
these meshes as validated fabrication drawings.

## Local usage

Run the targeted tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_gears.py -v
```

Export the catalogue without rendering:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/gears.py
```

Export and preview the pair:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/gears.py \
    --only gear_pair --preview gear_pair
```

Generate a custom reference gear:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/gears.py \
    --only spur_gear --teeth 60 --module 0.08 --width 0.45 --preview spur_gear
```

The CLI supports 18–96 teeth, module 0.02–1, pressure angle 20–25 degrees,
width 0.02–5 and bore ratio 0.05–0.75, subject to root and tooth-width
checks. Distances are model units, not assumed to be a particular
physical unit system. Individual gear parameters can be overridden
with --only. Customized filenames reflect their explicit overrides.

Exports (.blend and .glb) reside in assets/mechanics/, manifests in
manifests/mechanics/, and optional PNG images in renders/mechanics/.
The pair remains two distinct objects. Camera, lighting and floor
are added after exporting. Each invocation renders at most one
preview, defaulting to 384 pixels and 16 samples on four CPU threads,
with maximum settings of 512 pixels and 32 samples. The external
timeout bounds the entire run.

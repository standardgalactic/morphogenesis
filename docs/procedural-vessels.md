# Procedural vessels

The vessel generator is independent of Blender. A circular cross section
has radius

```
t = z / height
r = foot*(1-t) + mouth*t + belly*sin(pi*t)^2
    + relief*sin(pi*t)^2*cos(ribs*(angle - 2*pi*turns*t))
```

A positive radial inset forms the cavity. The inner wall starts above the
base, the rim joins both walls, and triangle fans close the underside and
the cavity floor. The boundary is connected, closed and orientable, with
Euler characteristic 2. The cavity is open at the mouth even though
the boundary of the ceramic material is closed.

Wall thickness is measured radially at a fixed height and angle. These are
visual assets, with no claim about structural soundness, printability or
constant normal thickness. The distinct surfaces have the same sampling
at each corresponding elevation. The generator constrains resolution and
twist to avoid undersampled ribs. Topology tests are not a general
self-intersection test.

The named presets in `morphogenesis/geometry/vessels.py` include a
fluted urn, spiral vase, lotus bowl, smooth amphora-shaped vessel
(without handles) and scalloped planter (without drainage holes).
They can be edited or extended with new parameter sets.

Run the lightweight geometry tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_vessels.py -v
```

Export five mesh assets:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/vessels.py
```

This produces individual Blender files and GLB models containing only
the vessel with a simple ceramic material. A manifest records the
parameters, topology and file sizes. The optional studio preview
is rendered in an independent scene after the assets are saved.

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/vessels.py \
    --only spiral_vase --preview spiral_vase --size 384 --samples 16
```

Preview rendering is CPU-only, using four threads, with a maximum size
of 512 pixels square and 16 samples. Denoising is disabled for
compatibility with builds lacking OpenImageDenoise. The default
preview is 256 pixels with four samples. No render occurs without
the preview option.

Generated files appear under assets/vessels, manifests/vessels and
renders/vessels. The existing repository ignore rules keep them
out of commits.

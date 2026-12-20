# Cellular lanterns

A periodic grid of cells is mapped from the parameter plane to a curved
shell. Each cell has a rectangular perimeter and an independently
sampled aperture. The available apertures are hexagons, diamonds,
circles and squares, with 24 vertices per perimeter.

The exterior surface is parameterized by

```
a = 2*pi*(u + turns*v)
r = radius + bulge*sin(pi*v)^2
x = r*cos(a)
y = r*sin(a)
z = height*v
```

Here u wraps around the cylinder and v runs from zero to one. An
angular shear offsets successive rows of cells. The honeycomb preset
uses a half-cell angular displacement per row, measured across the
perforated section. Its hexagonal openings are formed
in a rectangular grid with shear rather than an exact regular hexagonal
tessellation.

Shared perimeter vertices connect adjacent cells and wrap across the
periodic seam. Duplicating the outer sheet with a radial inset and
reversing its winding creates the inner sheet. Each exposed edge is
bridged with a quad, generating the thickness of the aperture walls and
top and bottom rims. The open-ended tube starts with genus one. Each
of H apertures increases the genus by one, giving Euler characteristic
-2H for the closed boundary of the shell material.

The presets are decorative mesh assets and do not model electrical
hardware, structural tolerances, or heat resistance. Thickness is
radial rather than normal to the surface. Manifold and orientation
checks are not a general self-intersection or manufacturability test.

Run the mathematical tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_lanterns.py -v
```

Export the four assets using Blender:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/lanterns.py
```

Each export contains only the shell and material. The manifest lists
parameters, counts, topology and file sizes. Use one named preset for an
optional independent lighting experiment:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/lanterns.py \
    --only honeycomb --preview honeycomb
```

The point light is inside the shell, and a plane receives projected
light. The default image is 384 pixels square with 16 CPU samples and
four threads. Preview resolution is capped at 512 pixels and sample
count at 32. Denoising is disabled for compatibility with Blender
builds lacking OpenImageDenoise. Images may retain visible render noise.

The generated files are written below assets/lanterns, manifests/lanterns
and renders/lanterns. No render is performed unless requested.

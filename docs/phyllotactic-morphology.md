# Phyllotactic morphology

These botanical assets use the golden angle, derived from the golden
ratio phi = (1 + sqrt(5))/2:

```
golden_angle = 2*pi*(1 - 1/phi) = pi*(3-sqrt(5))
theta_i = i*golden_angle mod 2*pi
```

Successive organs advance approximately 137.507764 degrees. For the seed
disk, centers also follow r_i = c*sqrt(i + 1/2). This keeps the
allocated disk area per sample approximately constant and produces
interleaved spiral chains. The sunflower uses a uniform ring of ray
florets around this seed disk.

For the pinecone and succulent, an index-dependent radius, elevation
and organ size create a three-dimensional arrangement. The spherical
bud uses equal-area latitude sampling of a sphere before scaling its
supporting surface to an ellipsoid. It is not equal-area sampling of
the resulting ellipsoid.

Each leaf is a swept volume. Its center follows a curved radial path
and its cross sections taper toward the two closed tips. Seed embryos
and supporting cores use ellipsoids. A material index is retained for
each polygon. All pieces are deterministic and can be regenerated
without Blender.

The exported object contains separate closed mesh components.
Adjacent organs intentionally overlap one another and the supporting
core, as is usual for assembled botanical visual assets. The components
are not Boolean-unioned, and the manifold and signed-volume tests do
not certify an intersection-free or printable solid. With K organs
and one supporting core, the abstract indexed mesh has K+1 components
and Euler characteristic 2(K+1).

Run the geometry tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_phyllotaxis.py -v
```

Export all four named assets:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/phyllotaxis.py
```

Or export and preview one named asset:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/phyllotaxis.py \
    --only jade_rosette --preview jade_rosette
```

Names are jade_rosette, pinecone, sunflower and spherical_bud. The
default preview is 384 pixels square with 16 Cycles CPU samples and
four threads. Resolution is capped at 512 pixels and sample count at
32. Denoising is disabled for compatibility with builds lacking
OpenImageDenoise. Exported assets contain the botanical meshes and
materials only, with no studio camera, plane or lights. The scene for
the optional preview is prepared afterward.

Generated files are written below assets/phyllotaxis, manifests/phyllotaxis
and renders/phyllotaxis. No render is performed unless requested.

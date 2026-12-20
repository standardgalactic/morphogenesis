# Crystalline morphology

Four deterministic mineral-inspired assets explore contrasting crystal
morphologies and materials. A hexagonal prism with alternating
termination heights approximates the pointed appearance of a quartz
crystal. A seeded distribution of prisms on a faceted rock matrix
creates an amethyst-like and a quartz-like cluster. Their base, body and
tip receive different shades and transmission weights.

The stepped specimen consists of square hopper forms. Each outer wall
surrounds a recessed series of horizontal ring terraces and vertical
risers, ending in a closed floor. Colored metallic bands approximate
the appearance of an oxidized bismuth specimen without simulating
thin-film interference.

The dendritic specimen recursively branches a tapered square prism.
Each parent has four children, originating at two positions along the
parent axis. Five initial directions produce 105 components with two
recursive levels. The generator rejects depths greater than four.

Each crystal, branch, terraced form and rock matrix is an individually
closed orientable mesh. Relative placement uses a right-handed
orthonormal frame so rotation preserves signed volume. Components
can overlap intentionally. These tests describe indexed mesh topology
and winding, rather than a consolidated Boolean solid or an exact
mineral growth simulation. These are stylized visual assets and do not
reproduce physical crystallography, optical dispersion, or mineral
chemistry.

Run the geometry tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_crystals.py -v
```

Export all four presets:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/crystals.py
```

The presets are amethyst_cluster, quartz_cluster, bismuth_steps and
silver_dendrite. Exported Blender and GLB files contain faceted meshes
and Principled BSDF materials. The optional studio scene is built
only after the mesh files are saved.

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/crystals.py \
    --only amethyst_cluster --preview amethyst_cluster
```

The preview has a four-thread CPU Cycles budget, with default
384-pixel resolution and 24 samples. Maximum resolution is 512 pixels
square and maximum samples is 32. Denoising is disabled for
compatibility with Blender builds lacking OpenImageDenoise. The
generated assets, manifests, and previews are written under the
respective crystals subdirectories.

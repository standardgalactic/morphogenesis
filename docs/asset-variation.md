# Asset variation

The existing generators expose editable mathematical parameters. The
variation command uses Python's seeded pseudorandom number generator
to sample their parameter spaces within bounded ranges. It does not
invoke a language model, use the network, or require Blender when
creating recipes only.

```sh
python3 experiments/assets/variants.py --family vessel --seed 400 --count 8 --recipes-only
```

Each JSON file in manifests/variants records the named generator,
parameters, seed, and material color. The filename includes a digest of
the recipe, so editing the parameters produces a distinct asset name.
Identical recipes select the same geometry. Blender file bytes can
vary with the Blender version and export implementation.

Export a collection of variants using headless Blender:

```sh
./scripts/blender-run experiments/assets/variants.py \
    --family vessel --generator spiral_vase --seed 400 --count 4 --preview 1
```

The available families are vessel, lantern, botanical and crystal.
The optional generator name chooses a specific preset within the
family. Without it, the script chooses the preset independently for
each consecutive seed. For vessel and lantern assets, the sampled
recipe contains the complete analytic parameters. Botanical recipes
vary the number of organs. Crystal recipes vary crystal count, cluster
seed, branch depth or hopper terrace count. Material color changes
directly for vessels and lanterns and tints the existing palettes
for botanical and mineral models.

An edited recipe can be replayed independently:

```sh
./scripts/blender-run experiments/assets/variants.py \
    --recipe manifests/variants/your-recipe.json --preview 1
```

Use the exact filename printed by the generator, and edit a copy of
the recipe if you want to retain the original. The filename is derived
from its contents when the recipe is executed. Repeating an identical
recipe updates the same generated files.

The command permits at most 16 assets per invocation. No render occurs
unless --preview is supplied, and that option selects one asset by
its one-based batch index. A preview uses four CPU threads and at
most 512 pixels square and 32 samples. Geometry and output sizes are
bounded by the original generators and the variant parameter ranges.
The original limitations of the procedural meshes still apply,
including intentional overlap in botanical and crystal assemblies.
Generated topology reports, .blend and .glb files and optional PNG
previews are stored under manifests/variants, assets/variants and
renders/variants.

This procedure explores existing design families. Novel shape classes
still require defining a new mathematical generator or composing
existing operators. No aesthetic ranking is assumed.

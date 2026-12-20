# Morphogenesis

[Explore the University](https://standardgalactic.github.io/morphogenesis/)

[Constructive Worlds: Procedural Form and the Spatial Organization of Knowledge](docs/philosophy.md)

[Research Roadmap](ROADMAP.md)

Computational geometry and generative spatial systems.

Morphogenesis is an experimental framework for the algorithmic
construction, transformation, validation, and composition of spatial
structures.

The project investigates procedural geometry, topology, architectural
grammars, botanical morphology, kinematic composition, developmental
systems, evolutionary search, and constraint-driven spatial computation.
Its applications include original assets and animated assemblies for
games and cinema, as well as explorable environments for organizing
knowledge. Terrain synthesis, synthetic ecosystems and further physical
models remain research directions.

Mathematical generators are maintained independently of rendering and
export backends. Headless Blender provides an initial environment for
mesh construction, simulation, visualization, and asset production.

## Research capabilities

| Domain | Implemented reference capabilities |
| --- | --- |
| Mathematical geometry | Parametric and implicit surfaces, topology, differential invariants, variational experiments, constructive operators |
| Spatial knowledge | Room and corridor realization, semantic cartography, corpus compilation and an explorable university with seven disciplinary buildings |
| Procedural assets | Vessels, lanterns, wing forms, crystals, phyllotaxis, woven structures and recursive branching |
| [Mechanical systems](docs/compositional-machinery.md) | Involute gears, rotary and reciprocating motion, planetary transmissions, Geneva indexing, orreries and typed machine recipes |
| [Generative exploration](docs/seeded-machinery.md) | Seeded variants, bounded recipe compilation, contact sheets and [morphological selection](docs/morphological-selection.md) |
| Evolutionary morphology | Shared evolutionary engine for [machinery](docs/evolutionary-machinery.md), [botany](docs/evolutionary-botany.md) and [developmental grammars](docs/developmental-morphogenesis.md) |
| [Environmental development](docs/environmental-development.md) | Resource-constrained branching, directional attraction, obstacle admission and spatial competition |

A central objective is generative independence: a recipe should be sufficient
to reconstruct an asset without generating new source code for each variation.
The generators, mathematical validation and evolutionary search can run
locally without Blender or an LLM; Blender is used when exporting or rendering
visual assets.

These are reference experiments, not certified engineering or biological
simulations. See the [research roadmap](ROADMAP.md) for milestones, open
questions and experimental limitations.

## Gallery

Procedurally generated geometry and headless Blender renders.

<table>
  <tr>
    <td align="center">
      <img src="docs/gallery/spiral-vase.png" width="250" alt="Spiral Vase">
      <br>Spiral Vase
    </td>
    <td align="center">
      <img src="docs/gallery/honeycomb.png" width="250" alt="Honeycomb Lantern">
      <br>Honeycomb Lantern
    </td>
    <td align="center">
      <img src="docs/gallery/helical-lantern.png" width="250" alt="Helical Lantern">
      <br>Helical Lantern
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/rosette.png" width="250" alt="Jade Rosette">
      <br>Jade Rosette
    </td>
    <td align="center">
      <img src="docs/gallery/sunflower.png" width="250" alt="Sunflower">
      <br>Sunflower
    </td>
    <td align="center">
      <img src="docs/gallery/pinecone.png" width="250" alt="Pinecone">
      <br>Pinecone
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/amethyst.png" width="250" alt="Amethyst Cluster">
      <br>Amethyst Cluster
    </td>
    <td align="center">
      <img src="docs/gallery/quartz.png" width="250" alt="Quartz Cluster">
      <br>Quartz Cluster
    </td>
    <td align="center">
      <img src="docs/gallery/bismuth.png" width="250" alt="Bismuth Terraces">
      <br>Bismuth Terraces
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/dendrite.png" width="250" alt="Silver Dendrite">
      <br>Silver Dendrite
    </td>
    <td align="center">
      <img src="docs/gallery/bud.png" width="250" alt="Spherical Bud">
      <br>Spherical Bud
    </td>
    <td align="center">
      <img src="docs/gallery/library.png" width="250" alt="Procedural Library">
      <br>Procedural Library
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/coral.png" width="250" alt="Antler Coral">
      <br>Antler Coral
    </td>
    <td align="center">
      <img src="docs/gallery/filigree.png" width="250" alt="Gilded Filigree">
      <br>Gilded Filigree
    </td>
    <td align="center">
      <img src="docs/gallery/gyroid.png" width="250" alt="Gyroid Orb">
      <br>Gyroid Orb
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/gyroid-variant.png" width="250" alt="Gyroid Variation">
      <br>Gyroid Variation
    </td>
    <td align="center">
      <img src="docs/gallery/braided-ring.png" width="250" alt="Braided Ring">
      <br>Braided Ring
    </td>
    <td align="center">
      <img src="docs/gallery/woven-shell.png" width="250" alt="Woven Shell">
      <br>Woven Shell
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/gear-pair.png" width="250" alt="Involute Gears">
      <br>Involute Gears
    </td>
    <td align="center">
      <img src="docs/gallery/spur-gear.png" width="250" alt="Spur Gear">
      <br>Spur Gear
    </td>
    <td align="center">
      <img src="docs/gallery/coupled-train.png" width="250" alt="Kinematic Train">
      <br>Kinematic Train
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="docs/gallery/bench-transmission.png" width="250" alt="Bench Transmission">
      <br>Bench Transmission
    </td>
    <td align="center">
      <img src="docs/gallery/bench-train.png" width="250" alt="Mechanical Assembly">
      <br>Mechanical Assembly
    </td>
    <td align="center">
      <img src="docs/gallery/exploded-transmission.png" width="250" alt="Exploded Transmission">
      <br>Exploded Transmission
    </td>
  </tr>
</table>

## Requirements

- Python 3.10 or later
- Blender
- Bash
- GNU Make

## Experiments

    make diagnostics
    make test
    make torus

### Local procedural exploration

Compile a typed machine recipe without starting Blender:

```bash
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.compile_machine \
    configurations/mechanics/kinetic_workshop.json
```

Run a short evolutionary botanical experiment:

```bash
time timeout -k 2s 30s python3 -m morphogenesis.botanical.evolution \
    --seed 82 --population 4 --generations 3 --offspring 3
```

Compare one developmental genotype across five environments:

```bash
time timeout -k 1s 5s python3 experiments/developmental/environment_catalogue.py
```

Render a single environmentally conditioned asset:

```bash
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/developmental.py \
    configurations/developmental/floral_tree.json \
    --environment configurations/developmental/environments/canopy.json \
    --preview --size 384 --samples 16
```

The experiment-specific documentation describes seed, output location,
limits, and repeat-run behavior. Longer experiments should first be
benchmarked at small scale, with progress and resource bounds.

## Principles

Generative procedures take precedence over generated artifacts.
Geometric constructions should be reproducible, parameterized,
composable, and amenable to mathematical validation.

## Author

Flyxion

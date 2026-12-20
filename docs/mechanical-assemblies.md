# Mechanical Assemblies

A reference bench transmission extends the animated gear train with
separate mechanical components and a stationary supporting bedplate.
The assembly representation records stable part identities, local
geometry, axial position, radial interfaces, and rotor association.

| Component | Geometry | Kinematic status |
| --- | --- | --- |
| Bedplate | Chamfer-corner polygonal extrusion | Fixed |
| Bearing housing | Annular cylinder | Fixed |
| Shaft | Capped cylinder | Rotating |
| Spacer | Annular cylinder | Rotating |
| Spur gear | Extruded involute profile with through-bore | Rotating |
| Retaining collar | Annular cylinder | Rotating |

Each rotor has five distinct parts and shares the common bedplate.
The two-gear examples therefore contain eleven mesh objects, and the
three-gear example contains sixteen. The gear, shaft, spacer and collar
share the rotor's angular velocity. Only the gear has an initial tooth
phase; circular hardware begins at zero material phase. The housing
and plate remain stationary.

## Reference placement

The shaft radius is 93 percent of the gear bore radius. The housing
bore exceeds the shaft radius by 0.018 model units, and the spacer and
collar share the gear bore. The outer radii of the annular hardware
are required to fit below the gear root radius. These values are
illustrative geometric proportions, not tolerances for actual bearing
fits.

The top of the plate lies at z=-1.0. A housing starts on that plate
and ends at z=-0.4. The shaft begins at z=-0.94, leaving clearance from
the bedplate, and extends to z=0.5. The spacer runs from z=-0.38 to
z=-0.18, the gear from z=-0.18 to z=0.18, and the collar from z=0.18
to z=0.32. Adjacent annular faces can touch at their intended interfaces.
No modeled key, set screw, circlip, fastener thread, rolling element,
or physical load transfer is implied by the ideal shared rotor.

The default assembled models reuse the rational speed ratios,
full-orientation cycles and sampled interference checks from the
kinematics experiment. The manifest records the gear-pair checks as
well as the nominal shaft/bore and axial clearances. Individual
part boundaries are checked independently, not Boolean-unioned.
The tests verify mesh winding, connectedness and Euler characteristics,
the declared axial relationships and the inherited rotor motion.
They are not general mesh collision detection or fabrication approval.

## Exploded representation

The exploded transmission preserves individual parts and their
assembled positions in the manifest, while applying display offsets
to improve inspection. Shafts move sideways by a radius-dependent
distance, and the annular components separate vertically. This is a
static explanatory arrangement, not a physically constrained assembly
or disassembly animation.

## Local usage

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_mechanical_assembly.py -v
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/assembly.py
```

The catalogue contains bench_transmission (two gears), bench_train
(three gears), and exploded_transmission (two gears, static).

Preview one assembled model:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/assembly.py \
    --only bench_transmission --preview bench_transmission
```

Preview the exploded model:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/assembly.py \
    --only exploded_transmission --preview exploded_transmission
```

Custom tooth counts require --only and the same number of gears as
the selected preset. The original gear bounds and animation frame
budget still apply. For example:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/assembly.py \
    --only bench_train --teeth 24 48 36
```

Assets are written to assets/mechanics/, manifests to
manifests/mechanics/ and optional previews to renders/mechanics/.
GLB validation ensures that each part remains a distinct mesh and
each rotating part belongs to a synchronized animation clip; the
static exploded model must have no clips. The static bedplate and
housings have no rotary animation channels. No camera or floor is
included in the exports. Animation data is generated without
rendering the entire timeline. Preview bounds remain 128–512 pixels
and 1–32 samples, with a single four-thread CPU render per invocation.

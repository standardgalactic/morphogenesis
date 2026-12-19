# Photometric Composition

Photometric composition generates photographic representations
of semantically realized architectural environments.

The mathematical scene remains independent of the rendering backend.

A photometric plan derives camera placements and luminaire grids
from realized architectural dimensions.

The Blender backend consumes the existing architectural triangles,
furnishing geometry, material colors and world-space signage.

## Materials

Procedural materials include plaster, stone, wood, paper, book
covers, sign enamel and illuminated diffusers.

Wood and stone use noise-derived material variations without
external image textures.

## Execution

Scene preparation does not perform rendering by default.

A single preview is generated only when the explicit --render
argument is supplied.

Rendering is bounded by resolution, sample and thread limits,
and should be executed with an external timeout.

The initial backend uses CPU Cycles without denoising for
compatibility with distribution-packaged Blender installations.

## Invariants

Photometric composition preserves semantic identity, architectural
geometry, furnishing placement and the original navigation system.

The lighting configuration is deterministic and subject to a
maximum luminaire count.

## Limitations

Light intensities are provisional rendering heuristics rather
than calibrated architectural illumination measurements.

Camera clearance is verified, but arbitrary subject visibility
is not guaranteed.

Generated Blender projects, PNG previews and photometric manifests
are excluded from version control.

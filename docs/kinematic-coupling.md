# Kinematic Coupling

External spur gears are connected by ideal kinematic constraints. This
experiment reuses the reference involute gear geometry, adding a pure
Python model of rotation and a headless Blender animation exporter.

## Equations and phases

For adjacent gears on fixed, parallel axes with compatible module m and
pressure angle, their center separation is m(N1+N2)/2. The signed angular
velocity relation is omega2 = -omega1 N1/N2. Along a straight train, the
ratio to the driver is therefore the product of the adjacent signed
ratios. The implementation stores these ratios as exact fractions.

Each rotor has a center, initial phase and rational speed ratio.
At an arbitrary number of driver turns t, its angle is its initial phase
plus 2 pi times its ratio times t. For adjacent gears, the signed tooth
coordinates measured along the common centerline must sum to a half
tooth period, modulo a whole period. The initial phases are propagated
through the train, rather than all set to zero.

For an indefinitely repeating *material* orientation, the driver must
complete the least common multiple of all reduced ratio denominators.
This full-rotation period can exceed the shorter visual tooth period.
Repeated tooth silhouettes alone do not guarantee a full orientation
cycle for gear markings or asymmetric attachments.

| Preset | Teeth | Ratios | Driver turns per cycle | Seconds at default rate |
| --- | --- | --- | ---: | ---: |
| coupled_pair | 20, 40 | 1, -1/2 | 2 | 2 |
| coupled_train | 20, 30, 40 | 1, -2/3, 1/2 | 6 | 6 |

Default playback uses 24 frames per driver revolution and 24 FPS.
The endpoint is included in the stored clip to represent the exact
return orientation. Frames in the Blender scene are numbered from 1.
A clip of 24 intervals has 25 keys and lasts one second, not 25/24 s.

## Interference diagnostics

For each adjacent pair, the program samples one tooth-pitch interval
and tests for strict crossings between polygonal outer boundaries.
Positive crossings are reported as warnings and stored in the manifest.
The reference gear contours are star-shaped and their centers lie
outside the neighboring contour for the supported dimensions.

This test does not address tangencies, coincident edges, the minimum
clearance, or contact between consecutive sampled poses. It is not a
contact, friction, torque, force, or stress simulation. The kinematics
are prescribed analytically rather than emerging from physical forces.

## Export and playback

Run tests first:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_kinematics.py -v
```

Export both default animations, with no rendering:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/kinematics.py
```

Preview one frame of the three-gear train:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/kinematics.py \
    --only coupled_train --preview coupled_train
```

A customized train:

```sh
time timeout -k 2s 45s ./scripts/blender-run experiments/mechanics/kinematics.py \
    --only coupled_train --teeth 24 48 36 --preview coupled_train
```

Output locations are assets/mechanics/, manifests/mechanics/ and
renders/mechanics/. The Blender files contain individual gear objects
with linear rotary keyframes. Open a .blend file in Blender and play
the timeline. The GLB contains one synchronized animation clip, with
a separate rotation channel for each rotor. The exporter validates
the clip duration and targeted rotation tracks. Where a Blender
exporter creates independent disjoint rotor clips, these can be
merged in the GLB JSON metadata without changing the binary buffers.
The fallback rejects non-rotation channels and duplicate targets.

No full movie is rendered automatically. A PNG preview shows only
the first frame. Animation data is inexpensive relative to rendering
every frame, and full video rendering should be a separate,
explicitly budgeted experiment.

The program rejects any predicted clip longer than 241 keys.
Frames per driver turn and FPS are independently configurable within
12–60. Angular changes greater than 90 degrees between sampled keys
are rejected. Interference samples per mesh range from 8 to 96.
Custom tooth counts and animation settings appear in output suffixes.

No claim is made that these geometric approximations are
fabrication-ready gears or physically validated machinery.

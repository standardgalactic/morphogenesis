# Ornamental Orrery

The orrery is a procedural astronomical ornament with a dark circular
plinth, brass orbital tracks, concentric rotating carriers, three
planetary bodies and a satellite. It is a kinematic model rather than a
simulation of gravitational dynamics or an astronomically scaled Solar
System.

## Rational periodicity

Let t count revolutions of an abstract driver. The angular coordinate
of each carrier is its initial phase plus 2 pi times its ratio times t.

| Carrier | Revolutions per driver turn |
| --- | ---: |
| Inner | 3/2 |
| Middle | 1 |
| Outer | 1/2 |
| Satellite (absolute direction from middle) | 7/2 |
| Satellite (relative to middle carrier orientation) | 5/2 |

The satellite center is the sum of the middle planet's position and a
circular displacement of radius 0.53 times the global scale. The least
common denominator of the absolute ratios is two, so the entire
configuration repeats after two driver turns. Reversal negates all
angular velocities without changing the starting geometry.

## Generation

Run from the repository root:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/orrery.py --preview
```

The default animation has 121 sampled poses, 60 intervals per driver
turn, and a duration of five seconds at 24 fps. The Blender file and
animated GLB are in assets/mechanics; the JSON report is in
manifests/mechanics. The optional still is in renders/mechanics.

The scale is bounded between 0.5 and 2; the frame rate between 12 and
60; the number of frame intervals per driver turn between 24 and 120.
The key budget is 241. Preview size is bounded between 128 and 512,
and preview samples between 1 and 32. Nondefault motion settings
receive distinct output names.

## Verification and limitations

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_orrery.py -v
```

The regression tests cover orbital distances, sampled separation
between planetary and satellite bodies, rational velocities, full-cycle
closure, consistent component winding, closed orientable manifold
topology and bounded input rejection. The exporter also checks Blender
evaluated key poses, measures midpoint radius residuals, and validates
that the GLB contains one synchronized clip with all 16 required motion
channels and 22 meshes.

On a Blender 4.3.2 reference run the default planet and satellite key
radius residuals were about 1.2e-7 and 1.6e-7 respectively. Between keys,
linear position interpolation approximates circular arcs with chords;
the largest measured midpoint residuals were 0.00401 and 0.00888
respectively in model units. Denser key sampling reduces this error
without changing the analytical orbit model.

The component topology tests do not certify a collision-free rigid
assembly. Carrier joints and other contacts are ornamental; the
sun and its support, for example, intentionally intersect. No
transmission gears, physical drive train, loads or gravity are
modeled. The asset is suitable as a stylized animation prototype, not
a manufacturing design.

The reference default preview (384 pixels, 16 samples) finished in
4.661 seconds wall-clock time, including Blender startup. A reversed
scale-0.75 model without rendering finished in 2.215 seconds. These
are reference measurements, not guaranteed runtimes.

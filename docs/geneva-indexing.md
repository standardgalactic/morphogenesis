# Geneva indexing

This is the first reference experiment in M6, Mechanical Time. It
converts continuous driver rotation into periodic, discrete output
steps separated by dwell intervals. The plan is an ideal external
Geneva indexer, with a slotted output wheel and a driver pin.
The drive disk is below the wheel plane; the pin extends into the
slots. A bedplate, supporting bearings and decorative shaft caps
complete the reference assembly.

## Engagement geometry

Let n be the number of slots, a the center distance, and
alpha = pi/n. Set the driver pin orbit radius r = a sin(alpha) and
the outer wheel radius R = a cos(alpha). The pin enters and leaves
a radial slot during the driver angle interval [-beta,beta], with
beta = pi/2-alpha. Here the driver center is the origin and the
wheel center is at (a,0). The pin follows (r cos(theta),r sin(theta)).

During engagement define

    delta(theta) = atan2(r sin(theta), a-r cos(theta)).

For the kth driver revolution, the wheel orientation is

    phi = pi + alpha - k(2 alpha) - A(theta)

where A is zero before engagement, delta + alpha during engagement,
and 2 alpha after engagement. Outside this interval the wheel is
prescribed to remain stationary. During engagement its angular
velocity relative to the driver's is

    dphi/dtheta = -(a r cos(theta)-r^2) /
                  (a^2-2 a r cos(theta)+r^2).

The derivative vanishes at engagement entry and exit. Each driver
turn gives an output index of -2 pi/n, and the complete material cycle
requires n driver revolutions. The ideal dwell fraction is 1/2+1/n.

The default four-slot mechanism indexes by 90 degrees, with 75 percent
dwell per driver revolution; the six-slot variant indexes by 60 degrees
with two-thirds dwell.

## Construction and animation

The index wheel is an extrusion of a concave polygon with parallel
radial slots and rounded inner ends. The slot half-width is 0.05a,
the driver pin radius 0.035a. The nominal lateral gap on each side
of a centered pin is therefore 0.015a. Supported geometries are
4–6 slots and center distances 0.8–4 model units. Regressions verify
the slot polygon, component topology, active-slot alignment, endpoint
velocity, indexing and periodicity.

The default clip has 145 keys, 144 intervals and runs for six seconds
at 24 FPS. Five transform channels form a synchronized GLB animation.
The six-slot default clip has 217 keys and lasts nine seconds.
The budget is at most 241 keys including the endpoint. Frames per
driver turn are bounded at 24–60 and FPS at 12–60. The preview, if
requested, is a single frame at mid-engagement.

A representative Blender 4.3.2 export gave a key angular residual
near 9.35e-8 radians and engaged key lateral residual near 1.30e-7
model units. Linear interpolation between keys is approximate:
sampled midpoint errors were about 0.0192 radians and 0.0103 model
units respectively. Increasing key density within the frame budget
can improve the interpolation. The dwell law itself is exact in
the analytic model, not necessarily across a key interval straddling
an engagement endpoint.

The slot geometry is illustrative. This does not implement a mating
locking disk or a lock-and-release contact solver; dwell is imposed
kinematically. Entry/exit finite-pin clearance, continuous mesh
intersections, force transmission and fabrication suitability are
not certified. The wheel cap and supports are decorative components.

## Local usage

Requires the synchronized transform clip helper from the preceding
reciprocation experiment.

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_geneva.py -v
time timeout -k 2s 25s ./scripts/blender-run experiments/mechanics/geneva.py
```

Export and render one preview:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/geneva.py \
    --preview --size 384 --samples 16
```

Generate six slots:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/geneva.py \
    --slots 6 --preview
```

Refine the default four-slot animation to 241 keys:

```sh
time timeout -k 2s 25s ./scripts/blender-run experiments/mechanics/geneva.py \
    --frames-per-turn 60
```

Output is placed in assets/mechanics/, manifests/mechanics/ and
renders/mechanics/. Custom settings appear in filenames. Preview size
is bounded at 128–512 pixels and samples at 1–32. Complete video
rendering is not performed.

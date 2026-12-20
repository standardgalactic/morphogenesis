# Epicyclic motion

The M5 reference experiment introduces a fixed internal ring, driven
sun, equally spaced planet gears and a revolving carrier. The carrier
is constructed from a hub, radial arms and planet pins. These are
illustrative rigid components, not bearing or shaft engineering
specifications. In the default assembly there are twelve distinct
mesh objects.

## Tooth-count compatibility

Let S, P and R denote the sun, planet and internal ring tooth counts.
With equal module m, the pitch radii are mS/2, mP/2 and mR/2. The planet
center radius is the sum of the sun and planet pitch radii, so

    R = S + 2P.

For k equally spaced planets, the tooth-phase placement condition is

    (S + R) mod k = 0.

Additionally, adjacent planet outside circles must not touch or cross.
This is a sufficient nominal spacing test for the planet envelopes,
not a complete interference or assembly feasibility analysis.

The default S=P=24, R=72, k=3 and m=0.10 give an orbital radius of 2.4
model units. Four equally spaced planets are also admissible for these
counts. The budget allows 2–4 planets and external gears satisfying the
existing Gear constraints; the internal ring is limited to 96 teeth.

## Kinematics

For sun, ring and carrier angular velocities ws, wr and wc, the
relative-speed relation in the revolving carrier reference frame is

    S(ws-wc) + R(wr-wc) = 0.

The external sun/planet mesh also gives

    S(ws-wc) + P(wp-wc) = 0.

With the ring fixed and unit sun velocity, the carrier and planet
ratios are therefore

    wc = S/(S+R)
    wp = wc - S(1-wc)/P.

The default ratios are 1/4 and -1/2, relative to the stationary frame.
In the time taken by the sun to rotate four times, the carrier makes
one complete orbit and each planet rotates twice in the opposite
direction. All material orientations return, not merely repeated tooth
silhouettes. Exact fractions establish the required full material cycle.

For a planet at azimuth phi, the external tooth phase is checked using
S(phi-alpha_s) + P(phi+pi-alpha_p) = pi modulo 2pi, where alpha denotes
the material angle of a gear. The internal phase constraint is
R(phi-alpha_r) - P(phi-alpha_p) = pi modulo 2pi. Both are checked at
every generated key. Equal spacing is admitted only when compatible
with the two relations.

## Inward teeth and the reference geometry

The internal ring has a polygonal involute inner boundary, with
inward addendum and outward dedendum, and a thick circular exterior
rim. The angular half-thickness is

    h(r) = t_p/(2r_p) + inv(r) - inv(r_p)

where inv(r)=sqrt((r/r_b)^2-1)-atan(sqrt((r/r_b)^2-1)), r_b is the
base radius, r_p the pitch radius, and t_p is the reference circular
tooth thickness. Unlike an external tooth, the half-thickness
increases toward the outward root. Tips and root spaces are sampled
polygonal approximations; no cutter-generated fillet or tooth contact
solver is implied. The sun and planets reuse the existing external
gear generator. The ring mesh is a closed annular boundary.

Individual component topology, winding, count compatibility, phase,
and sampled orbital distances are validated. This is not a general
solid-intersection check, a continuous tooth contact analysis, or a
verified mechanical design. No torque, bearing loads, wear or running
clearance simulation is performed.

## Animation budget

The default clip contains 96 intervals, 97 keys at 24 fps, lasts four
seconds and has seventeen synchronized transform channels. The four-
planet reference has 22 channels. The ring has no animation channel.
The exporter rejects full cycles requiring over 241 keys rather than
silently truncating the cycle. Frames per sun turn are limited to
12–60, and FPS to 12–60.

The exported positions are exact analytic orbital samples, but a planet
center follows an interpolated chord between adjacent keys. Sampled
midpoint orbit error is reported separately. In a reference Blender
4.3.2 export, key orbit error was about 9.54e-8 and midpoint error
1.285e-3 model units. The maximum analytic tooth phase residual at keys
was about 1.24e-13 radians. No exact contact between keyframes is implied.

## Local usage

Requires the shared synchronized clip helper introduced by the earlier
reciprocal-motion and eccentric-cam experiments.

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_epicyclic.py -v
time timeout -k 2s 25s ./scripts/blender-run experiments/mechanics/epicyclic.py
```

Create one still preview of the three-planet assembly:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/epicyclic.py \
    --preview --size 384 --samples 16
```

Generate the compatible four-planet variation:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/epicyclic.py \
    --planets 4 --preview
```

The output locations are assets/mechanics/, manifests/mechanics/
and renders/mechanics/. Custom inputs appear in output names.
Only a single still may be rendered by each invocation, at 128–512
pixels and 1–32 samples. Full movie rendering remains opt-in work
outside this experiment.

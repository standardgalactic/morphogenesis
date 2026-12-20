# Eccentric cams

This experiment completes the initial reference demonstrations for the
reciprocal-motion milestone. Unlike the slider-crank, where a rigid
connecting rod constrains the slider, a cam prescribes displacement
through the geometric envelope of a moving profile. The reference
profile is a circle mounted eccentrically on a fixed axis.

## Analytic contact

Let R be the cam radius, e its eccentricity and rho the follower roller
radius. The center of the cam disk moves along
(e cos(theta), e sin(theta)), while its material body rotates about
the origin.

The center of the follower is constrained to the positive Y axis.
On the upper contact branch, the center distance is R + rho. Thus
the translating follower coordinate is

    y(theta) = e sin(theta) + sqrt((R+rho)^2 - e^2 cos^2(theta)).

The travel interval is [R+rho-e, R+rho+e], and stroke is 2e.
The contact point lies on the line joining the two circular centers.
Its distance to the cam center is R and to the follower center rho.
The derivative with respect to crank angle is

    dy/dtheta = e cos(theta)
                + e^2 cos(theta) sin(theta)
                  / sqrt((R+rho)^2 - e^2 cos^2(theta)).

These identities supply independent regression tests. A disk of
radius 0.85, eccentricity 0.25 and roller radius 0.24 gives a stroke
of 0.5 model units.

The implementation accepts cam radius 0.35–2 model units,
eccentricity/radius 0.10–0.45 and roller/radius 0.20–0.40. These are
conservative reference-asset bounds and not general physical limits.

## Geometry, animation and limitations

The ten separate parts include the eccentric disk, bearing, shaft cap,
roller, roller pin, translating stem and a supported guide assembly.
The disk vertices are translated relative to its local origin, so
rotation about the origin produces genuine eccentric motion. The
roller and stem share the analytically prescribed translation.

The roller's material spin is deliberately not modeled; its circular
contact envelope is sufficient for the prescribed displacement. No
spring, gravity, contact forces, friction, load or tribology are
simulated. Positive contact is imposed by the kinematic model, not
established by a physical force analysis. The circular mesh profiles
are polygonal approximations, and the contact residual refers to the
ideal circles, not a collision test of those polygons.

The default clip contains 61 keys, 60 intervals, 30 FPS and two seconds
of motion. Four required transform channels are checked in a single
synchronized GLB clip. The analytic and Blender implementations are
tested at keys and sampled midpoints. At the default settings, a
representative Blender 4.3.2 run gave a key contact residual of
approximately 6.6e-8 model units, maximum sampled midpoint gap of
2.64e-4, and maximum sampled midpoint penetration of 4.20e-4.
Higher key density reduces these interpolation errors.

The geometry is intended for procedural digital assets, not machinery
fabrication or mechanical certification. More complex noncircular cams,
dwell intervals, pressure-angle analysis and constrained force models
are future experiments.

## Local usage

This experiment reuses the preceding reciprocal-motion animation helper.

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_cams.py -v
time timeout -k 2s 25s ./scripts/blender-run experiments/mechanics/cams.py
```

To render one preview:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/cams.py \
    --preview --size 384 --samples 16
```

To increase the stroke and animation key density:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/cams.py \
    --eccentricity .35 --frames-per-turn 120 --preview
```

The animation is bounded to 24–120 intervals and the optional image
to 128–512 pixels and 1–32 samples. Output resides in assets/mechanics/,
manifests/mechanics/ and renders/mechanics/. Full video rendering is
not performed.

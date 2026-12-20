# Reciprocal motion

The first M4 experiment introduces a planar inline slider-crank, an ideal
mechanism in which a continuously rotating input drives a translating
output. The reference model has ten separately constructed components:
a bedplate, main bearing, crankwheel, crank pin, connecting rod, slider,
slider pin, guide bed and two guide rails.

## Analytic construction

For crank radius r, connecting-rod length L and crank angle theta, the
crank pin is located at (r cos(theta), r sin(theta)). The slider lies
on the positive X axis. The rod constraint is

    (x - r cos(theta))^2 + (r sin(theta))^2 = L^2

On the positive square-root assembly branch,

    x(theta) = r cos(theta) + sqrt(L^2 - r^2 sin^2(theta)).

The stroke is 2r and the travel interval is [L-r, L+r]. The rod angle
is atan2(-r sin(theta), sqrt(L^2-r^2 sin^2(theta))). The derivative of
slider position with respect to crank angle is

    dx/dtheta = -r sin(theta)
                - r^2 sin(theta) cos(theta) / sqrt(L^2-r^2 sin^2(theta)).

At both dead centers the output velocity vanishes. This is a valid
pose for prescribed crank rotation; it is not generally invertible
as a slider-driven mechanism at those points. No force transmission
or dynamics are implied by the kinematic equations.

The reference asset limits the crank radius to 0.25–2 model units and
the rod-to-radius ratio to 2.8–6, rather than treating every analytically
possible linkage as a supported geometric assembly. The default radius
is 0.8 and rod length is 2.4, giving a stroke of 1.6 model units.
The guide bed spans the moving slider envelope and the rails leave
nominal lateral clearance. The individual component meshes are closed;
overlapping pin interfaces are intentional illustrative joints.

## Animation and validation

The default one-turn clip has 60 intervals, 61 keys, 30 fps and a
duration of two seconds. The wheel rotates, the crank pin translates,
the rod translates and rotates, and the slider and its pin translate
together. The five supporting and guide components remain fixed.
Six required transform channels are validated in the GLB container;
independent disjoint clips are combined into a single synchronized clip.

At each key the analytic rod endpoints coincide with the prescribed
joint centers. Linear interpolation between stored poses is an
approximation: its maximum sampled midpoint residual is reported
separately instead of asserting continuous exact linkage closure.
The default sampling produced an analytic key residual of about
4.6e-16 model units, a Blender key residual of about 1.3e-7,
and a sampled midpoint residual of about 3.64e-4. Refining the
sampling reduces this interpolation error. The Blender source
animation is validated at each key and sampled midpoint; the GLB
check establishes track coverage and duration, not continuous
post-import contact.

This is a visual and analytic rigid-part mechanism, not a manufacturing
drawing or a stress, bearing, friction or interference simulation.
The companion [eccentric cam experiment](eccentric-cams.md) develops the cam/follower half of milestone M4.

## Local usage

Targeted tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_reciprocation.py -v
```

Export one animation with no rendering:

```sh
time timeout -k 2s 25s ./scripts/blender-run experiments/mechanics/reciprocation.py
```

Export and render one inexpensive preview at one eighth of a turn:

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/mechanics/reciprocation.py \
    --preview --size 384 --samples 16
```

A smaller crank with a longer relative connecting rod:

```sh
time timeout -k 2s 25s ./scripts/blender-run experiments/mechanics/reciprocation.py \
    --radius .6 --rod-length 2.4 --frames-per-turn 90
```

Each invocation exports one model. Animation intervals are bounded at
24–120, FPS at 12–60 and optional stills at 128–512 pixels and 1–32
samples. The full timeline is never rendered automatically. Output
files reside in assets/mechanics/, manifests/mechanics/ and
renders/mechanics/. Custom inputs are reflected in filenames.

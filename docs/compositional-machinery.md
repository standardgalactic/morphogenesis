# Compositional Machinery

A mechanism recipe declares a directed network of independently reusable
kinematic modules. It separates the mathematical model, compilation of a
portable mesh-and-motion package, and the optional Blender adapter.
Neither compilation nor the analytical tests import Blender. Other
renderers can consume the package directly.

## Recipe

The version-1 JSON format accepts a name, FPS (12–60), frames per driver
turn (24–120), and one to twelve stations. The root signal is named
`drive`, and measures unwrapped driver revolutions. Each station has an
id, kind, source id, and optional object of constructor parameters.
Declaration order is not significant for dependencies. The compiler
topologically orders the graph, rejecting cycles and missing sources.

| Kind | Parameters (optional) | Output |
| --- | --- | --- |
| ratio | ratio (rational string, e.g. "2/3") | Ideal angular ratio; no geometry |
| gear_train | teeth (array of 2–3 counts) | Last rotor's unwrapped turns |
| planetary | sun, planet, planets, module, width | Carrier turns |
| geneva | slots, center_distance | Intermittent wheel turns |
| slider_crank | radius, rod_length | Slider position in model units |
| eccentric_cam | radius, eccentricity, roller_radius | Follower position in model units |
| orrery | scale, reverse | Terminal display, no signal |

Rotation outputs measure displacement from their initial angular
orientation, not the absolute material phase of the mesh. Linear
outputs represent local absolute displacement along their respective
axes. Linear and terminal stations cannot supply a rotational input.
Branches are allowed, but each station has only one source. New kinds
can be registered in the Python adapter table; recipes contain no
executable code and cannot import arbitrary modules.

A Geneva module evaluates its nonlinear indexing function of its
actual input, not merely the average gear ratio. A crank driven by its
wheel therefore remains at rest during dwell intervals and changes
position as indexing progresses.

## Running the compiler

From the repository root:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.mechanics.compile_machine \
    configurations/mechanics/kinetic_workshop.json --plan

time timeout -k 1s 5s python3 -m morphogenesis.mechanics.compile_machine \
    configurations/mechanics/kinetic_workshop.json
```

The first invocation predicts the period and key budget without building
meshes. The second generates the package at
`manifests/mechanics/kinetic_workshop.machine.json`. The optional
`--output` path lets users retain different packages.

For a different machine, copy the recipe to another JSON file, change
its name and station definitions, and run the same commands. No new
Python or Blender scripting is required for variations using the
registered components.

The compiler uses exact rational average windings to find a conservative
common material period. Every input and internal rotor must complete
integer turns over that period. Nonlinear Geneva motion has a rational
net advance over each integer input cycle; the compiler evaluates the
actual nonlinear trajectory at each sample. It rejects plans requiring
more than 241 keys, samples containing rotation jumps over 90 degrees,
and packages exceeding 120 parts or 100,000 vertices or faces.
Every generated component must have a closed, connected, orientable
manifold boundary. Material-pose closure is also verified.

## Package

The JSON contains a plan, station data (input and output samples,
rational windings, and bounds), and named mesh components. Each component
has local vertices, polygon indices, a material finish key, track names,
and poses `[x,y,z,angle]`. Positions use model units and angle uses
unwrapped radians around the Z axis. Static components have one pose;
moving components have one pose per key at uniform frame spacing.
The first pose is time zero. Mesh data and animation are not Blender
objects. The package may be archived or processed using the Python
standard library.

The compiler places demonstration modules in a two-column grid with
disjoint conservative XY envelopes for the sampled linear interpolation
and aligns their lower bounds with z=0. It is an arrangement of mechanism
stations connected by logical motion signals, not a physically assembled
transmission between the stations. The layout does not establish that
each individual mechanism is collision-free or physically manufacturable.

## Rendering

```sh
time timeout -k 2s 30s ./scripts/blender-run \
    experiments/mechanics/composed_machine.py \
    manifests/mechanics/kinetic_workshop.machine.json \
    --preview --size 512 --samples 16
```

The renderer reads the generated local package without importing the
kinematic model implementations. It constructs Blender objects, checks
every evaluated key pose, and exports one synchronized GLB clip and a
native Blender file. The preview is one still (not a full animation
render). The exporter also writes a separate validation manifest.
Common Blender preview and export utilities are factored out of
individual experiments; their previous CLI entry points are preserved.

The reference workshop has six geometry-producing stations, 73 meshes,
30,562 vertices, 28,834 faces, 193 keys and a duration of eight seconds.
The compiled package occupied approximately 2.63 MB. The GLB contains
56 required motion channels and is approximately 2.42 MB. The reference
run's Blender key residual was 3.8e-6; sampled midpoint residuals from
linear interpolation were 0.01873 model units in translation and
0.01142 radians in orientation. These are measurements, not continuous
error bounds.

Seven new regression tests validate graph semantics, periodicity and
nonlinear propagation, rejection of invalid graphs and oversized plans,
disjoint station envelopes, package consistency and deterministic
compilation. In a reference environment with Blender 4.3.2 the compiler
took under one second and the complete Blender export and preview took
about seven seconds wall-clock.

## Scope

This version defines prescribed kinematic signals and reusable geometry
rather than a mechanical constraint solver. It does not model shaft
routing, simultaneous constraints, torque, contact forces, collisions
between moving parts within a station, or actual transmission efficiency.
The next layer can replace logical source links with explicit shaft
and coupling geometry, and add physical feasibility tests independently
of the recipe and animation compiler.

For autonomous local exploration of the existing component families,
see [Seeded Machinery](seeded-machinery.md).

# Research Roadmap

Morphogenesis is a laboratory for reproducible geometric construction, procedural asset generation, structural analysis and the evolution of constructed forms. Headless Blender serves as the principal export and rendering backend, while mathematical and combinatorial operations should remain independently testable whenever practical.

The goal is not to maximize the number of generated assets. It is to develop a small, extensible repertoire of generative operations, constraints and composition rules from which increasingly diverse objects and environments can be constructed.

This is a living research agenda, not a release schedule. The order is provisional, and a completed milestone should have a demonstrable experiment rather than merely a new module.

## Current foundations

The project has developed parametric surfaces, discrete topology and differential geometry, variational experiments, extrusion, revolution, sweeping, lofting, shell construction, room and corridor assembly, graph realization, routing, boundary consolidation, navigability, semantic manifests, corpus integration, interactive library exploration, photometric rendering and several families of procedural assets.

The recent asset work includes vessels, lanterns, wings, botanical arrangements, crystals, implicit surfaces, woven strands and recursive branching. These provide a vocabulary for subsequent composition. In particular, a closed mesh boundary does not by itself guarantee an intersection-free solid, a mechanically valid component, or a physically accurate simulation.

## Active research track: procedural machinery

The first objective is a family of original, animated mechanical assemblies built from parameterized parts and explicit kinematic relationships. Start with geometry and analytically prescribed motion, then add increasingly sophisticated constraints. Do not mistake animated motion for a verified engineering design.

| Milestone | Capability | Demonstration | Acceptance criterion |
| --- | --- | --- | --- |
| M1. Toothed Geometry | Involute spur gears, axial bores, tooth counts, module, pressure angle and face width | Three gears and a compatible pair | Closed orientable gear boundaries; pitch and base radii agree with definitions; tooth periodicity; rejected invalid parameters |
| M2. Kinematic Coupling | Local coordinate frames, rotary joints, phase, fixed axis separation and signed transmission ratios | Two counter-rotating external gears | Analytic angular ratio and center distance hold throughout a sampled revolution; phase and clearance inspected separately |
| M3. Mechanical Assemblies | Shafts, hubs, bushings, spacers, housings and mating connectors | Enclosed gear train with an exploded view | Deterministic part identities, transforms and assembly manifest; no accidental placement duplication |
| M4. Reciprocal Motion | Crank, connecting rod, slider, eccentric cam and follower | Hand-cranked reciprocating mechanism | Prescribed linkage lengths and travel bounds hold; impossible geometries rejected; no singular pose used without handling |
| M5. Epicyclic Motion | Sun, ring and planet gears, carriers and coaxial constraints | Animated planetary transmission | Tooth count compatibility and analytic angular velocity relationships; no claim of load capacity |
| M6. Mechanical Time | Periodic drives, indexing, intermittent motion and phase composition | Original orrery or kinetic automaton | Stable playback, reproducible phase relationships and declared cycle or non-repeating period |
| M7. Mechanism Recipes | Typed component interfaces, assembly recipes and constraint-aware variation | Locally generated families of gearboxes and automata | Recipes reconstruct geometry and animation without an LLM; candidate counts and runtime are bounded |

The initial gear model should distinguish pitch radius from root and outside radii, and distinguish an approximate root transition from a manufactured cutter profile. A gear pair should not be called mechanically validated solely because its angular ratio and appearance are correct. Tooth contact, interference, tolerances, backlash, strength, wear and fabrication constraints require separate analysis.

For M1, use conventional external spur-gear parameters, with a reference involute between its valid base-circle radius and the outer radius. A low tooth count or a geometrically invalid bore should be rejected or explicitly identified as outside the supported model. Generate a simple reference gear before introducing decorative hubs, spokes or material details.

For M2, two ideal external gears with tooth counts N1 and N2 and a compatible module m have pitch radii mN1/2 and mN2/2. Their signed angular velocities obey omega2 = -(N1/N2) omega1. The reference center distance is m(N1+N2)/2. These identities furnish inexpensive regression tests independent of Blender.

Proposed package boundaries, subject to inspection of existing interfaces:

    morphogenesis/mechanics/      profiles, parts, joints, kinematics
    experiments/mechanics/       bounded, individually runnable studies
    tests/                        analytic and geometry regressions
    assets/mechanics/             generated Blender and GLB assets
    manifests/mechanics/          dimensions, relationships, parameters
    renders/mechanics/            selected previews
    docs/                         derivations and model limitations

Do not create all of these directories in advance. Introduce them as the implementation needs them.

## Subsequent and parallel research tracks

### Compositional construction (C)

C1 establishes a typed vocabulary of operations with explicit inputs, outputs and admissibility conditions. C2 adds serializable construction recipes with deterministic seeds and parameter validation. C3 searches bounded combinations of operations and rejects incompatible intermediate forms. C4 builds a local recipe explorer and contact sheets, making new asset families discoverable without requesting bespoke generated code.

A successful experiment produces materially different constructions, not merely different colors or random parameter values. The recipe, constraints, provenance and output should remain independently inspectable.

### Continuous organic geometry (F)

F1 fuses branches and other overlapping solids through bounded implicit-field extraction. F2 investigates smooth unions, variable-radius junctions and surface quality. F3 produces porous structures and trabecular networks. F4 examines convergence, geometric error and the tradeoff between thin features and extraction resolution.

The acceptance criteria should distinguish connected graph structure, mesh topology, geometric self-intersections and watertight consolidated solids. Estimated sample count and memory must be bounded before extraction.

### Developmental systems (D)

D1 introduces an explicit sequence of growth events and a replayable state history. D2 explores branching under directional or environmental constraints and differentiation across a developing form. D3 studies reaction–diffusion patterns, cellular automata and differential growth on small bounded domains. D4 produces animations of these developmental histories.

The research objective is to explain how forms arise, including path dependence and constraint-sensitive development, rather than simply prescribe the final object. Biological realism should be claimed only for models that have appropriate validation.

### Synthetic organisms (O)

O1 composes skeletons, shells, branches, appendages and membranes through compatible attachment interfaces. O2 adds joint hierarchies, skinning and simple anatomically plausible articulation. O3 explores walking, swimming or flying cycles using prescribed kinematics. O4 investigates interactions with terrain and obstacles.

The intended outcome is a catalogue of original, parameterized imagined organisms, with independently testable skeletons, meshes and motion models. This track draws on mechanical joints, continuous organic geometry and developmental histories.

### Geological and planetary forms (G)

G1 develops seeded scalar terrain fields and elevation meshes. G2 introduces bounded erosion, sedimentation and displacement experiments. G3 develops volumetric caves, faults, stratification, rock formations and mineral assemblages. G4 composes local landscapes into explorable regions.

Small grid experiments should establish repeatability, numerical stability and applicable conservation checks before increasing resolution. Terrain appearance and physically calibrated geology are distinct objectives.

### Settlements and infrastructure (S)

S1 introduces parcels, building footprints, road graphs and placement constraints. S2 generates neighborhoods, courtyards, markets and public spaces from functional relationships. S3 develops bridges, waterways and transportation networks. S4 investigates historical growth and changing spatial organization.

Reuse room assembly, portals, routing, navigability and semantic bindings rather than implementing another independent spatial system. Every scale should have a manageable reference environment before expanding to cities or territories.

### Inverse procedural generation (I)

I1 defines measurable objectives such as volume, surface area, symmetry, connectivity and clearance. I2 searches a small, explicitly bounded parameter space. I3 explores admissible construction recipes with multiple objectives and reports tradeoffs rather than asserting a universal optimum. I4 tests the robustness of candidate forms under perturbations.

This track builds on variational geometry, discrete invariants and the recipe system. Report evaluated candidates, objective values, rejected proposals and convergence evidence.

### Animated transformations (A)

A1 establishes reusable time parameterization, frame budgets and preview conventions. A2 animates mechanical assemblies and sequential construction. A3 animates organic development, unfolding, accretion and geometric flows. A4 explores correspondence and carefully defined topology-changing sequences.

Animation should be driven by explicit procedural states or relationships, not inferred by interpolating unrelated meshes. Long sequences require a timing pilot and user-selected frame budget.

### Typography and ornament (T)

T1 creates a pipeline from original or authorized glyph outlines to planar and extruded meshes, with counters and winding preserved. T2 develops engraved, embossed, perforated and interlaced ornament. T3 explores stroke grammars and original writing systems. T4 integrates inscriptions into architecture, mechanical objects and other assets.

The objective is reusable graphical construction and legible spatial lettering, while respecting the provenance and authorization of imported glyphs.

### Acoustic morphology (Q)

Q1 constructs resonant cavities, tubes, plates, strings and membranes as geometric objects. Q2 compares simple idealized frequency predictions with known analytical cases. Q3 investigates bounded numerical modal analysis and the relationship between shape and resonances. Q4 explores perceptible synthesized sounds from original procedural forms.

Geometry alone is not an acoustic simulation or a verified instrument design. Results must state their assumptions about boundary conditions, materials, damping and coupling.

## Cross-cutting infrastructure

| Capability | Purpose |
| --- | --- |
| Geometry and topology contracts | Separate geometric validity, orientation, manifoldness, connectedness and collision tests |
| Typed procedural parameters | Reject inadmissible dimensions and incompatible operations before construction |
| Deterministic provenance | Retain generator identifier, parameters, seed, version and construction history |
| Resource contracts | Predict counts, bound memory and evaluation budgets, expose progress and elapsed time |
| Blender adapters | Keep geometry and analysis independent from rendering where possible |
| Export validation | Check artifact existence, meaningful topology, materials and appropriate animation data |
| Visual catalogue | Curate representative previews and contact sheets without committing bulk output |
| Interactive inspection | Reuse the existing viewer when exploration or comparison provides genuine value |
| Research documentation | Record analytic references, measured results, assumptions, limitations and failed experiments |

## Near-term sequencing

| Priority | Deliverable | Reason |
| --- | --- | --- |
| Now | M1 toothed profiles | Small, concrete combination of analytic geometry and reusable asset generation |
| Next | M2 rotary coupling | Introduces motion and verifiable relations between separate objects |
| Next | M3 assemblies and M4 reciprocation | Establishes a general language for mechanical components |
| Then | M5 and M6 | Demonstrates complex but analytically constrained motion |
| Alongside | C1 and C2 | Turns tested mechanisms and earlier generators into locally editable recipes |
| After basic mechanics | F1 and D1 | Recombines prior implicit and branching work with event-based construction |
| Later | O, G, S, I, A, T, Q | Expand the laboratory as their prerequisites mature and interest warrants |

There is no requirement to complete one entire track before beginning another. Revisit this sequence after a working mechanical assembly, then decide which research question has become most compelling.

## Experiment discipline

Default studies should be inexpensive enough for interactive iteration. Prefer targeted unit tests, short preview renders and a single small demonstration. Before expensive optimization, extraction, animation or simulation, estimate the workload and time using a small pilot. Report progress, elapsed time and an observed ETA; never treat an unmeasured runtime estimate as a guarantee.

As an initial working convention, target new unit tests that complete within five seconds on the development machine, and small headless Blender experiments that finish within about thirty seconds. These are objectives rather than performance guarantees. Use explicit timeouts for first runs, and require an intentional opt-in for larger jobs. Do not start long runs automatically.

Each milestone should produce a reusable mechanism, tests appropriate to the claimed properties, one documented experiment, a manifest where useful, and a representative preview when visual inspection matters. Keep generated bulk assets and temporary renders local unless deliberately curating a release.


# Research Roadmap

Morphogenesis is an experimental framework for reproducible geometric construction, procedural asset generation, structural analysis, spatial knowledge organization and the evolution of constructed forms. Headless Blender serves as the principal export and rendering backend, while mathematical and combinatorial operations should remain independently testable whenever practical.

The goal is not to maximize the number of generated assets. It is to develop a small, extensible repertoire of generative operations, constraints and composition rules from which increasingly diverse objects and environments can be constructed.

This is a living research agenda, not a release schedule. The order is provisional, and a completed milestone should have a demonstrable experiment rather than merely a new module.

## Current foundations (20 December 2026)

The project has developed parametric surfaces, discrete topology and differential geometry, variational experiments, extrusion, revolution, sweeping, lofting, shell construction, room and corridor assembly, graph realization, routing, boundary consolidation, navigability, semantic manifests, corpus integration, interactive library exploration, photometric rendering and several families of procedural assets.

The recent asset work includes vessels, lanterns, wings, botanical arrangements, crystals, implicit surfaces, woven strands and recursive branching. These provide a vocabulary for subsequent composition. In particular, a closed mesh boundary does not by itself guarantee an intersection-free solid, a mechanically valid component, or a physically accurate simulation.

The spatial architecture now includes recursive grammars, semantic cartography, corpus acquisition, book inspection, relational discovery, vector automaps, mobile navigation and independently generated disciplinary buildings. The reference university contains **120 works in seven buildings**, with a walkable exterior, reciprocal entrances and a public static deployment at [Morphogenesis University](https://standardgalactic.github.io/morphogenesis/). Interior and exterior scenes are linked by portals; their footprints are not yet geometrically reconciled.

Procedural variation and contact sheets are implemented, as are reference involute gears, synchronized rotary animation, component assemblies, translating linkages, epicyclic drives, intermittent indexing and ornamental astronomical mechanisms. Typed machinery recipes can be compiled to portable mesh-and-motion packages independently of Blender. Seeded generation, deterministic morphological selection and a domain-independent evolutionary engine make larger families of assets accessible from local commands rather than requiring newly written generator code for each variation.

The same evolutionary engine now supports botanical variation and developmental grammars. A typed growth plan conserves an integer resource budget across differentiating branches. Environmental attraction fields, spherical obstacles and endpoint competition condition the development of genetically identical forms. These are synthetic models of construction, selection and plasticity, not calibrated biology.

The project supports both reusable asset construction for prospective games, cinema and animation, and the spatial organization of knowledge. See [Constructive Worlds](docs/philosophy.md) for the conceptual relationship between these objectives.

A milestone marked implemented or reference implementation denotes a documented reference capability with associated regression tests or demonstrations. The roadmap includes locally developed experiments that may not yet have been published to GitHub. It does not imply exhaustive geometric or physical validation, production readiness, or a freshly measured full-repository test result.

## Procedural machinery (M)

The machinery track has established a family of original, animated mechanical assemblies built from parameterized parts and explicit kinematic relationships. Its next stronger objective is physical feasibility, beyond the existing geometric and analytically prescribed motion models. Do not mistake animated motion for a verified engineering design.

| Milestone | Status | Capability | Demonstration | Acceptance criterion |
| --- | --- | --- | --- | --- |
| M1. Toothed Geometry | Implemented ([notes](docs/toothed-geometry.md)) | Involute spur gears, axial bores, tooth counts, module, pressure angle and face width | Three gears and a compatible pair | Closed orientable gear boundaries; pitch and base radii agree with definitions; tooth periodicity; rejected invalid parameters |
| M2. Kinematic Coupling | Implemented ([notes](docs/kinematic-coupling.md)) | Local coordinate frames, rotary joints, phase, fixed axis separation and signed transmission ratios | Two counter-rotating external gears | Analytic angular ratio and center distance hold throughout a sampled revolution; phase and clearance inspected separately |
| M3. Mechanical Assemblies | Reference implementation ([notes](docs/mechanical-assemblies.md)) | Shafts, bearing housings, spacers, collars and a bedplate with explicit rotor associations | Two- and three-gear bench transmissions and a static exploded view | Stable part identities, axial relationships, component topology and prescribed rotor motion; enclosure and mechanical load validation remain open |
| M4. Reciprocal Motion | Reference implementation ([linkages](docs/reciprocal-motion.md), [cams](docs/eccentric-cams.md)) | Slider-crank and eccentric roller follower mechanisms | Prescribed reciprocating assemblies | Analytic linkage and follower displacement, bounded travel and invalid-dimension rejection |
| M5. Epicyclic Motion | Reference implementation ([notes](docs/epicyclic-motion.md)) | Sun, internal ring, planets and carrier | Animated planetary transmission | Tooth-count compatibility and analytic angular relationships; interference and load capacity remain open |
| M6. Mechanical Time | Reference implementation ([Geneva](docs/geneva-indexing.md), [orrery](docs/ornamental-orrery.md)) | Intermittent indexing, dwell, rational periodicity and phase composition | Geneva mechanism and ornamental orrery | Reproducible engagement model, prescribed trajectories and bounded closed animation periods |
| M7. Mechanism Recipes | Reference implementation ([compiler](docs/compositional-machinery.md), [generator](docs/seeded-machinery.md)) | Typed dependency graph, independent compiler, seeded recipe generation | Locally generated families of kinetic machines | Validate source types, cycles, material-pose closure, sampled motion and mesh/key budgets before export |
| M8. Mechanical Feasibility | Planned | Explicit physical shaft couplings, swept-volume interference, clearances, tolerances and packaging | Small physically connected transmission | Distinguish logical drive signals from geometric contact and verify stated feasibility assumptions |

The initial gear model should distinguish pitch radius from root and outside radii, and distinguish an approximate root transition from a manufactured cutter profile. A gear pair should not be called mechanically validated solely because its angular ratio and appearance are correct. Tooth contact, interference, tolerances, backlash, strength, wear and fabrication constraints require separate analysis.

For M1, use conventional external spur-gear parameters, with a reference involute between its valid base-circle radius and the outer radius. A low tooth count or a geometrically invalid bore should be rejected or explicitly identified as outside the supported model. Generate a simple reference gear before introducing decorative hubs, spokes or material details.

For M2, two ideal external gears with tooth counts N1 and N2 and a compatible module m have pitch radii mN1/2 and mN2/2. Their signed angular velocities obey omega2 = -(N1/N2) omega1. The reference center distance is m(N1+N2)/2. These identities furnish inexpensive regression tests independent of Blender.

Package organization (extend these interfaces as needed):

    morphogenesis/mechanics/      profiles, parts, joints, kinematics
    experiments/mechanics/       bounded, individually runnable studies
    tests/                        analytic and geometry regressions
    assets/mechanics/             generated Blender and GLB assets
    manifests/mechanics/          dimensions, relationships, parameters
    renders/mechanics/            selected previews
    docs/                         derivations and model limitations

Do not create all of these directories in advance. Introduce them as the implementation needs them.

## Active research track: spatial knowledge environments (U)

This track extends the existing architecture, corpus compiler and viewer rather than creating a separate spatial engine. The university is one application of the same constructive machinery used for other assets.

| Milestone | Status | Capability and demonstration |
| --- | --- | --- |
| U1. Spatial library | Implemented | Corpus acquisition, semantic organization, room realization, shelves, book inspection and document-level discovery |
| U2. Spatial navigation | Implemented | Collision-aware walking, wayfinding, vector automap, keyboard and touch navigation |
| U3. Disciplinary precincts | Implemented | Bounded corpus partitioning and independently generated, revisioned library interiors |
| U4. Collegiate landscapes | Implemented | Walkable schematic exterior and navigable paths to library entrances |
| U5. Reciprocal thresholds | Implemented | Exit doors and return to the corresponding exterior doorway, with the original directory preserved |
| U6. Public university | Implemented | Static site published under docs/university, with the campus as the canonical Pages entry point |
| U7. Morphological museum | Next candidate | Inspect actual procedural models, renders, generator provenance and parameters in curated exhibition halls |
| U8. Campus-wide discovery | Planned | Search across buildings, preserve cross-building references and provide spatial routes or explicit transitions to results |
| U9. Integrated environments | Planned | Reconcile exterior and interior footprints, develop reusable placement and exhibition interfaces, and expand the campus as warranted |

The first museum should contain a small, deliberately curated selection from the existing asset families. The acceptance criterion is that each exhibit can be inspected and traced to its generative procedure without recompiling all of the library buildings. Large meshes should be streamed or independently loaded rather than permanently incorporated into every scene. The existing README image gallery is a completed visual catalogue, not yet a walkable museum.

Campus placement is currently schematic. Neither a semantic similarity score nor physical proximity constitutes a proof of conceptual equivalence. Cross-building citation navigation, precise architectural envelopes, and a unified outdoor/interior collision model require further work.

## Subsequent and parallel research tracks

These tracks describe additional research questions, not entirely unimplemented subsystems. Existing implicit surfaces support F; the machinery compiler and variant explorer support C; the university demonstrates initial parcel placement and pedestrian infrastructure relevant to S; and the motion package and Blender adapters supply part of A. The evolutionary and developmental reference studies are recorded separately below. Their stronger acceptance criteria remain to be investigated.

### Compositional construction (C)

C1–C2 have a reference implementation in the typed, serializable machinery recipe compiler. C3 is implemented within the registered mechanism vocabulary through seeded constraint-aware generation and graph mutation. C4 has partial support through variant contact sheets and local catalogue selection; a unified cross-domain recipe explorer, with compatible attachment interfaces and explicit intermediate contracts, remains planned. Arbitrary geometry operators are not yet interchangeable.

A successful experiment produces materially different constructions, not merely different colors or random parameter values. The recipe, constraints, provenance and output should remain independently inspectable.

### Continuous organic geometry (F)

F1 fuses branches and other overlapping solids through bounded implicit-field extraction. F2 investigates smooth unions, variable-radius junctions and surface quality. F3 produces porous structures and trabecular networks. F4 examines convergence, geometric error and the tradeoff between thin features and extraction resolution.

The acceptance criteria should distinguish connected graph structure, mesh topology, geometric self-intersections and watertight consolidated solids. Estimated sample count and memory must be bounded before extraction.

### Developmental systems (D)

| Milestone | Status | Reference capability or proposed experiment |
| --- | --- | --- |
| D1. Developmental Grammar | Reference implementation ([notes](docs/developmental-morphogenesis.md)) | Typed axis, lateral and terminal productions; breadth-first stage plan; exact integer resource conservation and deterministic partial-stage mesh exports |
| D2. Environmental Plasticity | Reference implementation ([notes](docs/environmental-development.md)) | Fixed-genotype comparison across local attraction, spherical obstruction and spacing constraints; prune inadmissible subtrees, preserve their resource ledger |
| D3. Spatial Patterning | Planned | Bounded reaction–diffusion, cellular automata and differential growth, with explicit stability and resolution tests |
| D4. Developmental Animation | Partial | Independent static stages and preserved earlier geometry in the unconditional grammar; time-dependent environmental states and continuous growth animation remain open |
| D5. Adaptive Resource Redistribution | Proposed next independent study | Redirect rejected allocations to admissible active growth sites; define allocation policy, deterministic event order and exact conservation before mesh generation |
| D6. Developmental Competition | Planned | Simulate a small population sharing a finite resource field, with bounded local interactions, births, terminations and explicit resource exchange |
| D7. Ecological Composition | Planned | Generate heterogeneous stands, root networks and morphologically varied communities from validated local rules; export individual assets or a bounded scene |

The reference floral tree develops 27 branches and 17 terminal organs using 47 of 96 resource units. The same recipe develops 11 branches under an obstructing canopy: 17 units spent, 32 naturally retired and 47 retired by rejected production. East and west attraction fields change the spatial distribution without changing the branch count. The empty environment reproduces the original mesh exactly.

The research objective is to explain how forms arise through inherited rules, admissibility and path-dependent construction rather than simply prescribe the final object. Current light attraction is not irradiance, endpoint competition is not full-organism collision detection, and rejected resource is retired rather than recycled. D5 should compare redistribution with that existing baseline, prevent double expenditure, bound retries and demonstrate reproducible accounting. A successful D6 pilot should remain small enough to inspect individual resource transfers before any ecosystem-scale demonstration. Biological realism requires separate validation.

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

I1–I2 have reference implementations in variational geometry and seeded bounded machinery search. I3 has initial multi-descriptor ranking, diversity-aware selection and evolutionary recipe search. I4, perturbation robustness and externally specified target fitting, remains open. Objective scores are declared heuristics rather than physically calibrated performance or universal aesthetics.

| Milestone | Status | Reference capability |
| --- | --- | --- |
| I1. Structural Objectives | Reference implementation ([selection](docs/morphological-selection.md)) | Normalized structural descriptors, adjustable weights and reproducible quality ranking |
| I2. Bounded Exploration | Reference implementation ([generation](docs/seeded-machinery.md)) | Deterministic candidate sampling, budget checks, rejection records and reusable recipe catalogues |
| I3a. Evolutionary Machinery | Reference implementation ([notes](docs/evolutionary-machinery.md)) | Mutate component parameters and dependency structure; retain lineages and select quality/diversity survivors |
| I3b. Evolutionary Botany | Reference implementation ([notes](docs/evolutionary-botany.md)) | Reuse the domain-independent engine with phyllotactic families and scalar traits |
| I3c. Evolutionary Development | Reference implementation ([notes](docs/developmental-morphogenesis.md)) | Evolve production rules, costs, decay, spread, tropism and developmental limits rather than only final-form parameters |
| I4. Robust Inverse Design | Planned | Measure sensitivity to perturbations and search against explicit external target constraints; compare with fixed-seed random search under the same evaluation budget |

The shared evolutionary engine has no Blender or network dependency. It retains accepted genotypes, parentage, mutation records and rejection reasons; fixed-weight elitist selection preserves the best objective score. Improvements are not guaranteed: the reference developmental run archived 13 genotypes across three generations but its best score was unchanged to four decimal places. Report such outcomes as evidence of the search mechanism, not optimization success.

### Animated transformations (A)

A1 and the mechanical portion of A2 have reference implementations through bounded frame/key sampling, rational cycle prediction, portable motion packages and mechanical export. Sequential construction animation and A3 organic development, unfolding, accretion and geometric flows remain open; D1 provides static developmental stages, not a continuous animation. A4 explores correspondence and carefully defined topology-changing sequences.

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
| Deterministic provenance | Retain generator identifier, parameters, seed, version, construction history and evolutionary lineage |
| Resource contracts | Predict counts, bound memory and evaluation budgets, expose progress and elapsed time; conserve discrete developmental allocations |
| Blender adapters | Keep geometry and analysis independent from rendering where possible |
| Export validation | Check artifact existence, meaningful topology, materials and appropriate animation data |
| Visual catalogue | Curate representative previews and contact sheets without committing bulk output |
| Interactive inspection | Reuse the existing viewer when exploration or comparison provides genuine value |
| Research documentation | Record analytic references, measured results, assumptions, limitations and failed experiments |

## Near-term sequencing

| Priority | Deliverable | Reason |
| --- | --- | --- |
| Established | M1–M7, U1–U6, D1–D2, I1–I3 | Reference mechanics, public university, local generative search, evolutionary grammars and environmental conditioning |
| Next candidate | D5 adaptive resource redistribution | Turn the existing retirement ledger into explicit feedback while retaining conservation and termination guarantees |
| Parallel candidate | F1–F2 organic fusion | Convert overlapping branches into bounded consolidated surfaces with explicit geometric quality checks |
| Parallel candidate | U7 morphological museum | Exhibit selected procedural models and their provenance without rebuilding the university |
| Parallel candidate | M8 mechanical feasibility | Separate physically connected assemblies and clearance studies from logical kinematic composition |
| Alongside | C4 recipe exploration, I4 robustness | Improve independent local exploration and compare search against objective baselines |
| Later | D3–D4, D6–D7, U8–U9, O, G, S, A, T, Q | Develop animation, collective growth, terrain, settlements, synthetic organisms and other generative domains as prerequisites mature |

There is no requirement to complete one entire track before beginning another. The reference machinery compiler, university and environmentally conditioned grammar are natural checkpoints. Choose the next independent study by its research value and expected effort rather than treating this table as a release schedule.

## Reference experiment budgets

These are measured development runs, not runtime guarantees for other hardware or complete-suite totals. The latest developmental and environmental patches were tested in an isolated checkout of relevant modules.

| Experiment | Observed wall time | Outcome |
| --- | ---: | --- |
| Developmental evolutionary search, seed 91 | 1.09 s | 13 archived genotypes, including founders; no material objective improvement |
| Five-environment catalogue | 0.31 s | Fixed-genotype comparisons and conserved ledgers |
| Seven environmental regression tests | 0.47 s | Passed |
| Canopy Blender export and 384-square, 16-sample preview | 6.00 s | BLEND, GLB, manifest and PNG |

## Experiment discipline

Default studies should be inexpensive enough for interactive iteration. Prefer targeted unit tests, short preview renders and a single small demonstration. Before expensive optimization, extraction, animation or simulation, estimate the workload and time using a small pilot. Report progress, elapsed time and an observed ETA; never treat an unmeasured runtime estimate as a guarantee.

As a working convention, target new targeted unit tests that complete within five seconds on the development machine, and small headless Blender experiments that finish within about thirty seconds. These are objectives rather than performance guarantees. Use explicit timeouts for first runs, and require an intentional opt-in for larger jobs. Do not start long runs automatically.

Each milestone should produce a reusable mechanism, tests appropriate to the claimed properties, one documented experiment, a manifest where useful, and a representative preview when visual inspection matters. Keep generated bulk assets and temporary renders local unless deliberately curating a release.

The roadmap is not a commitment to publish, push, or run any particular experiment. Development can proceed in small local commits, with publication decided separately.

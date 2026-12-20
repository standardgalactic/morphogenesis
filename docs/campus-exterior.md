# Walkable campus

The university planner partitions the corpus into conceptual plots. The
exterior exporter turns these plots into a pedestrian environment, using
the existing local viewer, collision model, signage, automap and touch
controls. The facades are schematic masonry structures rather than
geometrically exact envelopes of the independent libraries.

Run from the repository root, after generating the desired interiors:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.campus.exterior manifests/university
```

Serve the university directory with a local HTTP server. The index
includes a link to the outdoors. Walk toward a door and press Enter or
the Enter building button; unbuilt interiors are labeled but disabled.
Use the University button to return to the overview, and M to open
the automap. In each library a door marked EXIT TO CAMPUS is behind the
initial viewpoint. Approach it and press Enter or tap Exit to campus
to appear outside that same building, facing the avenue. The original
Campus return link still leads to the overview.

The exterior reads campus.json without changing the existing revisions
or rebuilding an interior. Each export also refreshes the generated viewers of ready interiors
without replacing their scene.js or recomputing their revision. Re-export it after changing the built
interiors. If the campus planner is run after changes to Python or
viewer source, it computes new interior revisions; build those before
exporting the exterior again. There is no automatic publication.

Exterior generation is budgeted at 32 buildings and a 4 MiB plan. It
does not use Blender or perform an expensive rendering experiment.

# Discrete Differential Geometry

Morphogenesis treats polygonal meshes as discrete approximations
to continuous geometric structures.

The differential geometry subsystem investigates local geometric
quantities and their relationships to global topological invariants.

## Measurements

- Surface area
- Barycentric vertex area
- Edge length
- Angular defect
- Gaussian curvature density
- Unsigned mean curvature
- Interior Willmore energy estimates

## Gauss-Bonnet

The sum of interior and boundary angular defects is equal to
2 pi times the Euler characteristic of the mesh.

This provides a consistency check between geometric and
combinatorial calculations.

## Cotangent Laplacian

The cotangent Laplacian approximates the Laplace-Beltrami
operator on a triangulated surface.

Applications include curvature estimation, diffusion,
spectral analysis, mesh smoothing, and geometric evolution.

## Convergence

Numerical experiments compare discrete measurements with
analytic quantities at progressively increasing resolutions.

## Limitations

Curvature estimates depend on triangulation quality,
sampling density, and vertex area assignment.

Boundary angular defects are not interpreted as ordinary
Gaussian curvature densities.

Mean curvature is unsigned and is not estimated at boundary
vertices by the current implementation.

Combinatorial manifoldness does not imply geometric
embeddedness or absence of self-intersections.

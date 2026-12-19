# Variational Geometry

Morphogenesis investigates the emergence of geometric
structure through the optimization of geometric functionals.

## Willmore energy

The Willmore functional integrates squared mean curvature
over a surface.

For a circular ring torus with major-to-minor radius ratio q,

    W(q) = pi^2 q^2 / sqrt(q^2 - 1)

The analytic minimum occurs at

    q = sqrt(2)

with energy

    W = 2 pi^2

## Discrete approximation

Mean curvature is estimated using the cotangent Laplacian
and barycentric vertex areas.

The discrete Willmore functional is obtained by summing
squared mean curvature weighted by vertex area.

## Numerical optimization

Golden-section search minimizes the discrete functional
within a parameterized family of ring tori.

Experiments compare the numerical minimizer against the
analytic solution at progressively increasing resolutions.

## Limitations

Optimization within a parameterized family does not
constitute unrestricted geometric optimization.

The current implementation varies a scalar radius ratio
rather than individual vertex positions.

Future experiments will investigate curvature-driven
evolution, constrained optimization, and geometric flows.

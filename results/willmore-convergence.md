# Numerical Convergence of Toroidal Willmore Minimization

Author: Flyxion
Date: 2026-12-19

## Objective

Recover the optimal radius ratio of a circular ring torus
through discrete differential geometry and numerical
optimization.

The analytic minimizer is

    q = sqrt(2)

and the corresponding Willmore energy is

    W = 2 pi^2.

## Experimental results

Resolution    Optimal ratio    Minimum energy
16            1.385878050      19.264148688
32            1.407020958      19.618392617
64            1.412406277      19.708852241
128           1.413762581      19.731606908

Both the minimizing radius ratio and the minimum energy
exhibit approximately second-order convergence.

## Richardson extrapolation

Combining the resolution 64 and 128 results eliminates
the leading second-order discretization error.

The extrapolated radius ratio is approximately

    1.414214682

and the extrapolated energy is approximately

    19.739191797.

## Interpretation

The discrete geometric functional recovers the analytic
minimizer within the parameterized family of circular
ring tori.

The finite-resolution functional underestimates the
continuous Willmore energy at the reported samples.

This does not contradict the continuous Willmore bound,
because the discrete curvature estimator is an
approximation rather than the exact continuous functional.

## Limitations

The experiment optimizes a single geometric parameter.

It does not establish unrestricted minimization over
all possible immersed or embedded toroidal surfaces.

Higher-order extrapolation is ultimately limited by
optimization tolerance and floating-point precision.

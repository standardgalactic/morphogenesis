# Explicit Mean Curvature Flow

Author: Flyxion
Date: 2026-12-19

## Analytical benchmark

Initial sphere radius: 1
Evolution duration: 0.05
Exact final radius: 0.8944271909999159

## Numerical results

| Resolution | Steps | Radius | Absolute error | Seconds |
|---:|---:|---:|---:|---:|
| 8 | 50 | 0.894052820 | 3.743714e-04 | 0.2516 |
| 16 | 598 | 0.894453028 | 2.583732e-05 | 13.4245 |
| 32 | 9156 | 0.894469525 | 4.233374e-05 | 844.9053 |

## Observations

All three numerical solutions approximate the analytical
radius to within 0.042 percent.

The intermediate resolution produces the smallest error.

Runtime increases by approximately a factor of sixty
when resolution is doubled.

The observed scaling exponent is approximately 5.86.

## Interpretation

Explicit integration of the cotangent Laplacian appears
to become severely constrained by small polar triangles
in the latitude-longitude sphere discretization.

The results do not establish monotonic convergence.

Future investigations should consider quasi-uniform
sphere meshes, implicit integration, and independent
spatial and temporal convergence studies.

The present experiment is retained as a computational
baseline and should not be executed automatically as
part of the routine regression suite.

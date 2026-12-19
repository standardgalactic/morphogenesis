import sys
import json
import argparse

from math import sqrt
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.dynamics.curvature_flow import curvature_flow
from morphogenesis.differential.measurements import mean_radius


parser = argparse.ArgumentParser()
parser.add_argument("--duration", type=float, default=0.05)
parser.add_argument(
    "--resolutions",
    type=int,
    nargs="+",
    default=[8, 16, 32],
)
args = parser.parse_args()

if not 0 < args.duration < 0.25:
    parser.error("Duration must lie between zero and 0.25")

exact = sqrt(1 - 4 * args.duration)
results = []

print("Exact final radius:", exact)

print(
    f"{'Resolution':>12}"
    f"{'Steps':>10}"
    f"{'Radius':>16}"
    f"{'Error':>16}"
    f"{'Seconds':>12}",
    flush=True,
)

for n in args.resolutions:
    vertices, faces = uv_sphere(
        nu=2*n,
        nv=n,
    )

    start = perf_counter()

    result = curvature_flow(
        vertices,
        faces,
        duration=args.duration,
    )

    elapsed = perf_counter() - start

    if not result["completed"]:
        raise RuntimeError("Evolution did not complete")

    radius = mean_radius(result["vertices"])
    error = abs(radius - exact)

    results.append({
        "resolution": n,
        "steps": result["steps"],
        "radius": radius,
        "exact_radius": exact,
        "error": error,
        "seconds": elapsed,
        "history": result["history"],
    })

    print(
        f"{n:12}"
        f"{result['steps']:10}"
        f"{radius:16.9f}"
        f"{error:16.6e}"
        f"{elapsed:12.4f}",
        flush=True,
    )

    path = ROOT / "manifests" / "sphere_flow.json"
    path.write_text(json.dumps(results, indent=2) + "\n")

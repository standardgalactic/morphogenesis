import sys
import json
import argparse
from pathlib import Path
from math import sqrt, pi
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.variational.willmore import (
    analytic_torus_energy,
    discrete_torus_energy,
)

from morphogenesis.variational.optimization import (
    golden_section,
)

parser = argparse.ArgumentParser()
parser.add_argument(
    "--resolutions",
    nargs="+",
    type=int,
    default=[16, 32, 64, 128],
)
args = parser.parse_args()

exact_ratio = sqrt(2)
exact_energy = 2 * pi**2
results = []

print("Exact radius ratio:", exact_ratio)
print("Exact energy:", exact_energy)
print()

print(
    f"{'Resolution':>12}"
    f"{'Minimum q':>16}"
    f"{'Energy':>16}"
    f"{'Ratio error':>16}"
    f"{'Seconds':>12}",
    flush=True,
)

for n in args.resolutions:
    start = perf_counter()

    result = golden_section(
        lambda q: discrete_torus_energy(
            q,
            nu=2*n,
            nv=n,
        ),
        1.15,
        3.0,
        tolerance=1e-5,
    )

    elapsed = perf_counter() - start
    q = result["minimum"]
    W = result["value"]

    result.update({
        "resolution": n,
        "analytic_ratio": exact_ratio,
        "analytic_minimum_energy": exact_energy,
        "ratio_error": abs(q - exact_ratio),
        "energy_error": abs(W - exact_energy),
        "analytic_energy_at_minimum":
            analytic_torus_energy(q),
        "seconds": elapsed,
    })

    results.append(result)

    print(
        f"{n:12}"
        f"{q:16.9f}"
        f"{W:16.9f}"
        f"{abs(q-exact_ratio):16.6e}"
        f"{elapsed:12.4f}",
        flush=True,
    )

    path = ROOT / "manifests" / "willmore_minimization.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2) + "\n")

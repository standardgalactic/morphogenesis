import sys
import json
from math import sqrt, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.variational.extrapolation import (
    observed_order,
    richardson,
    extrapolation_table,
)

source = ROOT / "manifests" / "willmore_minimization.json"
data = json.loads(source.read_text())

exact_q = sqrt(2)
exact_W = 2 * pi**2

print(
    f"{'Resolution':>12}"
    f"{'Ratio order':>14}"
    f"{'Energy order':>14}"
    f"{'Extrapolated q':>20}"
    f"{'Extrapolated W':>20}"
)

previous = None
results = []

for item in data:
    if previous is not None:
        ratio = item["resolution"] / previous["resolution"]

        q_order = observed_order(
            abs(previous["minimum"] - exact_q),
            abs(item["minimum"] - exact_q),
            ratio,
        )

        W_order = observed_order(
            abs(previous["value"] - exact_W),
            abs(item["value"] - exact_W),
            ratio,
        )

        q = richardson(
            previous["minimum"],
            item["minimum"],
            ratio=ratio,
        )

        W = richardson(
            previous["value"],
            item["value"],
            ratio=ratio,
        )

        results.append({
            "resolution": item["resolution"],
            "ratio_order": q_order,
            "energy_order": W_order,
            "extrapolated_ratio": q,
            "extrapolated_energy": W,
            "ratio_error": abs(q - exact_q),
            "energy_error": abs(W - exact_W),
        })

        print(
            f"{item['resolution']:12}"
            f"{q_order:14.6f}"
            f"{W_order:14.6f}"
            f"{q:20.12f}"
            f"{W:20.12f}"
        )

    previous = item

print("\nRadius ratio extrapolation table:")

for row in extrapolation_table(
    [item["minimum"] for item in data]
):
    print(" ".join(f"{x:.12f}" for x in row))

print("\nEnergy extrapolation table:")

for row in extrapolation_table(
    [item["value"] for item in data]
):
    print(" ".join(f"{x:.12f}" for x in row))

path = ROOT / "manifests" / "willmore_convergence.json"
path.write_text(json.dumps(results, indent=2) + "\n")

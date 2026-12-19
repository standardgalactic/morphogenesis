import sys
import csv
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.variational.willmore import (
    analytic_torus_energy,
    discrete_torus_energy,
)

parser = argparse.ArgumentParser()
parser.add_argument("--resolution", type=int, default=64)
parser.add_argument("--samples", type=int, default=81)
args = parser.parse_args()

if args.samples < 2:
    parser.error("At least two samples required")

path = ROOT / "manifests" / "willmore_landscape.csv"
path.parent.mkdir(parents=True, exist_ok=True)

with path.open("w", newline="") as stream:
    writer = csv.writer(stream)

    writer.writerow([
        "radius_ratio",
        "analytic_energy",
        "discrete_energy",
        "relative_error",
    ])

    for i in range(args.samples):
        q = 1.1 + 4.0 * i / (args.samples - 1)

        analytic = analytic_torus_energy(q)

        discrete = discrete_torus_energy(
            q,
            nu=2 * args.resolution,
            nv=args.resolution,
        )

        error = (discrete - analytic) / analytic

        writer.writerow([
            q,
            analytic,
            discrete,
            error,
        ])

        stream.flush()

        print(
            f"q={q:.3f} "
            f"analytic={analytic:.6f} "
            f"discrete={discrete:.6f} "
            f"error={error:.3e}",
            flush=True,
        )

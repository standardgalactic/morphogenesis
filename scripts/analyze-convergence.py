import json
import sys
from math import log2, pi
from pathlib import Path


path = Path(
    sys.argv[1]
    if len(sys.argv) > 1
    else "manifests/convergence.json"
)

results = json.loads(path.read_text())

candidate = 5 * pi**2 / 24

print(
    f"{'Resolution':>12}"
    f"{'Order':>12}"
    f"{'Constant':>16}"
    f"{'C error':>16}"
    f"{'us/vertex':>14}"
)

previous = None

for item in results:
    n = item["resolution"]
    error = item["relative_area_error"]

    constant = n**2 * error

    order = (
        log2(previous["relative_area_error"] / error)
        / log2(n / previous["resolution"])
        if previous is not None
        else float("nan")
    )

    relative_constant_error = abs(
        constant - candidate
    ) / candidate

    cost = (
        item["seconds"] * 1e6
        / item["vertices"]
    )

    print(
        f"{n:12}"
        f"{order:12.6f}"
        f"{constant:16.9f}"
        f"{relative_constant_error:16.6e}"
        f"{cost:14.3f}"
    )

    previous = item

print()
print("Candidate asymptotic constant:", candidate)

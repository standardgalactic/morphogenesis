import sys
import json
from math import pi
from time import perf_counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.differential.curvature import analyze_geometry


results = []

print(
    f"{'Resolution':>12}"
    f"{'Vertices':>12}"
    f"{'Area error':>16}"
    f"{'GB residual':>16}"
    f"{'Seconds':>12}"
)

for resolution in (8, 16, 32, 64, 128, 256):
    start = perf_counter()

    vertices, faces = uv_sphere(
        radius=1.0,
        nu=2 * resolution,
        nv=resolution,
    )

    report = analyze_geometry(vertices, faces)

    elapsed = perf_counter() - start
    exact_area = 4 * pi

    error = abs(report["surface_area"] - exact_area) / exact_area

    result = {
        "resolution": resolution,
        "vertices": len(vertices),
        "surface_area": report["surface_area"],
        "relative_area_error": error,
        "gauss_bonnet_residual": report["gauss_bonnet_residual"],
        "mean_gaussian_curvature": report["gaussian_curvature"]["mean"],
        "mean_mean_curvature": report["mean_curvature"]["mean"],
        "seconds": elapsed,
    }

    results.append(result)

    print(
        f"{resolution:12}"
        f"{len(vertices):12}"
        f"{error:16.6e}"
        f"{report['gauss_bonnet_residual']:16.6e}"
        f"{elapsed:12.4f}"
    )

path = ROOT / "manifests" / "convergence.json"
path.write_text(json.dumps(results, indent=2) + "\n")

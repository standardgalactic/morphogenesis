import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.surfaces import SURFACES
from morphogenesis.geometry.nonorientable import NONORIENTABLE
from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.differential.curvature import analyze_geometry


generators = {
    **SURFACES,
    **NONORIENTABLE,
    "sphere": uv_sphere,
}

catalogue = []

print(
    f"{'Surface':24}"
    f"{'Area':>12}"
    f"{'Defect':>14}"
    f"{'Chi':>8}"
    f"{'Residual':>14}"
)

print("-" * 72)

for name, generator in generators.items():
    vertices, faces = generator()
    report = analyze_geometry(vertices, faces)

    vertex_data = report.pop("vertex_data")

    catalogue.append({
        "name": name,
        **report,
    })

    vertex_path = ROOT / "manifests" / f"{name}_curvature.json"

    vertex_path.write_text(
        json.dumps(vertex_data, indent=2) + "\n"
    )

    print(
        f"{name:24}"
        f"{report['surface_area']:12.5f}"
        f"{report['total_angle_defect']:14.7f}"
        f"{report['geometric_euler_characteristic']:8.3f}"
        f"{report['gauss_bonnet_residual']:14.3e}"
    )

path = ROOT / "manifests" / "differential_catalogue.json"

path.write_text(
    json.dumps(catalogue, indent=2) + "\n"
)

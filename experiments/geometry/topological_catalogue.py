import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.surfaces import SURFACES
from morphogenesis.geometry.nonorientable import NONORIENTABLE
from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.topology.analysis import analyze_topology


generators = {
    **SURFACES,
    **NONORIENTABLE,
    "sphere": uv_sphere,
}

catalogue = []

for name, generator in generators.items():
    vertices, faces = generator()
    report = analyze_topology(vertices, faces)

    catalogue.append({
        "name": name,
        **report,
    })

path = ROOT / "manifests" / "topological_catalogue.json"
path.write_text(json.dumps(catalogue, indent=2) + "\n")

print(
    f"{'Surface':24} {'Chi':>4} {'B':>4} "
    f"{'Orientable':>12} {'Genus':>6} "
    f"{'Crosscaps':>10} {'Manifold':>10}"
)

print("-" * 82)

for item in catalogue:
    print(
        f"{item['name']:24} "
        f"{item['euler_characteristic']:4} "
        f"{str(item['boundary_components']):>4} "
        f"{str(item['orientable']):>12} "
        f"{str(item['genus']):>6} "
        f"{str(item['crosscaps']):>10} "
        f"{str(item['manifold']):>10}"
    )

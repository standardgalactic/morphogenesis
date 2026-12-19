import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.surfaces import SURFACES
from morphogenesis.geometry.nonorientable import NONORIENTABLE
from morphogenesis.geometry.sphere import uv_sphere
from morphogenesis.topology.analysis import analyze_topology

from morphogenesis.backends.blender import (
    clear_scene,
    create_mesh,
    save_blend,
    export_glb,
)

generators = {
    **SURFACES,
    **NONORIENTABLE,
    "sphere": uv_sphere,
}

catalogue = []

for name, generator in generators.items():
    vertices, faces = generator()

    report = analyze_topology(vertices, faces)

    if not report["manifold"]:
        raise ValueError(f"Nonmanifold surface: {name}")

    clear_scene()
    obj = create_mesh(name, vertices, faces)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    save_blend(ROOT / "assets" / f"{name}.blend")
    export_glb(ROOT / "assets" / f"{name}.glb")

    catalogue.append({
        "name": name,
        **report,
        "assets": {
            "blend": f"assets/{name}.blend",
            "glb": f"assets/{name}.glb",
        },
    })

path = ROOT / "manifests" / "surface_catalogue.json"
path.write_text(json.dumps(catalogue, indent=2) + "\n")

print(json.dumps(catalogue, indent=2))

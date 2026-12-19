import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.surfaces import SURFACES
from morphogenesis.backends.blender import (
    clear_scene,
    create_mesh,
    save_blend,
    export_glb,
)

catalogue = []

for name, generator in SURFACES.items():
    clear_scene()

    vertices, faces = generator()
    obj = create_mesh(name, vertices, faces)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    save_blend(ROOT / "assets" / f"{name}.blend")
    export_glb(ROOT / "assets" / f"{name}.glb")

    V = len(obj.data.vertices)
    E = len(obj.data.edges)
    F = len(obj.data.polygons)

    catalogue.append({
        "name": name,
        "vertices": V,
        "edges": E,
        "faces": F,
        "euler_characteristic": V - E + F,
    })

path = ROOT / "manifests" / "surface_catalogue.json"
path.write_text(json.dumps(catalogue, indent=2) + "\n")

print(json.dumps(catalogue, indent=2))

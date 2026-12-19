import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.geometry.torus import generate_torus
from morphogenesis.backends.blender import (
    clear_scene,
    create_mesh,
    save_blend,
    export_glb,
)

parameters = {
    "major_radius": 2.0,
    "minor_radius": 0.5,
    "major_segments": 128,
    "minor_segments": 32,
}

vertices, faces = generate_torus(**parameters)

clear_scene()
obj = create_mesh("Procedural Torus", vertices, faces)

for polygon in obj.data.polygons:
    polygon.use_smooth = True

save_blend(ROOT / "assets" / "torus.blend")
export_glb(ROOT / "assets" / "torus.glb")

manifest = {
    "generator": "morphogenesis.geometry.torus",
    "parameters": parameters,
    "vertices": len(obj.data.vertices),
    "edges": len(obj.data.edges),
    "faces": len(obj.data.polygons),
    "euler_characteristic": (
        len(obj.data.vertices)
        - len(obj.data.edges)
        + len(obj.data.polygons)
    ),
}

path = ROOT / "manifests" / "torus.json"
path.write_text(json.dumps(manifest, indent=2) + "\n")

print(json.dumps(manifest, indent=2))

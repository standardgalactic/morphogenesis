"""Catalogue and optional Blender export of articulated bookshelf assets."""

import json
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.architecture.furnishings import make_furnishing
from morphogenesis.architecture.bookshelves import articulate_bookshelf


item = make_furnishing("bookshelf", "catalogue")
results = []
selected = None
start = perf_counter()

for count in (0, 1, 20, 64):
    tick = perf_counter()
    print(f"Generating {count} books...", flush=True)

    shelf = articulate_bookshelf(
        item, (f"catalogue:{i:04d}" for i in range(count))
    )

    report = {
        "books": len(shelf.books),
        "parts": len(shelf.parts),
        "vertices": sum(len(p.vertices) for p in shelf.parts),
        "triangles": sum(2 * len(p.faces) for p in shelf.parts),
    }

    results.append(report)

    print(
        f"  {report} time={perf_counter() - tick:.6f}s",
        flush=True,
    )

    if count == 20:
        selected = shelf

output = ROOT / "results" / "bookshelf-baseline.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(results, indent=2) + "\n")

print(
    f"Catalogue completed in {perf_counter() - start:.6f}s",
    flush=True,
)

if "--export" in sys.argv:
    import bpy

    from morphogenesis.backends.blender import (
        clear_scene, create_mesh, save_blend, export_glb,
    )

    print("Exporting 20-book asset...", flush=True)

    clear_scene()
    materials = {}

    for part in selected.parts:
        obj = create_mesh(part.name, part.vertices, part.faces)

        key = (part.kind, part.color)

        if key not in materials:
            material = bpy.data.materials.new(
                f"{part.kind}_{len(materials):02d}"
            )

            material.diffuse_color = (*part.color, 1.0)
            material.use_nodes = True

            shader = material.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*part.color, 1.0)
            shader.inputs["Roughness"].default_value = 0.8

            materials[key] = material

        obj.data.materials.append(materials[key])

        if part.entity is not None:
            obj["semantic_identifier"] = part.entity

    assets = ROOT / "assets" / "architecture"
    assets.mkdir(parents=True, exist_ok=True)

    save_blend(assets / "articulated_bookshelf.blend")
    export_glb(assets / "articulated_bookshelf.glb")

    print("Export completed.", flush=True)

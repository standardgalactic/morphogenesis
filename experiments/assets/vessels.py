"""Export a small catalogue, with one optional studio render."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend, export_glb
from morphogenesis.geometry.vessels import VESSELS, vessel_mesh
from morphogenesis.topology.analysis import analyze_topology

FINISHES = {
    "fluted_urn": (0.12, 0.31, 0.27),
    "spiral_vase": (0.06, 0.24, 0.44),
    "lotus_bowl": (0.57, 0.30, 0.14),
    "smooth_amphora": (0.76, 0.69, 0.52),
    "scalloped_planter": (0.33, 0.12, 0.07),
}


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


def make_vessel(name):
    spec = VESSELS[name]
    vertices, faces = vessel_mesh(spec)
    report = analyze_topology(vertices, faces)
    if not (report["closed"] and report["orientable"] and
            report["connected_components"] == 1 and report["genus"] == 0):
        raise ValueError(f"Invalid boundary for {name}")
    clear_scene()
    obj = create_mesh(name, vertices, faces)
    obj.data.materials.append(material(name+"_ceramic", FINISHES[name], 0.28))
    obj["parameters"] = json.dumps(asdict(spec), sort_keys=True)
    for polygon in obj.data.polygons:
        # Flat disks and rim, smooth inner/outer walls.
        k = polygon.index//spec.radial
        polygon.use_smooth = len(polygon.vertices)==4 and k != spec.axial+1
    return report


def studio_preview(name, size, samples):
    spec = VESSELS[name]
    target = Vector((0,0,spec.height*0.50))
    scale = max(spec.height, 2*(spec.foot+spec.mouth)/2+spec.belly+spec.relief)
    bpy.ops.mesh.primitive_plane_add(size=200*scale, location=(0,0,-0.005))
    bpy.context.object.data.materials.append(material("Studio", (0.16,0.18,0.20),0.85))
    bpy.ops.object.camera_add(location=target+Vector((2.0,-3.2,2.1))*scale)
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = scale*1.55
    scene = bpy.context.scene
    scene.camera = camera
    for label, pos, power, width in (
        ("Key",(-2,-3,4), 300, 2.5),
        ("Fill",(3,-1,2), 150, 2),
        ("Rim",(1,3,3.5), 350, 2),
    ):
        bpy.ops.object.light_add(type="AREA", location=Vector(pos)*scale)
        light = bpy.context.object
        light.name = label
        light.rotation_euler = (target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy = power*scale**2
        light.data.shape = "DISK"
        light.data.size = width*scale
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.25
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.image_settings.file_format = "PNG"
    output = ROOT/"renders"/"vessels"/f"{name}-{size}-s{samples}.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output)
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples", flush=True)
    start = perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview written: {output.relative_to(ROOT)} in {perf_counter()-start:.3f}s", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=VESSELS)
    parser.add_argument("--preview", choices=VESSELS)
    parser.add_argument("--size", type=int, default=256)
    parser.add_argument("--samples", type=int, default=4)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128 <= args.size <= 512 or not 1 <= args.samples <= 16:
        parser.error("Preview size or sample budget exceeded")
    if args.only and args.preview and args.only != args.preview:
        parser.error("--only and --preview must refer to the same asset")
    names = (args.only,) if args.only else tuple(VESSELS)
    out = ROOT/"assets"/"vessels"
    out.mkdir(parents=True, exist_ok=True)
    manifest = ROOT/"manifests"/"vessels"/("catalogue.json" if not args.only else f"{args.only}.json")
    manifest.parent.mkdir(parents=True, exist_ok=True)
    reports = []
    start = perf_counter()
    for i, name in enumerate(names, 1):
        tick = perf_counter()
        print(f"[{i}/{len(names)}] Generating {name}...", flush=True)
        report = make_vessel(name)
        blend, glb = out/f"{name}.blend", out/f"{name}.glb"
        save_blend(blend)
        export_glb(glb)
        reports.append({"name":name, "parameters":asdict(VESSELS[name]),
                        **report, "blend_bytes":blend.stat().st_size,
                        "glb_bytes":glb.stat().st_size})
        manifest.write_text(json.dumps(reports, indent=2)+"\n")
        eta = (perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['vertices']} vertices, "
              f"{report['faces']} faces, {perf_counter()-tick:.3f}s, "
              f"export ETA {eta:.1f}s", flush=True)
    if args.preview:
        make_vessel(args.preview)
        studio_preview(args.preview, args.size, args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s", flush=True)


if __name__ == "__main__":
    main()

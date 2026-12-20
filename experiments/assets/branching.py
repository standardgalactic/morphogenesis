"""Headless Blender export and one optional bounded studio preview."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.geometry.branching import (
    STYLES, MAX_BRANCHES, grow, predicted_count, branch_mesh, metrics
)
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend, export_glb

FINISH = {
    "winter_tree": ((.19, .09, .038), 0, .84),
    "antler_coral": ((.72, .17, .105), 0, .48),
    "exposed_roots": ((.28, .135, .052), 0, .8),
    "gilded_filigree": ((.52, .30, .07), .86, .26),
    "ground": ((.12, .14, .16), 0, .82),
}


def material(name):
    color, metal, roughness = FINISH[name]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = roughness
    return mat


def build(name, identifier, spec):
    branches = grow(name, **spec)
    v, f = branch_mesh(branches)
    report = analyze_topology(v, f)
    report.update(metrics(branches))
    if not (report["closed"] and report["manifold"] and report["orientable"]
            and report["connected_components"] == len(branches)
            and report["euler_characteristic"] == 2*len(branches)):
        raise ValueError("Invalid branch boundary")
    clear_scene()
    obj = create_mesh(identifier, v, f)
    obj.data.materials.append(material(name))
    for polygon in obj.data.polygons:
        polygon.use_smooth = len(polygon.vertices) == 4
    return obj, report


def preview(obj, identifier, name, size, samples):
    pts = [Vector(p) for p in obj.bound_box]
    lo = Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    target = (lo+hi)/2
    extent = max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=100*extent, location=(0, 0, lo.z-.02))
    bpy.context.object.data.materials.append(material("ground"))
    direction = (.08, -5, 1.3) if name == "gilded_filigree" else (2.4, -4, 1.6)
    bpy.ops.object.camera_add(location=target+Vector(direction)*extent)
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.55*extent
    for pos, energy, width in (
        ((-2,-3,4), 340, 1.8), ((3,-1,2), 130, 2.2), ((1,3,3.5), 350, 1.5)
    ):
        bpy.ops.object.light_add(type="AREA", location=target+Vector(pos)*extent)
        light = bpy.context.object
        light.rotation_euler = (target-light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = energy*extent**2
        light.data.shape = "DISK"
        light.data.size = width*extent
    scene = bpy.context.scene
    scene.camera = camera
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .22
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    dest = ROOT/"renders"/"branching"/f"{identifier}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(dest)
    start = perf_counter()
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples, 4 threads", flush=True)
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-start:.3f}s)", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=STYLES)
    parser.add_argument("--preview", choices=STYLES)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--depth", type=int)
    parser.add_argument("--forks", type=int)
    parser.add_argument("--size", type=int, default=384)
    parser.add_argument("--samples", type=int, default=16)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128 <= args.size <= 512 or not 1 <= args.samples <= 32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only != args.preview:
        parser.error("Choose the same asset for --only and --preview")
    overrides = {key: getattr(args, key) for key in ("seed", "depth", "forks")
                 if getattr(args, key) is not None}
    if overrides and not args.only:
        parser.error("Parameter overrides require --only")
    if args.seed is not None and not 0 <= args.seed <= 2**32-1:
        parser.error("Seed must be an unsigned 32-bit integer")
    names = (args.only,) if args.only else tuple(STYLES)
    specs = {name: {"seed": 17, "depth": STYLES[name].depth,
                    "forks": STYLES[name].forks, **overrides} for name in names}
    for name, spec in specs.items():
        try:
            n = predicted_count(spec["forks"], spec["depth"])
        except ValueError as exc:
            parser.error(str(exc))
        if n > MAX_BRANCHES:
            parser.error(f"Predicted {n} branches exceeds budget {MAX_BRANCHES}")
        print(f"Planned {name}: {n} branches", flush=True)
    ids = {name: name+''.join(f"-{key}{value}" for key, value in sorted(overrides.items()))
           for name in names}
    assets, manifests = ROOT/"assets"/"branching", ROOT/"manifests"/"branching"
    assets.mkdir(parents=True, exist_ok=True)
    manifests.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    for i, name in enumerate(names, 1):
        tick = perf_counter()
        identifier = ids[name]
        print(f"[{i}/{len(names)}] Building {identifier}...", flush=True)
        obj, report = build(name, identifier, specs[name])
        blend, glb = assets/f"{identifier}.blend", assets/f"{identifier}.glb"
        save_blend(blend)
        export_glb(glb)
        report.update({"name": identifier, "parameters": specs[name],
                       "blend_bytes": blend.stat().st_size, "glb_bytes": glb.stat().st_size,
                       "boundary_model": "overlapping capped branches"})
        (manifests/f"{identifier}.json").write_text(json.dumps(report, indent=2)+"\n")
        eta = (perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['branches']} branches, {report['vertices']} vertices, "
              f"{perf_counter()-tick:.3f}s, export ETA {eta:.1f}s", flush=True)
    if args.preview:
        name = args.preview
        obj, _ = build(name, ids[name], specs[name])
        preview(obj, ids[name], name, args.size, args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s", flush=True)


if __name__ == "__main__":
    main()

"""Export reference involute gears and a static mating pair."""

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
from morphogenesis.mechanics.gears import Gear, gear_mesh, pair_layout
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend, export_glb

PRESETS = {
    "pinion": (Gear(teeth=20, width=.32),),
    "spur_gear": (Gear(teeth=32, width=.4),),
    "large_gear": (Gear(teeth=48, width=.48),),
    "gear_pair": (Gear(teeth=20, width=.36), Gear(teeth=40, width=.36)),
}
FINISH = {
    "brass": ((.65,.35,.095), .84, .28),
    "steel": ((.47,.55,.65), .87, .3),
    "bronze": ((.49,.20,.085), .84, .32),
    "floor": ((.11,.125,.15), 0., .85),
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


def build(name, identifier, gears):
    clear_scene()
    placement = pair_layout(*gears) if len(gears) == 2 else None
    report = {"name": identifier, "parts": [], "placement": placement,
              "contact_certified": False}
    objects = []
    for i,g in enumerate(gears):
        v,f = gear_mesh(g)
        topology = analyze_topology(v,f)
        if not (topology["closed"] and topology["orientable"] and topology["manifold"]
                and topology["connected_components"] == 1
                and topology["euler_characteristic"] == 0):
            raise ValueError("Invalid gear topology")
        obj = create_mesh(f"{identifier}_{i+1}" if placement else identifier,v,f)
        finish = ("brass","steel")[i] if placement else {
            "pinion":"brass","spur_gear":"steel","large_gear":"bronze"}[name]
        obj.data.materials.append(material(finish))
        # Keep all geometric faces flat: the sampled tooth outline is the
        # reference surface, and the annulus must not acquire curved normals.
        if i == 1:
            obj.location.x = placement["center_distance"]
            obj.rotation_euler.z = placement["second_phase"]
        objects.append(obj)
        report["parts"].append({
            "name":obj.name, "parameters":asdict(g),
            "radii":{"pitch":g.pitch,"base":g.base,"root":g.root,
                     "outer":g.outer,"bore":g.bore},
            "pitch_tooth_thickness":g.pitch_thickness,
            "topology":topology, "translation":list(obj.location),
            "rotation_z":obj.rotation_euler.z,
        })
    bpy.context.view_layer.update()
    return objects, report


def preview(objects, identifier, size, samples):
    points = [obj.matrix_world @ Vector(p) for obj in objects for p in obj.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    target = (lo+hi)/2
    extent = max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=100*extent, location=(0,0,lo.z-.012))
    bpy.context.object.data.materials.append(material("floor"))
    bpy.ops.object.camera_add(location=target+Vector((.9,-2.4,4))*extent)
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.35*extent
    for pos, power, width in (
        ((-2,-3,4), 420,2.), ((3,-1,2),160,2.4), ((1,3,3.5),400,1.6)
    ):
        bpy.ops.object.light_add(type="AREA", location=target+Vector(pos)*extent)
        light = bpy.context.object
        light.rotation_euler = (target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy = power*extent**2
        light.data.shape = "DISK"
        light.data.size = width*extent
    scene = bpy.context.scene
    scene.camera = camera
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .24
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
    dest = ROOT/"renders"/"mechanics"/f"{identifier}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(dest)
    start = perf_counter()
    print(f"Rendering ONE preview: {size}x{size}, {samples} samples, 4 CPU threads",flush=True)
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-start:.3f}s)",flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",choices=PRESETS)
    parser.add_argument("--preview",choices=PRESETS)
    parser.add_argument("--teeth",type=int)
    parser.add_argument("--module",type=float)
    parser.add_argument("--pressure-angle",type=float)
    parser.add_argument("--width",type=float)
    parser.add_argument("--bore-ratio",type=float)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128 <= args.size <= 512 or not 1 <= args.samples <= 32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only != args.preview:
        parser.error("Select the same asset for --preview and --only")
    overrides = {key:getattr(args,key) for key in
                 ("teeth","module","pressure_angle","width","bore_ratio")
                 if getattr(args,key) is not None}
    if overrides and (not args.only or args.only == "gear_pair"):
        parser.error("Parameter overrides require --only with an individual gear")
    names = (args.only,) if args.only else tuple(PRESETS)
    specs = {}
    for name in names:
        try:
            specs[name] = tuple(Gear(**{**asdict(g),**overrides}) for g in PRESETS[name])
        except ValueError as exc:
            parser.error(str(exc))
    ids = {name:name+''.join(f"-{k.replace('_','-')}{v}" for k,v in sorted(overrides.items()))
           for name in names}
    assets,manifests = ROOT/"assets"/"mechanics",ROOT/"manifests"/"mechanics"
    assets.mkdir(parents=True, exist_ok=True)
    manifests.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    for i,name in enumerate(names,1):
        identifier = ids[name]
        print(f"[{i}/{len(names)}] Building {identifier}...",flush=True)
        tick = perf_counter()
        objects,report = build(name,identifier,specs[name])
        blend,glb = assets/f"{identifier}.blend",assets/f"{identifier}.glb"
        save_blend(blend)
        export_glb(glb)
        report.update({"blend_bytes":blend.stat().st_size,"glb_bytes":glb.stat().st_size})
        (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
        eta = (perf_counter()-start)/i*(len(names)-i)
        n = sum(p["topology"]["vertices"] for p in report["parts"])
        print(f"[{i}/{len(names)}] {len(objects)} parts, {n} vertices, "
              f"{perf_counter()-tick:.3f}s, export ETA {eta:.1f}s",flush=True)
    if args.preview:
        name = args.preview
        objects,_ = build(name,ids[name],specs[name])
        preview(objects,ids[name],args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__ == "__main__":
    main()

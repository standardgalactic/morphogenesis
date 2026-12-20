"""Export cellular lantern shells and optionally render one lit preview."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.geometry.lanterns import LANTERNS, lantern_mesh
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend, export_glb

FINISHES = {
    "honeycomb": (0.36,0.17,0.064),
    "helical_diamond": (0.08,0.29,0.26),
    "orbital": (0.36,0.39,0.47),
    "square_grid": (0.18,0.12,0.07),
}


def material(name,color,metallic=0,roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color,1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color,1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat


def build(name):
    spec = LANTERNS[name]
    vertices,faces = lantern_mesh(spec)
    report = analyze_topology(vertices,faces)
    if not (report["closed"] and report["orientable"] and
            report["connected_components"] == 1 and
            report["genus"] == spec.columns*spec.rows+1):
        raise ValueError(f"Invalid shell: {name}")
    clear_scene()
    obj = create_mesh(name,vertices,faces)
    obj.data.materials.append(material(name+"_finish",FINISHES[name],0.45,0.35))
    obj["parameters"] = json.dumps(asdict(spec),sort_keys=True)
    sheet_faces = 24*spec.columns*spec.rows+12*spec.columns
    for poly in obj.data.polygons:
        poly.use_smooth = poly.index < 2*sheet_faces
    return report


def render(name,size,samples):
    spec = LANTERNS[name]
    scale = spec.height
    bpy.ops.mesh.primitive_plane_add(size=100*scale,location=(0,0,-0.002))
    bpy.context.object.data.materials.append(material("Studio floor",(0.30,0.28,0.24),0,0.85))
    bpy.ops.object.light_add(type="POINT",location=(0,0,scale*0.32))
    lamp = bpy.context.object
    lamp.name = "Internal lamp"
    lamp.data.energy = 95*scale**2
    lamp.data.color = (1.0,0.55,0.22)
    lamp.data.shadow_soft_size = 0.025*scale

    target = Vector((0,0,scale*0.3))
    bpy.ops.object.camera_add(location=target+Vector((2.5,-3.1,2.7))*scale)
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.9*scale

    bpy.ops.object.light_add(type="AREA",location=(-2*scale,-2*scale,3*scale))
    fill = bpy.context.object
    fill.data.energy = 12*scale**2
    fill.data.size = 2*scale
    fill.rotation_euler = (target-fill.location).to_track_quat("-Z","Y").to_euler()

    scene = bpy.context.scene
    scene.camera = camera
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.025
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    output = ROOT/"renders"/"lanterns"/f"{name}-{size}-s{samples}.png"
    output.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath = str(output)
    print(f"Rendering ONE preview: {size}x{size}, {samples} samples, 4 CPU threads",flush=True)
    tick = perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {output.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only",choices=LANTERNS)
    parser.add_argument("--preview",choices=LANTERNS)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128 <= args.size <= 512 or not 1 <= args.samples <= 32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only != args.preview:
        parser.error("Choose the same asset for --only and --preview")
    names = (args.only,) if args.only else tuple(LANTERNS)
    assets = ROOT/"assets"/"lanterns"
    manifest = ROOT/"manifests"/"lanterns"/(f"{args.only}.json" if args.only else "catalogue.json")
    assets.mkdir(parents=True,exist_ok=True)
    manifest.parent.mkdir(parents=True,exist_ok=True)
    start = perf_counter()
    reports = []
    for i,name in enumerate(names,1):
        tick = perf_counter()
        print(f"[{i}/{len(names)}] Generating {name}...",flush=True)
        report = build(name)
        blend,glb = assets/f"{name}.blend",assets/f"{name}.glb"
        save_blend(blend)
        export_glb(glb)
        reports.append({"name":name,"parameters":asdict(LANTERNS[name]),**report,
                        "apertures":LANTERNS[name].columns*LANTERNS[name].rows,
                        "blend_bytes":blend.stat().st_size,"glb_bytes":glb.stat().st_size})
        manifest.write_text(json.dumps(reports,indent=2)+"\n")
        eta = (perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['vertices']} vertices, "
              f"genus={report['genus']}, {perf_counter()-tick:.3f}s, export ETA {eta:.1f}s",flush=True)
    if args.preview:
        build(args.preview)
        render(args.preview,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__ == "__main__":
    main()

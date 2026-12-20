"""Export botanical forms and render one optional studio preview."""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.geometry.phyllotaxis import BOTANICAL, GOLDEN_ANGLE
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend, export_glb

COLORS = {
    "stem":(0.11,0.19,0.08), "jade":(0.09,0.31,0.18),
    "lime":(0.21,0.46,0.16), "young":(0.44,0.64,0.22),
    "wood":(0.12,0.055,0.021), "scale":(0.32,0.15,0.055),
    "scale_dark":(0.21,0.087,0.025), "receptacle":(0.19,0.13,0.046),
    "seed":(0.24,0.10,0.024), "seed_dark":(0.10,0.045,0.012),
    "petal":(0.96,0.52,0.035), "green_core":(0.065,0.14,0.06),
    "bract":(0.22,0.37,0.12), "bract_light":(0.42,0.52,0.15),
}
VIEW = {
    "jade_rosette":(2.3,-3,3.2),
    "pinecone":(2.6,-3,1.9),
    "sunflower":(1.8,-2.3,4.4),
    "spherical_bud":(2.6,-3,2),
}


def material(name,color,roughness=0.55):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*color,1)
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color,1)
    shader.inputs["Roughness"].default_value = roughness
    return result


def build(name,asset=None,identifier=None):
    asset = BOTANICAL[name]() if asset is None else asset
    report = analyze_topology(asset.vertices,asset.faces)
    if not (report["closed"] and report["orientable"] and
            report["connected_components"]==asset.organs+1 and
            report["euler_characteristic"]==2*(asset.organs+1)):
        raise ValueError(f"Invalid component topology: {name}")
    clear_scene()
    obj = create_mesh(identifier or name,asset.vertices,asset.faces)
    names = sorted(set(asset.materials))
    for key in names:
        obj.data.materials.append(material(key,COLORS[key],0.42 if key in
                                           ("jade","lime","young","bract","bract_light") else 0.62))
    slots = {name:i for i,name in enumerate(names)}
    for poly,key in zip(obj.data.polygons,asset.materials):
        poly.material_index = slots[key]
        poly.use_smooth = True
    obj["golden_angle_degrees"] = GOLDEN_ANGLE*180/3.141592653589793
    obj["organ_count"] = asset.organs
    return obj,{**report,"organs":asset.organs}


def render(name,obj,size,samples,identifier=None,folder="phyllotaxis"):
    corners = [Vector(x) for x in obj.bound_box]
    lo = Vector(tuple(min(v[i] for v in corners) for i in range(3)))
    hi = Vector(tuple(max(v[i] for v in corners) for i in range(3)))
    target = (lo+hi)/2
    extent = max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=extent*100,location=(0,0,lo.z-0.005))
    bpy.context.object.data.materials.append(material("Ground",(0.16,0.18,0.16),0.86))
    bpy.ops.object.camera_add(location=target+Vector(VIEW[name])*extent)
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.48*extent
    for label,pos,power,width in (
        ("Key",(-2,-3,4),300,2.0),
        ("Fill",(3,-1,2),120,2.5),
        ("Rim",(1,3,3.5),320,1.6)
    ):
        bpy.ops.object.light_add(type="AREA",location=target+Vector(pos)*extent)
        light = bpy.context.object
        light.name = label
        light.rotation_euler = (target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy = power*extent**2
        light.data.shape = "DISK"
        light.data.size = width*extent
    scene = bpy.context.scene
    scene.camera = camera
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.20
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
    dest = ROOT/"renders"/folder/f"{identifier or name}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath = str(dest)
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples, 4 threads",flush=True)
    tick = perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only",choices=BOTANICAL)
    parser.add_argument("--preview",choices=BOTANICAL)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128 <= args.size <= 512 or not 1 <= args.samples <= 32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only != args.preview:
        parser.error("Choose the same asset for --only and --preview")
    names = (args.only,) if args.only else tuple(BOTANICAL)
    assets = ROOT/"assets"/"phyllotaxis"
    manifest = ROOT/"manifests"/"phyllotaxis"/(f"{args.only}.json" if args.only else "catalogue.json")
    assets.mkdir(parents=True,exist_ok=True)
    manifest.parent.mkdir(parents=True,exist_ok=True)
    start = perf_counter()
    reports = []
    for i,name in enumerate(names,1):
        tick = perf_counter()
        print(f"[{i}/{len(names)}] Generating {name}...",flush=True)
        obj,report = build(name)
        blend,glb = assets/f"{name}.blend",assets/f"{name}.glb"
        save_blend(blend)
        export_glb(glb)
        reports.append({"name":name,**report,"blend_bytes":blend.stat().st_size,
                        "glb_bytes":glb.stat().st_size})
        manifest.write_text(json.dumps(reports,indent=2)+"\n")
        eta = (perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['vertices']} vertices, "
              f"{report['organs']} organs, {perf_counter()-tick:.3f}s, export ETA {eta:.1f}s",flush=True)
    if args.preview:
        obj,_ = build(args.preview)
        render(args.preview,obj,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__ == "__main__":
    main()

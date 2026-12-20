"""Export mineral-inspired meshes and render one optional studio preview."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.geometry.crystals import MINERALS
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend,export_glb

# linear RGB, metallic, roughness, transmission
MATERIALS={
    "matrix":((0.12,0.11,0.14),0,0.85,0),
    "matrix_light":((0.24,0.22,0.25),0,0.80,0),
    "amethyst_base":((0.26,0.13,0.39),0.08,0.24,0.18),
    "amethyst_body":((0.17,0.035,0.37),0.10,0.19,0.32),
    "amethyst_tip":((0.34,0.11,0.64),0.07,0.15,0.40),
    "quartz_base":((0.42,0.48,0.53),0,0.27,0.30),
    "quartz_body":((0.72,0.83,0.88),0,0.14,0.66),
    "quartz_tip":((0.84,0.91,0.96),0,0.10,0.84),
    "metal_0":((0.54,0.24,0.08),0.88,0.22,0),
    "metal_1":((0.10,0.38,0.42),0.90,0.23,0),
    "metal_2":((0.15,0.11,0.42),0.90,0.24,0),
    "metal_3":((0.48,0.10,0.33),0.86,0.24,0),
    "metal_4":((0.58,0.43,0.12),0.90,0.23,0),
    "silver":((0.72,0.75,0.80),0.93,0.25,0),
    "ground":((0.105,0.12,0.14),0,0.85,0),
}


def material(key):
    color,metallic,roughness,transmission=MATERIALS[key]
    m=bpy.data.materials.new(key)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metallic
    shader.inputs["Roughness"].default_value=roughness
    shader.inputs["Transmission Weight"].default_value=transmission
    shader.inputs["IOR"].default_value=1.54
    return m


def build(name):
    asset=MINERALS[name]()
    report=analyze_topology(asset.vertices,asset.faces)
    if not (report["closed"] and report["orientable"] and
            report["connected_components"]==asset.components and
            report["euler_characteristic"]==2*asset.components):
        raise ValueError(f"Invalid component boundary: {name}")
    clear_scene()
    obj=create_mesh(name,asset.vertices,asset.faces)
    names=sorted(set(asset.materials))
    for key in names:
        obj.data.materials.append(material(key))
    indices={key:i for i,key in enumerate(names)}
    for polygon,key in zip(obj.data.polygons,asset.materials):
        polygon.use_smooth=False
        polygon.material_index=indices[key]
    return obj,report


def render(name,obj,size,samples):
    points=[Vector(x) for x in obj.bound_box]
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    target=(lo+hi)/2
    extent=max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=extent*100,location=(0,0,lo.z-0.006))
    bpy.context.object.data.materials.append(material("ground"))
    direction=(2.5,-3.1,2.0) if "cluster" in name else (2.2,-2.8,3.9)
    bpy.ops.object.camera_add(location=target+Vector(direction)*extent)
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=1.48*extent
    for label,pos,power,width,color in (
        ("Key",(-2,-3,4),450,1.7,(0.95,0.94,1.0)),
        ("Fill",(3,-1,2),160,2.2,(0.75,0.88,1.0)),
        ("Rim",(1,3,3.5),500,1.25,(1.0,0.82,0.64)),
    ):
        bpy.ops.object.light_add(type="AREA",location=target+Vector(pos)*extent)
        light=bpy.context.object
        light.name=label
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power*extent**2
        light.data.shape="DISK"
        light.data.size=width*extent
        light.data.color=color
    scene=bpy.context.scene
    scene.camera=camera
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.25
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.max_bounces=6
    scene.cycles.transmission_bounces=4
    scene.cycles.use_denoising=False
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_x=size
    scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    dest=ROOT/"renders"/"crystals"/f"{name}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(dest)
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples, 4 threads",flush=True)
    tick=perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--only",choices=MINERALS)
    parser.add_argument("--preview",choices=MINERALS)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=24)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only!=args.preview:
        parser.error("Choose the same asset for --only and --preview")
    names=(args.only,) if args.only else tuple(MINERALS)
    assets=ROOT/"assets"/"crystals"
    manifest=ROOT/"manifests"/"crystals"/(f"{args.only}.json" if args.only else "catalogue.json")
    assets.mkdir(parents=True,exist_ok=True)
    manifest.parent.mkdir(parents=True,exist_ok=True)
    start=perf_counter()
    reports=[]
    for i,name in enumerate(names,1):
        tick=perf_counter()
        print(f"[{i}/{len(names)}] Generating {name}...",flush=True)
        obj,report=build(name)
        blend,glb=assets/f"{name}.blend",assets/f"{name}.glb"
        save_blend(blend)
        export_glb(glb)
        reports.append({"name":name,**report,"blend_bytes":blend.stat().st_size,
                        "glb_bytes":glb.stat().st_size})
        manifest.write_text(json.dumps(reports,indent=2)+"\n")
        eta=(perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['vertices']} vertices, "
              f"{report['connected_components']} components, {perf_counter()-tick:.3f}s, "
              f"export ETA {eta:.1f}s",flush=True)
    if args.preview:
        obj,_=build(args.preview)
        render(args.preview,obj,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

"""Export closed scalar-field sculptures and optionally one studio render."""

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.geometry.implicit import IMPLICIT_FORMS,implicit_mesh
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend,export_glb

COLORS={
    "gyroid_orb":(0.16,0.38,0.42),
    "schwarz_orb":(0.77,0.65,0.42),
    "diamond_orb":(0.38,0.21,0.52),
    "gyroid_cube":(0.62,0.29,0.13),
}


def material(name,color,metallic,roughness):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metallic
    shader.inputs["Roughness"].default_value=roughness
    return mat


def build(name,spec):
    vertices,faces=implicit_mesh(spec)
    report=analyze_topology(vertices,faces)
    if not(report["closed"] and report["orientable"]):
        raise ValueError(f"Nonmanifold extracted boundary: {name}")
    clear_scene()
    obj=create_mesh(name,vertices,faces)
    obj.data.materials.append(material(name,COLORS[name],0.5,0.3))
    obj["parameters"]=json.dumps(asdict(spec),sort_keys=True)
    for poly in obj.data.polygons:
        poly.use_smooth=True
    return obj,report


def preview(obj,name,spec,size,samples):
    scale=2*spec.radius
    target=Vector((0,0,0))
    zmin=min(v.co.z for v in obj.data.vertices)
    bpy.ops.mesh.primitive_plane_add(size=scale*100,location=(0,0,zmin-0.005))
    bpy.context.object.data.materials.append(material("Studio",(0.12,0.15,0.17),0,0.85))
    bpy.ops.object.camera_add(location=Vector((2.4,-3.2,2.1))*scale)
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale*(1.9 if spec.clip=="cube" else 1.5)
    for label,pos,power,width in (
        ("Key",(-2,-3,4),380,2.0),
        ("Fill",(3,-1,2),90,2.5),
        ("Rim",(1,3,3.5),420,1.6)
    ):
        bpy.ops.object.light_add(type="AREA",location=Vector(pos)*scale)
        light=bpy.context.object
        light.name=label
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power*scale**2
        light.data.shape="DISK"
        light.data.size=width*scale
    scene=bpy.context.scene
    scene.camera=camera
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.12
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=False
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_x=size
    scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    dest=ROOT/"renders"/"implicit"/f"{name}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(dest)
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples, 4 threads",flush=True)
    tick=perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--only",choices=IMPLICIT_FORMS)
    parser.add_argument("--preview",choices=IMPLICIT_FORMS)
    parser.add_argument("--resolution",type=int)
    parser.add_argument("--band",type=float)
    parser.add_argument("--period",type=float)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only!=args.preview:
        parser.error("Choose the same asset for --only and --preview")
    names=(args.only,) if args.only else tuple(IMPLICIT_FORMS)
    try:
        overrides={key:value for key,value in (
            ("resolution",args.resolution),("band",args.band),("period",args.period)
        ) if value is not None}
        specs={name:replace(IMPLICIT_FORMS[name],**overrides) for name in names}
    except ValueError as error:
        parser.error(str(error))
    assets=ROOT/"assets"/"implicit"
    manifests=ROOT/"manifests"/"implicit"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    start=perf_counter()
    identifiers={name:f"{name}-n{spec.resolution}"
                 + (f"-b{spec.band}" if args.band is not None else "")
                 + (f"-p{spec.period}" if args.period is not None else "")
                 for name,spec in specs.items()}
    reports=[]
    for i,name in enumerate(names,1):
        spec=specs[name]
        tick=perf_counter()
        identifier=identifiers[name]
        print(f"[{i}/{len(names)}] Extracting {identifier}: {spec.resolution**3} cells",flush=True)
        obj,report=build(name,spec)
        blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
        save_blend(blend)
        export_glb(glb)
        reports.append({"name":identifier,"parameters":asdict(spec),**report,
                        "blend_bytes":blend.stat().st_size,"glb_bytes":glb.stat().st_size})
        (manifests/f"{identifier}.json").write_text(json.dumps(reports[-1],indent=2)+"\n")
        eta=(perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['vertices']} vertices, {report['faces']} triangles, "
              f"components={report['connected_components']}, genus={report['genus']}, "
              f"{perf_counter()-tick:.3f}s, export ETA {eta:.1f}s",flush=True)
    if args.preview:
        spec=specs[args.preview]
        obj,_=build(args.preview,spec)
        preview(obj,identifiers[args.preview],spec,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

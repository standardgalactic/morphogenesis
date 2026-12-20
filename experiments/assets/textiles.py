"""Export woven and braided assets, with a bounded optional preview."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from mathutils import Vector
from morphogenesis.geometry.textiles import TEXTILES,panel,woven_shell,braid
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend,export_glb

FINISH={
    "linen":((0.68,0.57,0.37),0,0.76),
    "ochre":((0.35,0.14,0.043),0,0.68),
    "indigo":((0.045,0.12,0.29),0,0.65),
    "rattan_light":((0.62,0.36,0.14),0,0.5),
    "rattan_dark":((0.35,0.18,0.055),0,0.56),
    "copper":((0.64,0.25,0.085),0.75,0.27),
    "teal":((0.06,0.36,0.34),0.65,0.30),
    "silver":((0.62,0.68,0.72),0.87,0.24),
    "ground":((0.12,0.14,0.15),0,0.85),
}


def material(name):
    color,metal,rough=FINISH[name]
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metal
    shader.inputs["Roughness"].default_value=rough
    return mat


def build(identifier,generate):
    asset=generate()
    report=analyze_topology(asset.vertices,asset.faces)
    if not(report["closed"] and report["orientable"] and report["manifold"] and
           report["connected_components"]==asset.strands and
           report["euler_characteristic"]==2*(asset.strands-asset.loops)):
        raise ValueError(f"Invalid strand boundary: {identifier}")
    clear_scene()
    obj=create_mesh(identifier,asset.vertices,asset.faces)
    names=sorted(set(asset.materials))
    for key in names:
        obj.data.materials.append(material(key))
    slots={key:i for i,key in enumerate(names)}
    for poly,key in zip(obj.data.polygons,asset.materials):
        poly.material_index=slots[key]
        poly.use_smooth=len(poly.vertices)==4
    report.update({"strands":asset.strands,"closed_loops":asset.loops})
    return obj,report


def preview(obj,identifier,kind,size,samples):
    pts=[Vector(x) for x in obj.bound_box]
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    target=(lo+hi)/2
    extent=max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=100*extent,location=(0,0,lo.z-0.006))
    bpy.context.object.data.materials.append(material("ground"))
    direction=(2.6,-3.2,1.8) if kind=="woven_shell" else (1.9,-2.5,4.5)
    bpy.ops.object.camera_add(location=target+Vector(direction)*extent)
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=1.62*extent
    for pos,power,width in (
        ((-2,-3,4),360,1.8),((3,-1,2),110,2.2),((1,3,3.5),350,1.5)
    ):
        bpy.ops.object.light_add(type="AREA",location=target+Vector(pos)*extent)
        light=bpy.context.object
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power*extent**2
        light.data.shape="DISK"
        light.data.size=width*extent
    scene=bpy.context.scene
    scene.camera=camera
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.16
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
    dest=ROOT/"renders"/"textiles"/f"{identifier}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(dest)
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples, 4 threads",flush=True)
    tick=perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--only",choices=TEXTILES)
    parser.add_argument("--preview",choices=TEXTILES)
    for arg in ("count","stakes","rows","turns","strands"):
        parser.add_argument("--"+arg,type=int)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only!=args.preview:
        parser.error("Choose the same asset for --only and --preview")
    overrides={key:getattr(args,key) for key in ("count","stakes","rows","turns","strands")
               if getattr(args,key) is not None}
    defaults={"plain_weave":{"count":12},"twill_weave":{"count":12},
              "woven_shell":{"stakes":24,"rows":9},"braided_ring":{"turns":5,"strands":3}}
    if overrides and (not args.only or not set(overrides)<=set(defaults[args.only])):
        parser.error("Parameter overrides require a matching --only preset")
    names=(args.only,) if args.only else tuple(TEXTILES)
    specs={name:{**defaults[name],**overrides} for name in names}
    assets=ROOT/"assets"/"textiles"
    manifests=ROOT/"manifests"/"textiles"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)

    def generator(name):
        p=specs[name]
        if name.endswith("_weave"):
            return lambda:panel(name.split("_")[0],**p)
        if name=="woven_shell":
            return lambda:woven_shell(**p)
        return lambda:braid(**p)

    identifiers={name:name+"".join(f"-{key}{v}" for key,v in sorted(overrides.items()))
                 for name in names}
    start=perf_counter()
    for i,name in enumerate(names,1):
        identifier=identifiers[name]
        tick=perf_counter()
        print(f"[{i}/{len(names)}] Building {identifier}...",flush=True)
        obj,report=build(identifier,generator(name))
        blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
        save_blend(blend)
        export_glb(glb)
        report.update({"name":identifier,"parameters":specs[name],
                       "blend_bytes":blend.stat().st_size,"glb_bytes":glb.stat().st_size})
        (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
        eta=(perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {report['vertices']} vertices, "
              f"{report['strands']} strands, {perf_counter()-tick:.3f}s, export ETA {eta:.1f}s",flush=True)
    if args.preview:
        name=args.preview
        obj,_=build(identifiers[name],generator(name))
        preview(obj,identifiers[name],name,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

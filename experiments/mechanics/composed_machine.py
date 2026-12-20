"""Render a compiled machine package, independently of its motion generators."""
import argparse
import json
from pathlib import Path
import re
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend
from morphogenesis.backends.mechanical_scene import FINISH,ORRERY_FINISH,material,preview,export_animation
from morphogenesis.mechanics.gltf_animation import synchronized_clip


def build(package):
    name,plan,parts=package["name"],package["plan"],package["parts"]
    if (package["version"]!=1 or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}",name)
            or not 2<=plan["keys"]<=241 or not 12<=plan["fps"]<=60
            or not 1<=len(parts)<=120 or sum(len(p["vertices"]) for p in parts)>100000
            or sum(len(p["faces"]) for p in parts)>100000):
        raise ValueError("Unsupported machine package")
    clear_scene()
    scene=bpy.context.scene
    scene.frame_start,scene.frame_end=1,plan["keys"]
    scene.render.fps=plan["fps"]
    scene.render.fps_base=1.
    scene.use_preview_range=False
    mats,objects,expected={},[],set()
    names=set()
    for p in parts:
        tracks=p["tracks"]
        if (p["name"] in names or not re.fullmatch(r"[a-z][a-z0-9_]{0,60}",p["name"])
                or not set(tracks)<={"rotation","translation"}
                or len(p["poses"])!=(plan["keys"] if tracks else 1)):
            raise ValueError("Invalid part name or animation")
        names.add(p["name"])
        obj=create_mesh(p["name"],p["vertices"],p["faces"])
        obj.rotation_mode="XYZ"
        finish=p["finish"]
        if finish not in mats:
            if finish in FINISH:
                mats[finish]=material(finish)
            elif finish in ORRERY_FINISH:
                mats[finish]=material(finish,ORRERY_FINISH)
            else:
                raise ValueError(f"Unknown finish: {finish}")
        obj.data.materials.append(mats[finish])
        for poly in obj.data.polygons:
            if p["kind"]=="sphere" or (p["kind"]=="cylinder" and len(poly.vertices)==4):
                poly.use_smooth=True
        for i,pose in enumerate(p["poses"],1):
            obj.location=pose[:3]
            obj.rotation_euler.z=pose[3]
            if "translation" in tracks:
                obj.keyframe_insert(data_path="location",frame=i)
            if "rotation" in tracks:
                obj.keyframe_insert(data_path="rotation_euler",index=2,frame=i)
        if tracks:
            for curve in obj.animation_data.action.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation="LINEAR"
        expected.update((obj.name,t) for t in tracks)
        objects.append(obj)
    error=0.
    for frame in range(1,plan["keys"]+1):
        scene.frame_set(frame)
        for obj,p in zip(objects,parts):
            pose=p["poses"][frame-1 if p["tracks"] else 0]
            error=max(error,max(abs(a-b) for a,b in zip(pose[:3],obj.location)),
                      abs(pose[3]-obj.rotation_euler.z))
    if error>1e-5:
        raise ValueError(f"Blender pose residual exceeds tolerance: {error}")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,expected,error


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package",type=Path)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=512)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32 or args.package.stat().st_size>32*1024*1024:
        parser.error("Package or preview budget exceeded")
    start=perf_counter()
    pkg=json.loads(args.package.read_text())
    print(f"Loading {pkg['name']}: {len(pkg['parts'])} parts, {pkg['plan']['keys']} keys",flush=True)
    objects,expected,error=build(pkg)
    print(f"Blender keys verified in {perf_counter()-start:.3f}s",flush=True)
    assets=ROOT/"assets/mechanics"
    manifests=ROOT/"manifests/mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    name=pkg["name"]
    blend,glb=assets/f"{name}.blend",assets/f"{name}.glb"
    save_blend(blend)
    export_animation(glb)
    report=synchronized_clip(glb,expected,pkg["plan"]["duration_seconds"],len(objects),name="Machine cycle")
    print(f"Export: {report}, key residual {error:.3e}",flush=True)
    (manifests/f"{name}.export.json").write_text(json.dumps(
        dict(glb_validation=report,key_residual=error,glb_bytes=glb.stat().st_size,
             blend_bytes=blend.stat().st_size),indent=2)+"\n")
    if args.preview:
        preview(objects,name,args.size,args.samples,False)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

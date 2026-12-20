"""Reference geared bench assemblies with bounded previews and animation."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from morphogenesis.backends.mechanical_scene import FINISH,material,preview
from morphogenesis.mechanics.assembly import (
    assembly, mesh_for, exploded_position, part_angle
)
from morphogenesis.mechanics.kinematics import animation_plan, interference_sample
from morphogenesis.mechanics.gltf_animation import merge_rotor_clips,read_glb
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend
from morphogenesis.backends.mechanical_scene import export_animation
from morphogenesis.mechanics.gltf_animation import validate_glb

PRESETS={
    "bench_transmission":((20,40),False),
    "bench_train":((20,30,40),False),
    "exploded_transmission":((20,40),True),
}


def build(identifier,rotors,parts,exploded,plan):
    clear_scene()
    scene=bpy.context.scene
    scene.frame_start=1
    scene.frame_end=plan["frame_end"] if plan else 1
    scene.render.fps=24
    scene.render.fps_base=1.
    scene.use_preview_range=False
    mats={}
    objects=[]
    reports=[]
    moving=[]
    for part in parts:
        v,f=mesh_for(part,rotors)
        report=analyze_topology(v,f)
        expected=2 if part.kind in ("base","shaft") else 0
        if not(report["closed"] and report["manifold"] and report["orientable"]
               and report["connected_components"]==1 and report["euler_characteristic"]==expected):
            raise ValueError(f"Invalid topology: {part.name}")
        obj=create_mesh(f"{identifier}_{part.name}",v,f)
        obj.location=exploded_position(part) if exploded else part.position
        obj.rotation_mode="XYZ"
        obj.rotation_euler.z=part_angle(part,rotors,0.)
        key=f"gear{part.rotor}" if part.kind=="gear" else part.kind
        if key not in mats:
            mats[key]=material(key)
        obj.data.materials.append(mats[key])
        if part.kind=="shaft":
            for poly in obj.data.polygons:
                poly.use_smooth=len(poly.vertices)==4
        elif part.kind in ("housing","spacer","collar"):
            for poly in obj.data.polygons:
                poly.use_smooth=poly.index%4 in (0,2)
        if plan and part.moving:
            moving.append(obj.name)
            for frame in range(1,plan["frame_end"]+1):
                obj.rotation_euler.z=part_angle(part,rotors,(frame-1)/plan["frames_per_turn"])
                obj.keyframe_insert(data_path="rotation_euler",index=2,frame=frame,group="Rotor")
            for curve in obj.animation_data.action.fcurves:
                for keyframe in curve.keyframe_points:
                    keyframe.interpolation="LINEAR"
        report={"part":asdict(part),"object":obj.name,"export_position":list(obj.location),
                "topology":report}
        reports.append(report)
        objects.append(obj)
    if plan:
        for frame in (1.,1.5,plan["frame_end"]/2,float(plan["frame_end"])):
            k=int(frame)
            scene.frame_set(k,subframe=frame-k)
            for obj,part in zip(objects,parts):
                expected=part_angle(part,rotors,(frame-1)/plan["frames_per_turn"])
                if abs(obj.rotation_euler.z-expected)>1e-4:
                    raise ValueError(f"Unexpected rotation: {part.name}")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,reports,moving


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",choices=PRESETS)
    parser.add_argument("--preview",choices=PRESETS)
    parser.add_argument("--teeth",nargs="+",type=int)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.only!=args.preview:
        parser.error("Choose the same preset for --only and --preview")
    if args.teeth and not args.only:
        parser.error("Custom tooth counts require --only")
    names=(args.only,) if args.only else tuple(PRESETS)
    specs={}
    for name in names:
        counts,exploded=PRESETS[name]
        if args.teeth:
            if len(args.teeth)!=len(counts):
                parser.error(f"{name} requires {len(counts)} tooth counts")
            counts=tuple(args.teeth)
        try:
            rotors,parts,interfaces=assembly(counts)
            plan=None if exploded else animation_plan(rotors)
        except ValueError as exc:
            parser.error(str(exc))
        identifier=name+("-teeth"+"x".join(str(n) for n in counts) if args.teeth else "")
        specs[name]=(identifier,rotors,parts,interfaces,exploded,plan)
        print(f"Planned {identifier}: {len(parts)} parts, "
              f"{plan['frame_end'] if plan else 0} animation keys per rotating part",flush=True)
    assets,manifests=ROOT/"assets"/"mechanics",ROOT/"manifests"/"mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    start=perf_counter()
    for i,name in enumerate(names,1):
        identifier,rotors,parts,interfaces,exploded,plan=specs[name]
        tick=perf_counter()
        print(f"[{i}/{len(names)}] Building {identifier}...",flush=True)
        checks=interference_sample(rotors)
        objects,reports,moving=build(identifier,rotors,parts,exploded,plan)
        blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
        save_blend(blend)
        if plan:
            export_animation(glb)
            merge_rotor_clips(glb,moving)
            validation=validate_glb(glb,moving,plan["duration_seconds"])
        else:
            bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",export_animations=False)
            doc,_=read_glb(glb)
            if doc.get("animations"):
                raise ValueError("Unexpected animation in exploded export")
            validation={"clips":0,"rotation_channels":0,"meshes":len(doc["meshes"])}
        if validation["meshes"]!=len(parts):
            raise ValueError("Export did not preserve part identities")
        report={"name":identifier,"exploded":exploded,"parts":reports,"interfaces":interfaces,
                "animation":plan,"glb_validation":validation,
                "gear_pairs_interference_samples":checks,
                "physical_fit_certified":False,"blend_bytes":blend.stat().st_size,
                "glb_bytes":glb.stat().st_size}
        (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
        eta=(perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {len(parts)} parts, {validation['rotation_channels']} rotation tracks, "
              f"{perf_counter()-tick:.3f}s, ETA {eta:.1f}s",flush=True)
    if args.preview:
        identifier,rotors,parts,_,exploded,plan=specs[args.preview]
        objects,_,_=build(identifier,rotors,parts,exploded,plan)
        preview(objects,identifier,args.size,args.samples,exploded)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

"""Export a bounded, animated slider-crank with an optional still preview."""
import argparse
from dataclasses import asdict
import json
from math import hypot
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

import bpy
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.mechanics.reciprocation import (
    SliderCrank, pose, animation_plan, parts, mesh_for, transform,
    animation_targets, interpolation_report, joint_error
)
from morphogenesis.mechanics.gltf_animation import read_glb,write_glb
from experiments.mechanics.kinematics import export_animation
from experiments.mechanics.assembly import material,preview


def synchronized_clip(path, expected, duration, mesh_count, name="Slider crank"):
    """Merge disjoint transform channels from our own generated GLB."""
    doc,tail=read_glb(path)
    clips=doc.get("animations",[])
    if not clips:
        raise ValueError("No animation exported")
    merged={"name":name,"channels":[],"samplers":[]}
    seen=set()
    moving={name for name,_ in expected}
    for clip in clips:
        offset=len(merged["samplers"])
        merged["samplers"].extend(clip["samplers"])
        for channel in clip["channels"]:
            target=channel["target"]
            key=(doc["nodes"][target["node"]]["name"],target["path"])
            if key in seen or key[0] not in moving or key[1] not in ("translation","rotation","scale"):
                raise ValueError(f"Unexpected or duplicate animation channel: {key}")
            seen.add(key)
            if key in expected:
                sampler=clip["samplers"][channel["sampler"]]
                accessor=doc["accessors"][sampler["input"]]
                span=accessor["max"][0]-accessor["min"][0]
                if abs(span-duration)>1e-4 or accessor["count"]<3:
                    raise ValueError(f"Incorrect duration or sampling: {key}")
            merged["channels"].append({**channel,"sampler":channel["sampler"]+offset})
    if not expected<=seen or len(doc.get("meshes",[]))!=mesh_count:
        raise ValueError(f"Export lost parts or tracks: {expected-seen}")
    doc["animations"]=[merged]
    write_glb(path,doc,tail)
    return dict(clips=1,channels=len(seen),required_channels=len(expected),meshes=mesh_count)


def build(identifier,spec,plan):
    clear_scene()
    scene=bpy.context.scene
    scene.frame_start,scene.frame_end=plan["frame_start"],plan["frame_end"]
    scene.render.fps=plan["fps"]
    scene.render.fps_base=1.
    scene.use_preview_range=False
    objects=[]
    reports=[]
    expected=set()
    mats={}
    specs=parts(spec)
    for part in specs:
        v,f=mesh_for(part,spec)
        report=analyze_topology(v,f)
        if not (report["closed"] and report["manifold"] and report["orientable"]
                and report["connected_components"]==1 and report["euler_characteristic"]==2):
            raise ValueError(f"Invalid component boundary: {part.name}")
        obj=create_mesh(identifier+"_"+part.name,v,f)
        obj.rotation_mode="XYZ"
        if part.finish not in mats:
            mats[part.finish]=material(part.finish)
        obj.data.materials.append(mats[part.finish])
        if part.kind=="cylinder":
            for polygon in obj.data.polygons:
                polygon.use_smooth=len(polygon.vertices)==4
        tracks=animation_targets(part)
        for frame in range(1,plan["frame_end"]+1) if tracks else (1,):
            p=pose(spec,(frame-1)/plan["frames_per_turn"])
            obj.location,angle=transform(part,p)
            obj.rotation_euler.z=angle
            if "translation" in tracks:
                obj.keyframe_insert(data_path="location",frame=frame)
            if "rotation" in tracks:
                obj.keyframe_insert(data_path="rotation_euler",index=2,frame=frame)
        if tracks:
            for curve in obj.animation_data.action.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation="LINEAR"
        expected.update((obj.name,track) for track in tracks)
        objects.append(obj)
        reports.append({**asdict(part),"object":obj.name,"topology":report})
    by_name=dict(zip((part.name for part in specs),objects))
    max_gap=0.
    max_key_gap=0.
    for i in range(plan["frames_per_turn"]+1):
        for sub in ((0.,.5) if i<plan["frames_per_turn"] else (0.,)):
            scene.frame_set(i+1,subframe=sub)
            pin,rod,slider=(by_name[k] for k in ("crankpin","connecting_rod","slider"))
            gap=joint_error(spec,rod.location.xy,slider.location.x,rod.rotation_euler.z)
            if hypot(pin.location.x-rod.location.x,pin.location.y-rod.location.y)>1e-5:
                raise ValueError("Rod origin detached from crank pin")
            max_gap=max(max_gap,gap)
            if sub==0:
                max_key_gap=max(max_key_gap,gap)
                analytic=pose(spec,i/plan["frames_per_turn"])
                for part,obj in zip(specs,objects):
                    position,angle=transform(part,analytic)
                    if (max(abs(a-b) for a,b in zip(position,obj.location))>1e-5
                            or abs(obj.rotation_euler.z-angle)>1e-5):
                        raise ValueError(f"Blender key mismatch: {part.name}")
    if max_key_gap>1e-5:
        raise ValueError("Blender keyframe linkage residual exceeded tolerance")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,reports,expected,dict(blender_key_joint_residual=max_key_gap,
                                        blender_midpoint_joint_residual=max_gap)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius",type=float,default=.8)
    parser.add_argument("--rod-length",type=float,default=2.4)
    parser.add_argument("--frames-per-turn",type=int,default=60)
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    try:
        spec=SliderCrank(args.radius,args.rod_length)
        plan=animation_plan(args.frames_per_turn,args.fps)
    except ValueError as exc:
        parser.error(str(exc))
    identifier="slider_crank"
    if (args.radius,args.rod_length,args.frames_per_turn,args.fps)!=(.8,2.4,60,30):
        identifier+=f"-r{args.radius:g}-l{args.rod_length:g}-n{args.frames_per_turn}-fps{args.fps}"
    start=perf_counter()
    print(f"Plan: {len(parts(spec))} parts, {plan['frame_end']} keys, "
          f"{plan['duration_seconds']:.3f}s clip; one still only if requested",flush=True)
    objects,reports,expected,blender_checks=build(identifier,spec,plan)
    assets,manifests=ROOT/"assets/mechanics",ROOT/"manifests/mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
    print(f"Geometry and sampled poses ready: {perf_counter()-start:.3f}s",flush=True)
    save_blend(blend)
    export_animation(glb)
    validation=synchronized_clip(glb,expected,plan["duration_seconds"],len(objects))
    report=dict(name=identifier,parameters=asdict(spec),stroke=spec.stroke,travel=spec.travel,
                parts=reports,animation=plan,analytic_checks=interpolation_report(spec,plan),
                blender_checks=blender_checks,glb_validation=validation,
                physical_fit_certified=False,blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size)
    (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Export: {validation['required_channels']} required tracks; "
          f"key residual {blender_checks['blender_key_joint_residual']:.3e}; "
          f"elapsed {perf_counter()-start:.3f}s",flush=True)
    if args.preview:
        bpy.context.scene.frame_set(1+plan["frames_per_turn"]//8)
        preview(objects,identifier,args.size,args.samples,False)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

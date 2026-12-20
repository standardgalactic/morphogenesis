"""Export one ideal Geneva indexer; optionally render one engaged pose."""
import argparse
from dataclasses import asdict
import json
from math import cos,sin
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.mechanics.geneva import (
    Geneva,pose,parts,mesh_for,transform,animation_targets,animation_plan
)
from morphogenesis.backends.mechanical_scene import material,preview
from morphogenesis.backends.mechanical_scene import export_animation
from morphogenesis.mechanics.gltf_animation import synchronized_clip


def build(identifier,spec,plan):
    clear_scene()
    scene=bpy.context.scene
    scene.frame_start,scene.frame_end=1,plan["frame_end"]
    scene.render.fps=plan["fps"]
    scene.render.fps_base=1.
    scene.use_preview_range=False
    model=parts(spec)
    objects,reports,expected,mats=[],[],set(),{}
    n=plan["frames_per_turn"]
    for part in model:
        v,f=mesh_for(part,spec)
        report=analyze_topology(v,f)
        if not (report["closed"] and report["manifold"] and report["orientable"]
                and report["connected_components"]==1 and report["euler_characteristic"]==2):
            raise ValueError(f"Invalid component: {part.name}")
        obj=create_mesh(identifier+"_"+part.name,v,f)
        obj.rotation_mode="XYZ"
        if part.finish not in mats:
            mats[part.finish]=material(part.finish)
        obj.data.materials.append(mats[part.finish])
        if part.kind=="cylinder":
            for poly in obj.data.polygons:
                poly.use_smooth=len(poly.vertices)==4
        tracks=animation_targets(part)
        for frame in range(1,plan["frame_end"]+1) if tracks else (1,):
            obj.location,angle=transform(part,pose(spec,(frame-1)/n))
            obj.rotation_euler.z=angle
            if "translation" in tracks:
                obj.keyframe_insert(data_path="location",frame=frame)
            if "rotation" in tracks:
                obj.keyframe_insert(data_path="rotation_euler",index=2,frame=frame)
        if tracks:
            for curve in obj.animation_data.action.fcurves:
                for key in curve.keyframe_points:
                    key.interpolation="LINEAR"
        expected.update((obj.name,t) for t in tracks)
        reports.append({**asdict(part),"object":obj.name,"topology":report})
        objects.append(obj)
    by_name=dict(zip((p.name for p in model),objects))
    key_errors,mid_errors,lateral_keys,lateral_mids=[],[],[],[]
    for i in range(plan["frame_end"]):
        for sub in ((0.,.5) if i<plan["frame_end"]-1 else (0.,)):
            scene.frame_set(i+1,subframe=sub)
            p=pose(spec,(i+sub)/n)
            wheel,pin=by_name["index_wheel"],by_name["driver_pin"]
            error=abs(wheel.rotation_euler.z-p.wheel)
            (mid_errors if sub else key_errors).append(error)
            if p.engaged:
                angle=wheel.rotation_euler.z+p.slot*spec.sector
                x,y=pin.location.x-spec.center_distance,pin.location.y
                lateral=abs(-x*sin(angle)+y*cos(angle))
                (lateral_mids if sub else lateral_keys).append(lateral)
            if not sub:
                for part,obj in zip(model,objects):
                    xyz,angle=transform(part,p)
                    if (max(abs(a-b) for a,b in zip(xyz,obj.location))>1e-5
                            or abs(obj.rotation_euler.z-angle)>1e-5):
                        raise ValueError(f"Incorrect keyframe: {part.name}")
    checks=dict(blender_key_angular_residual=max(key_errors),
                blender_midpoint_angular_residual=max(mid_errors),
                engaged_key_lateral_residual=max(lateral_keys),
                engaged_midpoint_lateral_residual=max(lateral_mids))
    if max(key_errors)>1e-5 or max(lateral_keys)>1e-5:
        raise ValueError("Indexing key residual above tolerance")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,reports,expected,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slots",type=int,default=4)
    parser.add_argument("--center-distance",type=float,default=2.)
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--frames-per-turn",type=int,default=36)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    try:
        spec=Geneva(args.slots,args.center_distance)
        plan=animation_plan(spec,args.fps,args.frames_per_turn)
    except ValueError as exc:
        parser.error(str(exc))
    identifier="geneva_indexer"
    if (args.slots,args.center_distance,args.fps,args.frames_per_turn)!=(4,2.,24,36):
        identifier+=f"-slots{args.slots}-a{args.center_distance:g}-fps{args.fps}-n{args.frames_per_turn}"
    start=perf_counter()
    print(f"Plan: {spec.slots} slots, dwell fraction={spec.dwell_fraction:.3f}, "
          f"{plan['frame_end']} keys, {plan['duration_seconds']:.3f}s clip",flush=True)
    objects,reports,expected,checks=build(identifier,spec,plan)
    print(f"Geometry and poses ready: {perf_counter()-start:.3f}s",flush=True)
    assets,manifests=ROOT/"assets/mechanics",ROOT/"manifests/mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
    save_blend(blend)
    export_animation(glb)
    validation=synchronized_clip(glb,expected,plan["duration_seconds"],len(objects),name="Geneva indexing")
    report=dict(name=identifier,parameters=asdict(spec),step_radians=spec.sector,
                pin_orbit=spec.pin_orbit,wheel_radius=spec.wheel_radius,
                dwell_fraction=spec.dwell_fraction,parts=reports,animation=plan,
                blender_checks=checks,glb_validation=validation,
                locking_disk_modeled=False,physical_fit_certified=False,
                blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size)
    (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Export: {validation['required_channels']} tracks, "
          f"wheel key residual {checks['blender_key_angular_residual']:.3e}, "
          f"elapsed {perf_counter()-start:.3f}s",flush=True)
    if args.preview:
        # Mid-engagement, with the pin visibly inside a slot.
        bpy.context.scene.frame_set(1+plan["frames_per_turn"]//2)
        preview(objects,identifier,args.size,args.samples,False)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

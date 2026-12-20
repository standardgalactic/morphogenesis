"""Export one eccentric cam and a translating roller follower."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.mechanics.cams import (
    EccentricCam, pose, animation_plan, parts, mesh_for, transform,
    animation_targets, interpolation_report, contact_residual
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
    objects,reports,expected,mats=[],[],set(),{}
    model=parts(spec)
    n=plan["frames_per_turn"]
    for part in model:
        v,f=mesh_for(part,spec)
        report=analyze_topology(v,f)
        if not (report["closed"] and report["manifold"] and report["orientable"]
                and report["connected_components"]==1 and report["euler_characteristic"]==2):
            raise ValueError(f"Invalid boundary: {part.name}")
        obj=create_mesh(identifier+"_"+part.name,v,f)
        obj.rotation_mode="XYZ"
        if part.finish not in mats:
            mats[part.finish]=material(part.finish)
        obj.data.materials.append(mats[part.finish])
        if part.kind in ("cylinder","eccentric"):
            for poly in obj.data.polygons:
                poly.use_smooth=len(poly.vertices)==4
        tracks=animation_targets(part)
        for frame in range(1,n+2) if tracks else (1,):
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
    keys,mids=[],[]
    for i in range(n+1):
        for sub in ((0.,.5) if i<n else (0.,)):
            scene.frame_set(i+1,subframe=sub)
            cam,roller=by_name["cam"],by_name["roller"]
            residual=contact_residual(spec,cam.rotation_euler.z,roller.location.y)
            (mids if sub else keys).append(residual)
            if not sub:
                p=pose(spec,i/n)
                for part,obj in zip(model,objects):
                    location,angle=transform(part,p)
                    if (max(abs(a-b) for a,b in zip(location,obj.location))>1e-5
                            or abs(obj.rotation_euler.z-angle)>1e-5):
                        raise ValueError(f"Incorrect key pose: {part.name}")
    checks=dict(blender_key_contact_residual=max(map(abs,keys)),
                blender_midpoint_max_gap=max(0.,*mids),
                blender_midpoint_max_penetration=max(0.,*(-v for v in mids)))
    if checks["blender_key_contact_residual"]>1e-5:
        raise ValueError("Key contact residual above tolerance")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,reports,expected,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radius",type=float,default=.85)
    parser.add_argument("--eccentricity",type=float,default=.25)
    parser.add_argument("--roller-radius",type=float,default=.24)
    parser.add_argument("--frames-per-turn",type=int,default=60)
    parser.add_argument("--fps",type=int,default=30)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    try:
        spec=EccentricCam(args.radius,args.eccentricity,args.roller_radius)
        plan=animation_plan(args.frames_per_turn,args.fps)
    except ValueError as exc:
        parser.error(str(exc))
    identifier="eccentric_cam"
    if (args.radius,args.eccentricity,args.roller_radius,args.frames_per_turn,args.fps)!=(.85,.25,.24,60,30):
        identifier+=f"-r{args.radius:g}-e{args.eccentricity:g}-f{args.roller_radius:g}-n{args.frames_per_turn}-fps{args.fps}"
    start=perf_counter()
    print(f"Plan: {len(parts(spec))} parts, {plan['frame_end']} keys, "
          f"{plan['duration_seconds']:.3f}s clip; preview={args.preview}",flush=True)
    objects,reports,expected,checks=build(identifier,spec,plan)
    print(f"Geometry and poses ready: {perf_counter()-start:.3f}s",flush=True)
    assets,manifests=ROOT/"assets/mechanics",ROOT/"manifests/mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
    save_blend(blend)
    export_animation(glb)
    validation=synchronized_clip(glb,expected,plan["duration_seconds"],len(objects),name="Eccentric cam")
    report=dict(name=identifier,parameters=asdict(spec),stroke=spec.stroke,travel=spec.travel,
                parts=reports,animation=plan,analytic_checks=interpolation_report(spec,plan),
                blender_checks=checks,glb_validation=validation,physical_fit_certified=False,
                roller_spin_modeled=False,blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size)
    (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Export: {validation['required_channels']} tracks; "
          f"key residual {checks['blender_key_contact_residual']:.3e}; "
          f"elapsed {perf_counter()-start:.3f}s",flush=True)
    if args.preview:
        bpy.context.scene.frame_set(1+plan["frames_per_turn"]//8)
        preview(objects,identifier,args.size,args.samples,False)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

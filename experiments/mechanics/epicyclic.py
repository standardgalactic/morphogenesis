"""Export one fixed-ring planetary gear train and optional bounded preview."""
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
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.mechanics.epicyclic import (
    Planetary, pose, parts, mesh_for, transform, animation_targets,
    animation_plan, phase_residuals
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
        chi=0 if part.kind in ("ring","sun","planet") else 2
        if not (report["closed"] and report["manifold"] and report["orientable"]
                and report["connected_components"]==1 and report["euler_characteristic"]==chi):
            raise ValueError(f"Invalid part boundary: {part.name}")
        obj=create_mesh(identifier+"_"+part.name,v,f)
        obj.rotation_mode="XYZ"
        if part.finish not in mats:
            mats[part.finish]=material(part.finish)
        obj.data.materials.append(mats[part.finish])
        if part.kind in ("pin","hub"):
            for poly in obj.data.polygons:
                poly.use_smooth=len(poly.vertices)==4
        tracks=animation_targets(part)
        for frame in range(1,plan["frame_end"]+1) if tracks else (1,):
            p=pose(spec,(frame-1)/n)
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
        expected.update((obj.name,t) for t in tracks)
        reports.append({**asdict(part),"object":obj.name,"topology":report})
        objects.append(obj)
    keys,mids=[],[]
    # Evaluate the actual Blender timeline, including the chord error
    # of translating planet centers between two adjacent orbital poses.
    for i in range(plan["frame_end"]):
        for sub in ((0.,.5) if i<plan["frame_end"]-1 else (0.,)):
            scene.frame_set(i+1,subframe=sub)
            p=pose(spec,(i+sub)/n)
            for part,obj in zip(model,objects):
                if part.kind=="planet":
                    residual=abs(hypot(obj.location.x,obj.location.y)-spec.orbit)
                    (mids if sub else keys).append(residual)
                if not sub:
                    xyz,angle=transform(part,p)
                    if (max(abs(a-b) for a,b in zip(xyz,obj.location))>1e-5
                            or abs(obj.rotation_euler.z-angle)>1e-5):
                        raise ValueError(f"Incorrect keyframe: {part.name}")
    checks=dict(blender_key_orbit_residual=max(keys),
                blender_midpoint_orbit_residual=max(mids))
    if checks["blender_key_orbit_residual"]>1e-5:
        raise ValueError("Keyframe orbit error exceeded tolerance")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,reports,expected,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sun",type=int,default=24)
    parser.add_argument("--planet",type=int,default=24)
    parser.add_argument("--planets",type=int,default=3)
    parser.add_argument("--module",type=float,default=.10)
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--frames-per-turn",type=int,default=24)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    try:
        spec=Planetary(args.sun,args.planet,args.planets,args.module)
        plan=animation_plan(spec,args.fps,args.frames_per_turn)
    except ValueError as exc:
        parser.error(str(exc))
    identifier="planetary_transmission"
    if (args.sun,args.planet,args.planets,args.module,args.fps,args.frames_per_turn)!=(24,24,3,.10,24,24):
        identifier+=f"-s{args.sun}-p{args.planet}-n{args.planets}-m{args.module:g}-fps{args.fps}-fpt{args.frames_per_turn}"
    start=perf_counter()
    print(f"Plan: sun={spec.sun}, planets={spec.planet} x {spec.planets}, ring={spec.ring}; "
          f"carrier={spec.carrier_ratio}, planet={spec.planet_ratio}; "
          f"{plan['frame_end']} keys, {plan['duration_seconds']:.3f}s clip",flush=True)
    phase_error=max(abs(e) for i in range(plan["frame_end"])
                    for pair in phase_residuals(spec,pose(spec,i/plan["frames_per_turn"])) for e in pair)
    if phase_error>1e-8:
        raise ValueError("Analytic gear phase relation failed")
    objects,reports,expected,checks=build(identifier,spec,plan)
    print(f"Geometry & poses ready: {perf_counter()-start:.3f}s",flush=True)
    assets,manifests=ROOT/"assets/mechanics",ROOT/"manifests/mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
    save_blend(blend)
    export_animation(glb)
    validation=synchronized_clip(glb,expected,plan["duration_seconds"],len(objects),name="Planetary transmission")
    report=dict(name=identifier,parameters=asdict(spec),ring_teeth=spec.ring,
                carrier_ratio=str(spec.carrier_ratio),planet_ratio=str(spec.planet_ratio),
                orbit_radius=spec.orbit,parts=reports,animation=plan,
                max_analytic_tooth_phase_residual=phase_error,blender_checks=checks,
                glb_validation=validation,continuous_contact_certified=False,
                physical_fit_certified=False,blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size)
    (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Export: {validation['required_channels']} tracks, "
          f"orbit key residual {checks['blender_key_orbit_residual']:.3e}, "
          f"elapsed {perf_counter()-start:.3f}s",flush=True)
    if args.preview:
        bpy.context.scene.frame_set(1+plan["frames_per_turn"]//3)
        preview(objects,identifier,args.size,args.samples,False)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

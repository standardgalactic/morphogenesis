"""Export one ornamental orrery with rational orbital periods."""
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
from morphogenesis.mechanics.orrery import (
    Orrery,orbits,moon_ratio,moon_radius,pose,parts,mesh_for,transform,
    animation_targets,animation_plan
)
from experiments.mechanics.assembly import preview
from experiments.mechanics.kinematics import export_animation
from experiments.mechanics.reciprocation import synchronized_clip

FINISH={
    "base":((.027,.055,.075),.40,.30),
    "brass":((.72,.43,.12),.78,.25),
    "steel":((.53,.63,.73),.82,.25),
    "sun":((.92,.53,.10),.64,.27),
    "jade":((.10,.44,.34),.26,.22),
    "blue":((.09,.26,.61),.28,.21),
    "copper":((.61,.22,.12),.72,.26),
    "silver":((.59,.65,.70),.58,.28)
}


def material(name):
    color,metal,roughness=FINISH[name]
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    node=mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value=(*color,1)
    node.inputs["Metallic"].default_value=metal
    node.inputs["Roughness"].default_value=roughness
    return mat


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
        chi=0 if part.kind=="annulus" else 2
        if not (report["closed"] and report["manifold"] and report["orientable"]
                and report["connected_components"]==1 and report["euler_characteristic"]==chi):
            raise ValueError(f"Invalid component: {part.name}")
        obj=create_mesh(identifier+"_"+part.name,v,f)
        obj.rotation_mode="XYZ"
        if part.finish not in mats:
            mats[part.finish]=material(part.finish)
        obj.data.materials.append(mats[part.finish])
        for poly in obj.data.polygons:
            if part.kind=="sphere" or (part.kind=="cylinder" and len(poly.vertices)==4):
                poly.use_smooth=True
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
    key_planet,mid_planet,key_moon,mid_moon=[],[],[],[]
    for i in range(plan["frame_end"]):
        for sub in ((0.,.5) if i<plan["frame_end"]-1 else (0.,)):
            scene.frame_set(i+1,subframe=sub)
            p=pose(spec,(i+sub)/n)
            for orbit in orbits(spec):
                body=by_name[orbit.name+"_body"]
                error=abs(hypot(body.location.x,body.location.y)-orbit.radius)
                (mid_planet if sub else key_planet).append(error)
            moon,middle=by_name["moon_body"],by_name["middle_body"]
            error=abs(hypot(moon.location.x-middle.location.x,
                            moon.location.y-middle.location.y)-moon_radius(spec))
            (mid_moon if sub else key_moon).append(error)
            if not sub:
                for part,obj in zip(model,objects):
                    xyz,angle=transform(part,p)
                    if (max(abs(a-b) for a,b in zip(xyz,obj.location))>1e-5
                            or abs(obj.rotation_euler.z-angle)>1e-5):
                        raise ValueError(f"Incorrect keyframe: {part.name}")
    checks=dict(blender_key_planet_radius_residual=max(key_planet),
                blender_midpoint_planet_radius_residual=max(mid_planet),
                blender_key_moon_radius_residual=max(key_moon),
                blender_midpoint_moon_radius_residual=max(mid_moon))
    if max(key_planet+key_moon)>1e-5:
        raise ValueError("Orbit key radius residual exceeded tolerance")
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects,reports,expected,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale",type=float,default=1.)
    parser.add_argument("--reverse",action="store_true")
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--frames-per-turn",type=int,default=60)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    try:
        spec=Orrery(args.scale,args.reverse)
        plan=animation_plan(spec,args.fps,args.frames_per_turn)
    except ValueError as exc:
        parser.error(str(exc))
    identifier="orrery"
    if (args.scale,args.reverse,args.fps,args.frames_per_turn)!=(1.,False,24,60):
        identifier+=f"-scale{args.scale:g}-{'reverse' if args.reverse else 'forward'}-fps{args.fps}-n{args.frames_per_turn}"
    start=perf_counter()
    print(f"Plan: {len(parts(spec))} parts, 3 planetary orbits and one moon; "
          f"{plan['frame_end']} keys, {plan['duration_seconds']:.3f}s clip",flush=True)
    objects,reports,expected,checks=build(identifier,spec,plan)
    print(f"Geometry and poses ready: {perf_counter()-start:.3f}s",flush=True)
    assets,manifests=ROOT/"assets/mechanics",ROOT/"manifests/mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
    save_blend(blend)
    export_animation(glb)
    validation=synchronized_clip(glb,expected,plan["duration_seconds"],len(objects),name="Orrery cycle")
    report=dict(name=identifier,parameters=asdict(spec),orbits=[
                    {**asdict(o),"ratio":str(o.ratio)} for o in orbits(spec)],
                moon_orbit_radius=moon_radius(spec),moon_ratio=str(moon_ratio(spec)),
                parts=reports,animation=plan,blender_checks=checks,glb_validation=validation,
                physical_dynamics_modeled=False,geared_drive_modeled=False,
                blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size)
    (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Export: {validation['required_channels']} tracks, "
          f"moon key radius residual {checks['blender_key_moon_radius_residual']:.3e}, "
          f"elapsed {perf_counter()-start:.3f}s",flush=True)
    if args.preview:
        bpy.context.scene.frame_set(1)
        preview(objects,identifier,args.size,args.samples,False)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

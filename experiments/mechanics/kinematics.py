"""Bounded animated reference gear trains; optional single-frame preview."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import bpy
from morphogenesis.mechanics.gears import Gear, gear_mesh
from morphogenesis.mechanics.kinematics import (
    train, animation_plan, pose, interference_sample
)
from morphogenesis.topology.analysis import analyze_topology
from morphogenesis.mechanics.gltf_animation import read_glb, merge_rotor_clips
from morphogenesis.backends.blender import clear_scene, create_mesh, save_blend
from experiments.mechanics.gears import material, preview

PRESETS = {
    "coupled_pair": (20,40),
    "coupled_train": (20,30,40),
}


def gears_for(counts):
    return tuple(Gear(teeth=n,width=.36) for n in counts)


def build(identifier, rotors, plan):
    clear_scene()
    scene = bpy.context.scene
    scene.frame_start,scene.frame_end = plan["frame_start"],plan["frame_end"]
    scene.render.fps = plan["fps"]
    scene.render.fps_base = 1.
    scene.use_preview_range = False
    objects=[]
    reports=[]
    for i,r in enumerate(rotors):
        v,f=gear_mesh(r.gear)
        topology=analyze_topology(v,f)
        if not (topology["closed"] and topology["manifold"] and topology["orientable"]
                and topology["connected_components"] == 1 and topology["euler_characteristic"] == 0):
            raise ValueError("Invalid gear topology")
        obj=create_mesh(f"{identifier}_gear_{i+1}",v,f)
        obj.location.x=r.x
        obj.rotation_mode="XYZ"
        obj.data.materials.append(material(("brass","steel","bronze")[i%3]))
        for frame in range(scene.frame_start,scene.frame_end+1):
            t=(frame-scene.frame_start)/plan["frames_per_turn"]
            obj.rotation_euler.z=r.angle(t)
            obj.keyframe_insert(data_path="rotation_euler",index=2,frame=frame,group="Coupled rotation")
        for curve in obj.animation_data.action.fcurves:
            for key in curve.keyframe_points:
                key.interpolation="LINEAR"
        objects.append(obj)
        reports.append({"name":obj.name,"gear":asdict(r.gear),"center_x":r.x,
                        "phase_radians":r.phase,"ratio":str(r.ratio),
                        "topology":topology})
    # Validate actual Blender keyframe evaluation at representative subframes.
    for frame in (1., 1.5, scene.frame_end/2, float(scene.frame_end)):
        integer=int(frame)
        scene.frame_set(integer,subframe=frame-integer)
        t=(frame-1)/plan["frames_per_turn"]
        for obj,expected in zip(objects,pose(rotors,t)):
            if abs(obj.rotation_euler.z-expected)>1e-4:
                raise ValueError("Blender pose disagrees with analytic rotation")
    scene.frame_set(1)
    return objects,reports


def export_animation(path):
    properties=bpy.ops.export_scene.gltf.get_rna_type().properties
    options={"filepath":str(path),"export_format":"GLB",
             "export_animations":True,"export_frame_range":True,
             "export_frame_step":1,"export_force_sampling":True}
    if "export_animation_mode" in properties and "ACTIVE_ACTIONS" in {
        item.identifier for item in properties["export_animation_mode"].enum_items
    }:
        options["export_animation_mode"]="ACTIVE_ACTIONS"
    bpy.ops.export_scene.gltf(**options)


def validate_glb(path, names, duration):
    """Check the serialized clip, rather than only its source Blender actions."""
    doc,_=read_glb(path)
    animations=doc.get("animations",[])
    if len(animations)!=1:
        raise ValueError(f"Expected one synchronized animation, got {len(animations)}")
    clip=animations[0]
    channels=[c for c in clip["channels"] if c["target"]["path"]=="rotation"]
    targets={doc["nodes"][c["target"]["node"]]["name"] for c in channels}
    if targets!=set(names):
        raise ValueError("Animation must contain every rotor")
    seconds=[]
    for c in channels:
        sampler=clip["samplers"][c["sampler"]]
        accessor=doc["accessors"][sampler["input"]]
        span=accessor["max"][0]-accessor["min"][0]
        if abs(span-duration)>1e-4:
            raise ValueError(f"Animation duration mismatch: {span} vs {duration}")
        if accessor["count"]<3:
            raise ValueError("Insufficient rotational samples to encode full turns")
        seconds.append(span)
    return {"clips":len(animations),"rotation_channels":len(channels),
            "duration_seconds":max(seconds),"meshes":len(doc.get("meshes",[]))}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",choices=PRESETS)
    parser.add_argument("--teeth",nargs="+",type=int)
    parser.add_argument("--fps",type=int,default=24)
    parser.add_argument("--frames-per-turn",type=int,default=24)
    parser.add_argument("--samples-per-mesh",type=int,default=24)
    parser.add_argument("--preview",choices=PRESETS)
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    if args.only and args.preview and args.preview!=args.only:
        parser.error("Select the same asset for --only and --preview")
    if args.teeth is not None and not args.only:
        parser.error("Custom tooth counts require --only")
    names=(args.only,) if args.only else tuple(PRESETS)
    specs={}
    for name in names:
        counts=tuple(args.teeth) if args.teeth is not None else PRESETS[name]
        if len(counts)!=len(PRESETS[name]):
            parser.error(f"{name} requires {len(PRESETS[name])} tooth counts")
        try:
            rotors=train(gears_for(counts))
            plan=animation_plan(rotors,args.fps,args.frames_per_turn)
        except ValueError as exc:
            parser.error(str(exc))
        if not 8<=args.samples_per_mesh<=96:
            parser.error("Interference sample budget is 8–96 per mesh")
        identifier=name
        if args.teeth is not None:
            identifier+="-teeth"+"x".join(str(n) for n in counts)
        if args.fps!=24:
            identifier+=f"-fps{args.fps}"
        if args.frames_per_turn!=24:
            identifier+=f"-fpt{args.frames_per_turn}"
        if args.samples_per_mesh!=24:
            identifier+=f"-checks{args.samples_per_mesh}"
        specs[name]=(identifier,rotors,plan)
        print(f"Planned {identifier}: {len(rotors)} gears, {plan['frame_end']} keys per gear, "
              f"{plan['duration_seconds']:.3f}s clip",flush=True)
    assets,manifests=ROOT/"assets"/"mechanics",ROOT/"manifests"/"mechanics"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    start=perf_counter()
    for i,name in enumerate(names,1):
        identifier,rotors,plan=specs[name]
        tick=perf_counter()
        print(f"[{i}/{len(names)}] Checking {identifier}...",flush=True)
        checks=interference_sample(rotors,args.samples_per_mesh)
        crossings=sum(len(c["crossing_samples"]) for c in checks)
        print(f"  proper boundary crossings: {crossings}/{len(checks)*args.samples_per_mesh} sampled poses",
              flush=True)
        if crossings:
            print("  WARNING: approximate tooth outlines interfere at sampled poses",flush=True)
        objects,parts=build(identifier,rotors,plan)
        blend,glb=assets/f"{identifier}.blend",assets/f"{identifier}.glb"
        save_blend(blend)
        export_animation(glb)
        merge_rotor_clips(glb,[o.name for o in objects])
        validation=validate_glb(glb,[o.name for o in objects],plan["duration_seconds"])
        report={"name":identifier,"parts":parts,"animation":plan,"glb_validation":validation,
                "interference_samples":checks,"continuous_contact_certified":False,
                "blend_bytes":blend.stat().st_size,"glb_bytes":glb.stat().st_size}
        (manifests/f"{identifier}.json").write_text(json.dumps(report,indent=2)+"\n")
        eta=(perf_counter()-start)/i*(len(names)-i)
        print(f"[{i}/{len(names)}] {validation['rotation_channels']} synchronized tracks, "
              f"{perf_counter()-tick:.3f}s, export ETA {eta:.1f}s",flush=True)
    if args.preview:
        identifier,rotors,plan=specs[args.preview]
        objects,_=build(identifier,rotors,plan)
        preview(objects,identifier,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

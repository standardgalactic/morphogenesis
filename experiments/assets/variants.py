"""Generate reproducible asset variations with optional Blender export."""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

from morphogenesis.geometry.variants import FAMILIES,MAX_SEED,sample_recipe,construct,recipe_id
from morphogenesis.topology.analysis import analyze_topology


def material(bpy,name,color,metallic=0,roughness=0.4,transmission=0):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metallic
    shader.inputs["Roughness"].default_value=roughness
    shader.inputs["Transmission Weight"].default_value=transmission
    return mat


def build(recipe,mesh,name):
    import bpy
    from morphogenesis.backends.blender import clear_scene,create_mesh
    from experiments.assets.phyllotaxis import COLORS
    from experiments.assets.crystals import MATERIALS
    clear_scene()
    obj=create_mesh(name,mesh.vertices,mesh.faces)
    keys=sorted(set(mesh.materials))
    tint=recipe["color"]
    family=recipe["family"]
    for key in keys:
        if family=="botanical":
            color=tuple(0.85*a+0.15*b for a,b in zip(COLORS[key],tint))
            mat=material(bpy,key,color,roughness=0.48)
        elif family=="crystal":
            base,metal,rough,trans=MATERIALS[key]
            color=tuple(0.85*a+0.15*b for a,b in zip(base,tint))
            mat=material(bpy,key,color,metal,rough,trans)
        else:
            mat=material(bpy,key,tint,0.40 if family=="lantern" else 0,
                         0.36 if family=="lantern" else 0.28)
        obj.data.materials.append(mat)
    slots={key:i for i,key in enumerate(keys)}
    p=recipe["parameters"]
    for poly,key in zip(obj.data.polygons,mesh.materials):
        poly.material_index=slots[key]
        if family=="vessel":
            poly.use_smooth=len(poly.vertices)==4 and poly.index//p["radial"]!=p["axial"]+1
        elif family=="lantern":
            poly.use_smooth=poly.index<2*(24*p["columns"]*p["rows"]+12*p["columns"])
        else:
            poly.use_smooth=family=="botanical"
    obj["recipe"]=json.dumps(recipe,sort_keys=True)
    return obj


def preview(recipe,obj,name,size,samples):
    import bpy
    from mathutils import Vector
    pts=[Vector(x) for x in obj.bound_box]
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
    target=(lo+hi)/2
    extent=max(hi-lo)
    lantern=recipe["family"]=="lantern"
    if lantern:
        target.z=lo.z+0.3*(hi.z-lo.z)
    bpy.ops.mesh.primitive_plane_add(size=extent*100,location=(0,0,lo.z-0.006))
    bpy.context.object.data.materials.append(material(bpy,"ground",(0.16,0.17,0.18),roughness=0.85))
    direction=Vector((2.3,-3.1,3.5 if recipe["family"]=="botanical" else 2.4))
    bpy.ops.object.camera_add(location=target+direction*extent)
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=extent*(2.9 if lantern else 1.5)
    if lantern:
        bpy.ops.object.light_add(type="POINT",location=(0,0,recipe["parameters"]["height"]*0.32))
        lamp=bpy.context.object
        lamp.data.energy=95*extent**2
        lamp.data.color=(1,0.56,0.25)
        lamp.data.shadow_soft_size=0.025*extent
    for pos,power,width in (
        ((-2,-3,4),320,2),((3,-1,2),120,2.5),((1,3,3.5),360,1.6)
    ):
        bpy.ops.object.light_add(type="AREA",location=target+Vector(pos)*extent)
        light=bpy.context.object
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power*extent**2*(0.04 if lantern else 1)
        light.data.size=width*extent
    scene=bpy.context.scene
    scene.camera=camera
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.025 if lantern else 0.22
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.max_bounces=6
    scene.cycles.use_denoising=False
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_x=size
    scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    dest=ROOT/"renders"/"variants"/f"{name}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(dest)
    print(f"Rendering ONE preview: {size}x{size}, {samples} samples, 4 CPU threads",flush=True)
    tick=perf_counter()
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family",choices=FAMILIES)
    parser.add_argument("--generator",help="Use a particular named generator in the family")
    parser.add_argument("--seed",type=int)
    parser.add_argument("--count",type=int)
    parser.add_argument("--recipe",type=Path)
    parser.add_argument("--recipes-only",action="store_true")
    parser.add_argument("--preview",type=int,help="One-based index of the single preview")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    if args.recipe:
        if any(x is not None for x in (args.family,args.seed,args.count,args.generator)):
            parser.error("--recipe requires no family, generator, seed or count")
        if args.recipe.stat().st_size>65536:
            parser.error("Recipe file exceeds 64 KiB")
        recipes=[json.loads(args.recipe.read_text())]
    else:
        count=4 if args.count is None else args.count
        seed=42 if args.seed is None else args.seed
        if not (1<=count<=16 and 0<=seed<=MAX_SEED-count+1):
            parser.error("Batch or seed budget exceeded")
        try:
            recipes=[sample_recipe(args.family or "vessel",seed+i,args.generator) for i in range(count)]
        except ValueError as error:
            parser.error(str(error))
    if args.preview is not None and (args.recipes_only or not 1<=args.preview<=len(recipes)):
        parser.error("Preview requires an exported asset index")
    if not args.recipes_only:
        try:
            import bpy
        except ImportError:
            parser.error("Use scripts/blender-run for exports, or --recipes-only with Python")
        from morphogenesis.backends.blender import save_blend,export_glb
    manifest=ROOT/"manifests"/"variants"
    assets=ROOT/"assets"/"variants"
    manifest.mkdir(parents=True,exist_ok=True)
    if not args.recipes_only:
        assets.mkdir(parents=True,exist_ok=True)
    start=perf_counter()
    for i,recipe in enumerate(recipes,1):
        tick=perf_counter()
        # Validate even in Python-only mode so every saved recipe is executable.
        mesh=construct(recipe)
        name=recipe_id(recipe)
        print(f"[{i}/{len(recipes)}] {name}",flush=True)
        (manifest/f"{name}.json").write_text(json.dumps(recipe,indent=2)+"\n")
        if not args.recipes_only:
            report=analyze_topology(mesh.vertices,mesh.faces)
            if not(report["closed"] and report["orientable"] and
                   report["connected_components"]==mesh.components):
                raise ValueError("Invalid variant topology")
            obj=build(recipe,mesh,name)
            blend,glb=assets/f"{name}.blend",assets/f"{name}.glb"
            save_blend(blend)
            export_glb(glb)
            report.update({"recipe":f"{name}.json","blend_bytes":blend.stat().st_size,
                           "glb_bytes":glb.stat().st_size})
            (manifest/f"{name}-report.json").write_text(json.dumps(report,indent=2)+"\n")
        eta=(perf_counter()-start)/i*(len(recipes)-i)
        print(f"  vertices={len(mesh.vertices)} time={perf_counter()-tick:.3f}s "
              f"ETA {eta:.1f}s",flush=True)
    if args.preview is not None:
        recipe=recipes[args.preview-1]
        name=recipe_id(recipe)
        preview(recipe,build(recipe,construct(recipe),name),name,args.size,args.samples)
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()

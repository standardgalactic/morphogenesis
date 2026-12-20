"Shared Blender-only material, preview and animated export utilities."
from pathlib import Path
from time import perf_counter
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]

FINISH={
    "base":((.075,.14,.19),.45,.36),
    "housing":((.42,.22,.09),.72,.34),
    "shaft":((.62,.68,.74),.92,.25),
    "spacer":((.19,.22,.25),.82,.3),
    "collar":((.58,.64,.69),.84,.32),
    "gear0":((.64,.34,.09),.84,.28),
    "gear1":((.50,.58,.66),.86,.3),
    "gear2":((.49,.20,.075),.85,.31),
    "floor":((.16,.18,.21),0.,.8),
}


ORRERY_FINISH={
    "base":((.027,.055,.075),.40,.30),
    "brass":((.72,.43,.12),.78,.25),
    "steel":((.53,.63,.73),.82,.25),
    "sun":((.92,.53,.10),.64,.27),
    "jade":((.10,.44,.34),.26,.22),
    "blue":((.09,.26,.61),.28,.21),
    "copper":((.61,.22,.12),.72,.26),
    "silver":((.59,.65,.70),.58,.28)
}


def material(key,palette=FINISH):
    color,metal,roughness=palette[key]
    mat=bpy.data.materials.new(key)
    mat.diffuse_color=(*color,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metal
    shader.inputs["Roughness"].default_value=roughness
    return mat


def preview(objects,identifier,size,samples,exploded):
    points=[obj.matrix_world @ Vector(p) for obj in objects for p in obj.bound_box]
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    target=(lo+hi)/2
    extent=max(hi-lo)
    bpy.ops.mesh.primitive_plane_add(size=100*extent,location=(0,0,lo.z-.03))
    bpy.context.object.data.materials.append(material("floor"))
    direction=(1.4,-4,1.5) if exploded else (2,-4,2.6)
    bpy.ops.object.camera_add(location=target+Vector(direction)*extent)
    camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=1.4*extent
    for pos,power,width in (((-2,-3,4),430,1.7),((3,-1,2),180,2.4),((1,3,3.5),420,1.8)):
        bpy.ops.object.light_add(type="AREA",location=target+Vector(pos)*extent)
        light=bpy.context.object
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=power*extent**2
        light.data.shape="DISK"
        light.data.size=width*extent
    scene=bpy.context.scene
    scene.camera=camera
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.23
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=False
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_x=scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    dest=ROOT/"renders"/"mechanics"/f"{identifier}-{size}-s{samples}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(dest)
    tick=perf_counter()
    print(f"Rendering ONE preview: {size}x{size}, {samples} CPU samples",flush=True)
    bpy.ops.render.render(write_still=True)
    print(f"Preview: {dest.relative_to(ROOT)} ({perf_counter()-tick:.3f}s)",flush=True)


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

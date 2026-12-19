"""Realize architectural materials, luminaires and cameras in Blender."""

import bpy

from mathutils import Vector, Matrix

from morphogenesis.backends.blender import clear_scene, create_mesh


def realize_photometric_scene(scene, plan):
    clear_scene()

    materials = {}

    def material(name, color, roughness=0.7, emission=0.0):
        key = (name, tuple(color), roughness, emission)

        if key not in materials:
            m = bpy.data.materials.new(name)
            m.diffuse_color = (*color, 1)
            m.use_nodes = True

            shader = m.node_tree.nodes.get("Principled BSDF")

            shader.inputs["Base Color"].default_value = (*color, 1)
            shader.inputs["Roughness"].default_value = roughness

            if emission:
                shader.inputs["Emission Color"].default_value = (*color, 1)
                shader.inputs["Emission Strength"].default_value = emission

            if name in ("wood", "Stone"):
                nodes = m.node_tree.nodes
                links = m.node_tree.links

                coords = nodes.new("ShaderNodeTexCoord")

                scale = nodes.new("ShaderNodeVectorMath")
                scale.operation = "MULTIPLY"

                scale.inputs[1].default_value = (
                    (22,22,2.5) if name == "wood"
                    else (13,13,13)
                )

                noise = nodes.new("ShaderNodeTexNoise")
                noise.inputs["Scale"].default_value = 1.0
                noise.inputs["Detail"].default_value = 2.0

                ramp = nodes.new("ShaderNodeValToRGB")

                low, high = (
                    (0.62,1.14) if name == "wood"
                    else (0.84,1.10)
                )

                ramp.color_ramp.elements[0].color = (
                    *(c*low for c in color), 1
                )

                ramp.color_ramp.elements[1].color = (
                    *(min(1,c*high) for c in color), 1
                )

                links.new(coords.outputs["Object"], scale.inputs[0])
                links.new(scale.outputs["Vector"], noise.inputs["Vector"])
                links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
                links.new(ramp.outputs["Color"], shader.inputs["Base Color"])

            materials[key] = m

        return materials[key]

    wall = material("Plaster", (0.62, 0.68, 0.59), 0.92)
    floor = material("Stone", (0.23, 0.25, 0.22), 0.85)
    ceiling = material("Ceiling", (0.81, 0.80, 0.72), 0.95)

    for record in scene["meshes"]:
        obj = create_mesh(
            record["name"],
            record["vertices"],
            record["triangles"],
        )

        if record["kind"] == "architecture":
            for m in (wall, floor, ceiling):
                obj.data.materials.append(m)

            for poly in obj.data.polygons:
                z = poly.normal.z

                poly.material_index = (
                    1 if z > 0.5
                    else 2 if z < -0.5
                    else 0
                )
        else:
            color = record.get("color", (0.43, 0.27, 0.15))

            obj.data.materials.append(
                material(record["kind"], color, 0.72)
            )

            if record.get("entity"):
                obj["semantic_identifier"] = record["entity"]

    plaque = material("Sign enamel", (0.035, 0.09, 0.055), 0.55)
    lettering = material("Sign lettering", (0.86, 0.9, 0.78), 0.8)

    for sign in scene["wayfinding"]["signs"]:
        quad = sign["quad"]

        obj = create_mesh(
            sign["id"],
            quad,
            [(0,1,2,3)],
        )

        obj.data.materials.append(plaque)

        right = Vector(quad[1]) - Vector(quad[0])
        up = Vector(quad[3]) - Vector(quad[0])
        normal = Vector(sign["normal"])

        width, height = right.length, up.length

        rotation = Matrix((
            right.normalized(),
            up.normalized(),
            normal,
        )).transposed().to_quaternion()

        body = sign["label"][:60]

        if sign["kind"] == "shelf":
            body = sign["context"][:60] + "\n" + sign["label"]

        lines = body.splitlines()

        font = bpy.data.curves.new(
            sign["id"] + "_text", "FONT"
        )

        font.body = body
        font.align_x = "CENTER"
        font.align_y = "CENTER"

        font.size = min(
            height * (0.65 if len(lines) == 1 else 0.37),
            width * 0.86 / (max(map(len, lines)) * 0.65),
        )

        text = bpy.data.objects.new(font.name, font)

        bpy.context.collection.objects.link(text)

        text.location = Vector(sign["position"]) + normal*0.004
        text.rotation_mode = "QUATERNION"
        text.rotation_quaternion = rotation

        font.materials.append(lettering)

    fixture = material(
        "Diffuser",
        (1.0, 0.93, 0.82),
        0.6,
        emission=1.0,
    )

    for light in plan["lights"]:
        data = bpy.data.lights.new(light["name"], "AREA")

        data.energy = light["power"]
        data.color = light["color"]
        data.shape = "SQUARE"
        data.size = light["size"]

        obj = bpy.data.objects.new(light["name"], data)

        bpy.context.collection.objects.link(obj)

        obj.location = light["position"]

        x,y,z = light["position"]
        r = light["size"] / 2

        panel = create_mesh(
            light["name"] + "_diffuser",
            [
                (x-r,y-r,z+0.025),
                (x-r,y+r,z+0.025),
                (x+r,y+r,z+0.025),
                (x+r,y-r,z+0.025),
            ],
            [(0,1,2,3)],
        )

        panel.data.materials.append(fixture)

    cameras = {}

    for camera in plan["cameras"]:
        data = bpy.data.cameras.new(camera["room"])

        data.lens = camera["lens_mm"]
        data.clip_start = 0.04
        data.clip_end = 250

        obj = bpy.data.objects.new(
            camera["room"] + "_camera",
            data,
        )

        bpy.context.collection.objects.link(obj)

        obj.location = camera["position"]

        direction = Vector(camera["target"]) - obj.location

        obj.rotation_euler = direction.to_track_quat(
            "-Z", "Y"
        ).to_euler()

        cameras[camera["room"]] = obj

    return cameras

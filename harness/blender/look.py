"""A small stylised look for Blender: two flat tones, painted wear and an ink outline.

It is an example of a look, not a house style. Change the tones, drop the outline, or replace the file.
"""
import bpy


def srgb(hex_color):
    """'#RRGGBB' to the linear RGBA that Blender expects."""
    c = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def two_tone(name, light, shade, wear=None, cut=0.95, scale=9.0):
    """Material that is `light` where the lamp hits and `shade` elsewhere, with optional patches of `wear`.

    `cut` is how much light counts as lit. It includes the light of the world background, so a brighter
    background needs a higher cut. If everything comes out in one tone, this is the number to change.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    new, link = tree.nodes.new, tree.links.new

    diffuse = new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (1, 1, 1, 1)
    to_rgb = new("ShaderNodeShaderToRGB")
    step = new("ShaderNodeMath")
    step.operation, step.inputs[1].default_value = "GREATER_THAN", cut
    tones = new("ShaderNodeMix")
    tones.data_type = "RGBA"
    tones.inputs[6].default_value, tones.inputs[7].default_value = srgb(shade), srgb(light)
    link(diffuse.outputs[0], to_rgb.inputs[0])
    link(to_rgb.outputs[0], step.inputs[0])
    link(step.outputs[0], tones.inputs[0])
    color = tones.outputs[2]

    if wear:  # procedural texture: object coordinates, so the patches stay glued to the part when it moves
        coords, noise, mask = new("ShaderNodeTexCoord"), new("ShaderNodeTexNoise"), new("ShaderNodeMath")
        noise.inputs["Scale"].default_value = scale
        mask.operation, mask.inputs[1].default_value = "GREATER_THAN", 0.62
        worn = new("ShaderNodeMix")
        worn.data_type = "RGBA"
        worn.inputs[7].default_value = srgb(wear)
        link(coords.outputs["Object"], noise.inputs["Vector"])
        link(noise.outputs[0], mask.inputs[0])
        link(mask.outputs[0], worn.inputs[0])
        link(color, worn.inputs[6])
        color = worn.outputs[2]

    emit, out = new("ShaderNodeEmission"), new("ShaderNodeOutputMaterial")
    link(color, emit.inputs[0])
    link(emit.outputs[0], out.inputs[0])
    return mat


def flat(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    emit, out = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeOutputMaterial")
    emit.inputs[0].default_value = srgb(color)
    tree.links.new(emit.outputs[0], out.inputs[0])
    return mat


def outline(obj, ink, thickness=0.008):
    """Inverted hull: a slightly larger shell, normals flipped, back faces hidden."""
    ink.use_backface_culling = True
    ink.use_backface_culling_shadow = True  # otherwise the shell leaves the whole part in its own shadow
    slot = len(obj.data.materials)
    obj.data.materials.append(ink)
    shell = obj.modifiers.new("outline", "SOLIDIFY")
    shell.thickness, shell.offset = thickness, 1
    shell.use_flip_normals, shell.use_rim = True, False
    shell.material_offset = slot

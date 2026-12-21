"""A desk lamp that notices you: model, rig, texture, stylised look, animation and gates in one file.

    blender -b --factory-startup --python-exit-code 1 --python harness/blender/example_lamp.py -- --out runs/lamp --scale 50

Writes frames to <out>/frames and the gate report to <out>/gates.json.
"""
import argparse
import json
import math
import pathlib
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gates  # noqa: E402
import look  # noqa: E402

args = argparse.ArgumentParser()
args.add_argument("--out", default="runs/lamp")
args.add_argument("--scale", type=int, default=50, help="percent of 1080x1920")
args.add_argument("--step", type=int, default=4, help="render one frame in every N")
args = args.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
out = pathlib.Path(args.out).resolve()
(out / "frames").mkdir(parents=True, exist_ok=True)
for old in (out / "frames").glob("f_*.png"):  # pictures of an earlier run would pass for this one
    old.unlink()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):  # the name changed between Blender versions
    try:
        scene.render.engine = engine
        break
    except TypeError:
        pass
scene.view_settings.view_transform = "Standard"  # flat colours come out as written

PAINT = look.two_tone("paint", "#E8873A", "#A84F1E", wear="#F3B27A")
METAL = look.two_tone("metal", "#D9D2C3", "#8E8674")
BULB = look.flat("bulb", "#FFF3C4")
INK = look.flat("ink", "#3A2015")
LAST = 72

# The skeleton first: every part is modelled where its bone is.
FOOT, KNEE, NECK, NOSE = Vector((0, 0, .07)), Vector((-.24, 0, .52)), Vector((.10, 0, .92)), Vector((.30, 0, .78))


def add(name, mesh, material, bone=None, ink=True, smooth=True):
    data = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(mesh, faces=mesh.faces)
    mesh.to_mesh(data)
    mesh.free()
    for face in data.polygons:
        face.use_smooth = smooth
    data.set_sharp_from_angle(angle=math.radians(35))
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(material)
    if bone:  # rigid part: every vertex follows one bone
        obj.vertex_groups.new(name=bone).add(range(len(data.vertices)), 1.0, "REPLACE")
        obj.modifiers.new("rig", "ARMATURE").object = rig
        obj.parent = rig
    if ink:
        look.outline(obj, INK)
    return obj


def turned(profile, start, axis, sides=40):
    """Lathe: spin a (distance along the axis, radius) profile around an axis."""
    mesh = bmesh.new()
    turn = axis.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    place = Matrix.Translation(start) @ turn
    rings = [[mesh.verts.new(place @ Vector((r * math.cos(a), r * math.sin(a), h)))
              for a in (2 * math.pi * i / sides for i in range(sides))] for h, r in profile]
    for low, high in zip(rings, rings[1:]):
        for i in range(sides):
            mesh.faces.new((low[i], low[(i + 1) % sides], high[(i + 1) % sides], high[i]))
    mesh.faces.new(rings[0][::-1])
    mesh.faces.new(rings[-1])
    return mesh


rig_data = bpy.data.armatures.new("rig")
rig = bpy.data.objects.new("rig", rig_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
parent = None
for name, head, tail in (("lower", FOOT, KNEE), ("upper", KNEE, NECK), ("head", NECK, NOSE)):
    bone = rig_data.edit_bones.new(name)
    bone.head, bone.tail, bone.parent = head, tail, parent
    bone.align_roll(Vector((0, -1, 0)))  # local Z points at -Y, so rotating Z nods in the picture plane
    parent = bone
bpy.ops.object.mode_set(mode="OBJECT")

look_dir = NOSE - NECK
add("base", turned([(0, .19), (.012, .20), (.035, .20), (.055, .15), (.062, .05)], Vector((0, 0, 0)), Vector((0, 0, 1))), PAINT)
for name, a, b in (("lower_arm", FOOT, KNEE), ("upper_arm", KNEE, NECK)):
    length = (b - a).length
    add(name, turned([(0, .016), (length, .016)], a, b - a, 16), METAL, "lower" if name == "lower_arm" else "upper")
for name, at, bone in (("foot_joint", FOOT, "lower"), ("knee_joint", KNEE, "upper"), ("neck_joint", NECK, "head")):
    add(name, turned([(-.032, .030), (-.026, .036), (.026, .036), (.032, .030)], at, Vector((0, 1, 0)), 24), METAL, bone)
add("shade", turned([(.00, .045), (.05, .060), (.09, .075), (.25, .165), (.262, .165), (.262, .150), (.10, .062)], NECK, look_dir), PAINT, "head")
bulb = bmesh.new()
bmesh.ops.create_uvsphere(bulb, u_segments=24, v_segments=14, radius=.062)
bmesh.ops.translate(bulb, verts=bulb.verts, vec=NECK + look_dir.normalized() * .215)
add("bulb", bulb, BULB, "head", ink=False)

table = bmesh.new()
bmesh.ops.create_grid(table, x_segments=1, y_segments=1, size=30)
add("table", table, look.two_tone("table", "#2F6F6A", "#1F4F4D"), ink=False)

# Animation: rest, a small dip the wrong way (anticipation), the look up, an overshoot, settle, a nod.
# Holds drift by a degree or two on purpose: a pose that is truly frozen reads as a stuck render.
POSES = [  # frame, lower, upper, head (degrees)
    (1, 0, 0, 0), (12, 1, 2, -4), (20, 4, 7, -13), (32, -5, -8, 40), (38, -3, -5, 31), (48, -4, -6, 34),
    (56, -3, -5, 32), (60, -4, -5, 24), (65, -4, -6, 36), (LAST, -4, -6, 34)]
for frame, *angles in POSES:
    for name, angle in zip(("lower", "upper", "head"), angles):
        bone = rig.pose.bones[name]
        bone.rotation_mode = "XYZ"
        bone.rotation_euler.z = math.radians(angle)
        bone.keyframe_insert("rotation_euler", index=2, frame=frame)

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 3.0, 0.0
sun.rotation_euler = Vector((.45, .75, -1.0)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = look.srgb("#F2C879")
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.lens = 62
camera.location = (.60, -3.9, 1.15)
camera.rotation_euler = (Vector((.07, 0, .46)) - camera.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(camera)
scene.camera = camera

scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = args.scale
scene.render.fps, scene.frame_start, scene.frame_end = 24, 1, LAST

# Gates before pixels: no render if the geometry is wrong.
frames = list(range(1, LAST + 1, args.step))
problems = (gates.in_frame(["base", "shade", "knee_joint"], frames)
            + gates.not_crossing([("shade", "base"), ("shade", "table"), ("shade", "lower_arm"), ("bulb", "base")], frames)
            + gates.on_ground("base", frames=frames))
(out / "gates.json").write_text(json.dumps({"passed": not problems, "problems": problems}, indent=1), encoding="utf-8")
print("GATES", "PASS" if not problems else "FAIL", *problems, sep="\n  ")
bpy.ops.wm.save_as_mainfile(filepath=str(out / "lamp.blend"), compress=True)
if problems:
    sys.exit(1)

for frame in frames:
    scene.frame_set(frame)
    scene.render.filepath = str(out / "frames" / f"f_{frame:04d}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERED", len(frames), "frames in", out / "frames")

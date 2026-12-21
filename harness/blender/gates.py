"""Geometry gates that run inside Blender, before anyone spends time looking at a render.

    in_frame(["head"], frames=[1, 24, 48])           is the subject inside the safe area?
    not_crossing([("shade", "base")], frames=[...])  do two parts pass through each other?
    on_ground("base")                                does it stand on the floor?

Each returns a list of problems in plain words. An empty list means it passed.
"""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# Fractions of the picture, origin at the bottom left. Leaves room for the buttons and captions
# that phone apps draw over vertical video. These are cautious defaults: measure your own platform.
SAFE = {"left": 0.04, "right": 0.88, "bottom": 0.22, "top": 0.90}


def _evaluated(name):
    return bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())


def _world_vertices(name):
    obj = _evaluated(name)
    mesh = obj.to_mesh()
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    obj.to_mesh_clear()
    return points


def _tree(name):
    obj = _evaluated(name)
    mesh = obj.to_mesh()
    tree = BVHTree.FromPolygons([obj.matrix_world @ v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons])
    obj.to_mesh_clear()
    return tree


def _at_frames(frames, check):
    scene, problems = bpy.context.scene, []
    before = scene.frame_current
    # Measure the parts, not the ink shell that `look.outline` puts around them.
    shells = [m for o in scene.objects for m in o.modifiers if m.name == "outline" and m.show_viewport]
    for shell in shells:
        shell.show_viewport = False
    try:
        for frame in frames or [before]:
            scene.frame_set(frame)
            problems += [f"frame {frame}: {p}" for p in check()]
    finally:
        for shell in shells:
            shell.show_viewport = True
        scene.frame_set(before)
    return problems


def in_frame(names, frames=None, safe=SAFE):
    scene = bpy.context.scene

    def check():
        found = []
        for name in names:
            seen = [world_to_camera_view(scene, scene.camera, Vector(p)) for p in _world_vertices(name)]
            if min(p.z for p in seen) <= 0:
                found.append(f"{name} is behind the camera")
                continue
            xs, ys = [p.x for p in seen], [p.y for p in seen]
            for side, out in (("left", min(xs) < safe["left"]), ("right", max(xs) > safe["right"]),
                              ("bottom", min(ys) < safe["bottom"]), ("top", max(ys) > safe["top"])):
                if out:
                    found.append(f"{name} leaves the safe area on the {side}")
        return found

    return _at_frames(frames, check)


def not_crossing(pairs, frames=None):
    def check():
        return [f"{a} passes through {b} ({len(hits)} face pairs)"
                for a, b in pairs if (hits := _tree(a).overlap(_tree(b)))]

    return _at_frames(frames, check)


def on_ground(name, floor=0.0, tolerance=0.004, frames=None):
    def check():
        gap = min(p.z for p in _world_vertices(name)) - floor
        if abs(gap) <= tolerance:
            return []
        return [f"{name} {'floats' if gap > 0 else 'sinks'} {abs(gap) * 1000:.0f} mm"]

    return _at_frames(frames, check)

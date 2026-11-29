"""Render a posed character straight down for Reanimated Death's player sprite.

Run it on the computer that has Blender and the character file:

    blender aveturn.blend --background --python render_topdown.py -- \
        --out ../../public/assets/sprites/player.png --action RiflePose

Options (all optional):
    --out PATH        PNG to write (default: player.png next to this script)
    --size PX         square image size (default 512)
    --action NAME     armature action to apply, e.g. a rifle-aim pose
    --frame N         frame of that action to render (default: the action's first frame)
    --forward AXIS    which way the character faces in the .blend: -Y (Blender default), +Y, +X or -X
    --objects A,B     only render these objects (default: everything visible)
    --margin F        empty space around the character, as a fraction (default 0.08)
    --engine E        eevee (default), cycles (no GPU needed) or workbench

The character is turned so it faces RIGHT in the image, on a transparent
background, which is what the game expects (facing: 'right' in src/data/assets.js).
"""
import argparse
import math
import sys

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for i in range(len(argv) - 1):   # "--forward -Y" would read -Y as a flag
        if argv[i] == "--forward": argv[i:i + 2] = [f"--forward={argv[i + 1]}", ""]
    argv = [a for a in argv if a]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="//player.png")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--action", default=None)
    ap.add_argument("--frame", type=int, default=None)
    ap.add_argument("--forward", default="-Y", choices=["-Y", "+Y", "+X", "-X"])
    ap.add_argument("--objects", default=None)
    ap.add_argument("--margin", type=float, default=0.08)
    ap.add_argument("--engine", default="eevee", choices=["eevee", "cycles", "workbench"])
    return ap.parse_args(argv)


def apply_pose(action_name, frame):
    scene = bpy.context.scene
    if not action_name:
        if frame is not None:
            scene.frame_set(frame)
        return
    action = bpy.data.actions.get(action_name)
    if action is None:
        names = ", ".join(a.name for a in bpy.data.actions) or "none"
        sys.exit(f"Action '{action_name}' not found. Actions in this file: {names}")
    for ob in scene.objects:
        if ob.type == "ARMATURE":
            ob.animation_data_create()
            ob.animation_data.action = action
    scene.frame_set(frame if frame is not None else int(action.frame_range[0]))


def render_targets(names):
    scene = bpy.context.scene
    if names:
        wanted = {n.strip() for n in names.split(",")}
        for ob in scene.objects:
            if ob.type in {"MESH", "CURVE", "SURFACE", "META", "FONT"}:
                ob.hide_render = ob.name not in wanted and (ob.parent is None or ob.parent.name not in wanted)
    return [ob for ob in scene.objects if ob.type in {"MESH", "CURVE", "SURFACE", "META", "FONT"} and not ob.hide_render and ob.visible_get()]


def world_bounds(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    lo = Vector((math.inf,) * 3)
    hi = Vector((-math.inf,) * 3)
    for ob in objects:
        ev = ob.evaluated_get(depsgraph)
        mesh = ev.to_mesh()
        for v in mesh.vertices:
            p = ev.matrix_world @ v.co
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
        ev.to_mesh_clear()
    if lo.x == math.inf:
        sys.exit("Nothing to render: no visible mesh objects found.")
    return lo, hi


def setup_render(size, out, engine):
    scene = bpy.context.scene
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 64
        scene.cycles.device = "CPU"
    elif engine == "workbench":
        scene.render.engine = "BLENDER_WORKBENCH"
    else:
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = out


def add_camera(lo, hi, forward, margin):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("RD_TopDown")
    cam_data.type = "ORTHO"
    # Centre on the character's origin (its armature, else the world origin) so the
    # body sits in the middle of the image and turns in place in the game.
    arm = next((o for o in scene.objects if o.type == "ARMATURE" and o.visible_get()), None)
    centre = arm.matrix_world.translation.copy() if arm else Vector((0.0, 0.0, 0.0))
    reach = max(abs(lo.x - centre.x), abs(hi.x - centre.x), abs(lo.y - centre.y), abs(hi.y - centre.y))
    cam_data.ortho_scale = 2 * reach * (1 + 2 * margin)
    cam_data.clip_end = (hi.z - lo.z) + 100
    cam = bpy.data.objects.new("RD_TopDown", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (centre.x, centre.y, hi.z + 10)
    # Looking straight down, image-right is world +X. Spin the camera so the
    # character's forward axis lands on image-right.
    spin = {"+X": 0.0, "-Y": -math.pi / 2, "+Y": math.pi / 2, "-X": math.pi}[forward]
    cam.rotation_euler = (0.0, 0.0, spin)
    scene.camera = cam
    return cam


def add_light():
    light_data = bpy.data.lights.new("RD_Sun", "SUN")
    light_data.energy = 3.0
    light = bpy.data.objects.new("RD_Sun", light_data)
    light.rotation_euler = (math.radians(25), math.radians(-15), 0)
    bpy.context.scene.collection.objects.link(light)


def main():
    args = parse_args()
    apply_pose(args.action, args.frame)
    objects = render_targets(args.objects)
    lo, hi = world_bounds(objects)
    setup_render(args.size, args.out, args.engine)
    add_camera(lo, hi, args.forward, args.margin)
    add_light()
    bpy.ops.render.render(write_still=True)
    print(f"[render_topdown] wrote {bpy.path.abspath(args.out)}")


main()

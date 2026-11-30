"""Render top-down animation frames of a Mixamo-rigged character (Reanimated Death's zombies).

    blender -b --python render_zombie_frames.py -- <character.glb> <clip.glb> <out prefix> <frames> [ortho=2.4] [size=384] [hold]

Poses the character with each frame of the clip (bones matched by name, 'mixamorig:' ignored, rotations
only so the clip stays in place), looks straight down with the character facing image-right, and writes
<out prefix>01.png ... <out prefix>NN.png (transparent PNGs).

The camera centres on the head/shoulders of the FIRST frame. Without `hold` it re-centres every frame
(good for walk loops: the body turns about its chest in game). With `hold` it keeps the first frame's
centre, so a death clip falls away from where the zombie stood. Frames are spread evenly over the clip,
and with `hold` the last frame is the clip's final pose.
"""
import bpy, sys, math, os
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
CHAR, CLIP, PREFIX = argv[:3]
N = int(argv[3])
ORTHO = float(argv[4]) if len(argv) > 4 else 2.4
SIZE = int(argv[5]) if len(argv) > 5 else 384
HOLD = len(argv) > 6 and argv[6] == 'hold'


def imp(p):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    return [o for o in bpy.data.objects if o not in before]


def key(n):
    return n.split(':')[-1]


def clip_range():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    imp(CLIP)
    a = bpy.data.actions[-1]
    return a.frame_range[0], a.frame_range[1]


def pose(frame):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    tgt = next(o for o in imp(CHAR) if o.type == 'ARMATURE')
    sobj = imp(CLIP)
    src = next(o for o in sobj if o.type == 'ARMATURE')
    src.animation_data_create(); src.animation_data.action = bpy.data.actions[-1]
    sc.frame_set(int(frame), subframe=frame - int(frame))
    bpy.context.view_layer.update()
    sb_by = {key(b.name): b for b in src.pose.bones}
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    walk(next(b for b in tgt.data.bones if b.parent is None))
    rot = lambda m: m.to_quaternion()
    for name in order:
        sb = sb_by.get(key(name))
        if not sb: continue
        tb = tgt.pose.bones[name]
        delta = rot(src.matrix_world @ sb.matrix) @ rot(src.matrix_world @ sb.bone.matrix_local).inverted()
        want = delta @ rot(tgt.matrix_world @ tb.bone.matrix_local)
        bpy.context.view_layer.update()
        cur = tgt.matrix_world @ tb.matrix
        head, scl = cur.translation, cur.to_scale()   # keep the world scale (these rigs are in cm, armature scale 0.01)
        tb.matrix = tgt.matrix_world.inverted() @ Matrix.LocRotScale(head, want, scl)
    bpy.context.view_layer.update()
    for o in sobj: bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.data.objects:   # only render skinned meshes (some models carry a stray helper sphere)
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers): o.hide_render = True
    return tgt


def chest(tgt):
    def wpos(n):
        b = next((b for b in tgt.pose.bones if key(b.name) == n), None)
        return tgt.matrix_world @ b.head if b else None
    h, l, r = wpos('Head'), wpos('LeftShoulder'), wpos('RightShoulder')
    pts = [p for p in (h, (l + r) / 2 if l and r else None) if p]
    return sum(pts, Vector()) / len(pts)


def render(out, centre):
    sc = bpy.context.scene
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = out
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cd.ortho_scale = ORTHO; cd.clip_end = 200
    cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
    cam.location = (centre.x, centre.y, 20); cam.rotation_euler = (0, 0, -math.pi / 2)   # glTF +Z forward = Blender -Y -> image right
    sc.camera = cam
    ld = bpy.data.lights.new("Sun", "SUN"); ld.energy = 3.0
    lo = bpy.data.objects.new("Sun", ld); lo.rotation_euler = (math.radians(25), math.radians(-15), 0)
    sc.collection.objects.link(lo)
    bpy.ops.render.render(write_still=True)


f0, f1 = clip_range()
os.makedirs(os.path.dirname(PREFIX) or '.', exist_ok=True)
fixed = None
for i in range(N):
    fr = f0 + (f1 - f0) * (i / (N - 1) if HOLD and N > 1 else i / N)
    tgt = pose(fr)
    c = chest(tgt)
    if fixed is None: fixed = c
    out = f"{PREFIX}{i + 1:02d}.png"
    render(out, fixed if HOLD else c)
    print(f"[zframes] frame {fr:.1f} -> {out}")

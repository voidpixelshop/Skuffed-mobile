"""Render a top-down walk cycle for Reanimated Death's player, one PNG per frame.

    blender -b --python render_walk_frames.py -- <character.glb> <mixamo walk clip.glb> <gun.glb> <out dir> [frames=8] [ortho=1.497] [name=player_walk_]

The clip may be .glb or a Mixamo .fbx (e.g. the Rifle 8-Way Locomotion Pack's 'walk left.fbx').
Animation-only Mixamo FBX files keep their first animated pose as the rest pose, so set the environment
variable REST_FBX to the pack's character file (Ch28_nonPBR.fbx, T-pose) to measure the clip against that.

Each frame: retarget one pose of the Mixamo clip onto the Avaturn rig (rotations only, so the
walk stays in place), put the gun in the hands (grip points from hybrid_engine weapons/*.json),
turn the body so the barrel faces image-right, centre the head/shoulders, and render with a
fixed orthographic camera. Keep `ortho` equal to the standing sprite's so both are the same size
(1.497 matches player.png; checked by rendering the aim pose through this script). Writes <out dir>/player_walk_01.png ... _NN.png.
"""
import bpy, sys, math, os
from mathutils import Matrix, Vector, Quaternion

STRIDE = {'UpLeg': 1.9, 'Leg': 1.3}   # leg swing multipliers (1 = as recorded)
if os.environ.get('STRIDE'):   # e.g. STRIDE=1 for sideways steps, which the forward-tuned boost over-swings
    STRIDE = {k: 1 + (v - 1) * float(os.environ['STRIDE']) for k, v in STRIDE.items()}
argv = sys.argv[sys.argv.index("--") + 1:]
CHAR, CLIP, GUN, OUT = argv[:4]
OUT = os.path.abspath(OUT)   # Blender resolves a relative path against the .blend, not the shell folder
N = int(argv[4]) if len(argv) > 4 else 8
ORTHO = float(argv[5]) if len(argv) > 5 else 1.497
NAME = argv[6] if len(argv) > 6 else 'player_walk_'
SIZE = 512
GRIP_R = Vector((0.0, 0.0619, 0.1063)); GRIP_L = Vector((0.0384, -0.2076, 0.1191))   # tommygun.json hands, glTF -> Blender axes


def imp(p):
    before = set(bpy.data.objects)
    if p.lower().endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=p, automatic_bone_orientation=False)
    else: bpy.ops.import_scene.gltf(filepath=p)
    return [o for o in bpy.data.objects if o not in before]


def rot(m):
    return m.to_quaternion()


def rest_pose():
    path = os.environ.get('REST_FBX')
    if not path: return {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = next(o for o in imp(path) if o.type == 'ARMATURE')
    return {b.name.split(':')[-1]: rot(arm.matrix_world @ b.matrix_local) for b in arm.data.bones}


def frame_range():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    imp(CLIP)
    a = bpy.data.actions[-1]
    return a.frame_range[0], a.frame_range[1]


def render_one(frame, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    tgt = next(o for o in imp(CHAR) if o.type == 'ARMATURE')
    sobj = imp(CLIP)
    src = next(o for o in sobj if o.type == 'ARMATURE')
    src.animation_data_create(); src.animation_data.action = bpy.data.actions[-1]
    sc.frame_set(int(frame), subframe=frame - int(frame))
    bpy.context.view_layer.update()
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    walk(next(b for b in tgt.data.bones if b.parent is None))
    sb_by = {b.name.split(':')[-1]: b for b in src.pose.bones}   # 'mixamorig:', 'mixamorig10:' ... all match
    for name in order:
        sb = sb_by.get(name.split(':')[-1])
        if not sb: continue
        tb = tgt.pose.bones[name]
        rest = REST.get(sb.name.split(':')[-1]) or rot(src.matrix_world @ sb.bone.matrix_local)
        delta = rot(src.matrix_world @ sb.matrix) @ rest.inverted()
        k = STRIDE.get(name.replace('Left', '').replace('Right', ''))
        if k:   # exaggerate the leg swing so the steps read from straight above
            parent_delta = rot(tgt.matrix_world @ tgt.pose.bones[name].parent.matrix) @ rot(tgt.matrix_world @ tgt.pose.bones[name].parent.bone.matrix_local).inverted()
            local = parent_delta.inverted() @ delta
            if local.w < 0: local.negate()
            axis, ang = local.to_axis_angle()
            delta = parent_delta @ Quaternion(axis, ang * k)
        want = delta @ rot(tgt.matrix_world @ tb.bone.matrix_local)
        bpy.context.view_layer.update()
        head = (tgt.matrix_world @ tb.matrix).translation
        tb.matrix = tgt.matrix_world.inverted() @ (Matrix.Translation(head) @ want.to_matrix().to_4x4())
    bpy.context.view_layer.update()
    for o in sobj: bpy.data.objects.remove(o, do_unlink=True)

    def palm(side):
        h = tgt.pose.bones[side + 'Hand']; m = tgt.pose.bones.get(side + 'HandMiddle1')
        a = (tgt.matrix_world @ h.matrix).translation
        return (a + (tgt.matrix_world @ m.matrix).translation) / 2 if m else a
    pr, pl = palm('Right'), palm('Left')
    gobj = imp(GUN)
    groot = bpy.data.objects.new('Gun', None); sc.collection.objects.link(groot)
    for o in gobj:
        if o.parent is None: o.parent = groot
    # aim the barrel level along the body's facing (the walk clip carries the rifle low), grip in the right palm
    body_fwd = (tgt.matrix_world.to_3x3() @ Vector((0, 0, 1)))   # Avaturn faces glTF +Z
    hip = tgt.pose.bones['Hips']; body_fwd = (tgt.matrix_world @ hip.matrix).to_3x3() @ Vector((0, 0, 1))
    hand_dir = (pl - pr)
    fwd = Vector((hand_dir.x, hand_dir.y, 0)) if hand_dir.length > 0.15 else Vector((body_fwd.x, body_fwd.y, 0))
    fwd.normalize()
    gfwd = (GRIP_L - GRIP_R).normalized()
    def basis(f, u): r = f.cross(u); return Matrix((f, u, r)).transposed()
    up = Vector((0, 0, 1)); gup = (up - gfwd * up.dot(gfwd)).normalized()
    R = basis(fwd, up) @ basis(gfwd, gup).inverted()
    groot.matrix_world = Matrix.Translation(pr) @ R.to_4x4() @ Matrix.Translation(-GRIP_R)
    bpy.context.view_layer.update()

    # turn the scene about the armature origin so the barrel points -Y, then centre the head/shoulders there
    centre = tgt.matrix_world.translation.copy()
    spin = Matrix.Rotation(-math.pi / 2 - math.atan2(fwd.y, fwd.x), 4, 'Z')
    piv = Matrix.Translation(centre) @ spin @ Matrix.Translation(-centre)
    for o in bpy.data.objects:
        if o.parent is None: o.matrix_world = piv @ o.matrix_world
    bpy.context.view_layer.update()
    def wpos(n): return tgt.matrix_world @ tgt.pose.bones[n].head
    mid = (wpos('Head') + (wpos('LeftShoulder') + wpos('RightShoulder')) / 2) / 2
    d = Vector((mid.x - centre.x, mid.y - centre.y, 0))
    hips = tgt.pose.bones['Hips']
    hips.matrix = tgt.matrix_world.inverted() @ Matrix.Translation(-d) @ tgt.matrix_world @ hips.matrix
    groot.matrix_world = Matrix.Translation(-d) @ groot.matrix_world
    bpy.context.view_layer.update()

    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = out
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cd.ortho_scale = ORTHO; cd.clip_end = 200
    cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
    cam.location = (centre.x, centre.y, 20); cam.rotation_euler = (0, 0, -math.pi / 2)
    sc.camera = cam
    ld = bpy.data.lights.new("Sun", "SUN"); ld.energy = 3.0
    lo = bpy.data.objects.new("Sun", ld); lo.rotation_euler = (math.radians(25), math.radians(-15), 0)
    sc.collection.objects.link(lo)
    bpy.ops.render.render(write_still=True)
    print(f"[walk] frame {frame:.1f} -> {out}")


REST = rest_pose()
f0, f1 = frame_range()
os.makedirs(OUT, exist_ok=True)
for i in range(N):
    render_one(f0 + (f1 - f0) * i / N, os.path.join(OUT, f"{NAME}{i + 1:02d}.png"))

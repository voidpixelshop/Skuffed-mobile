"""Build simple starter .blend files for the Map 1 cutscenes, one per panel, for Jonah to edit.

    blender -b --factory-startup --python build_cutscenes.py -- <out dir> [shot id ...]

Each file has a rough set made of boxes, the speaking character (from art/characters/*.glb) with a
Mixamo clip baked onto the rig, lip-sync keyframes from the line, lights, a camera with a slow move,
and render output set to //renders/<id>.mp4 (1280x720, 24 fps). Render it, then copy the mp4 to
public/assets/cutscenes/<id>.mp4 and the game plays it instead of the drawn panel (the caption and
speaker name are still drawn by the game, so keep the bottom quarter of the frame calm).
"""
import bpy, sys, os, math, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
ONLY = set(argv[1:])
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CHARS = os.path.join(ROOT, 'art', 'characters')
ANIM = os.path.normpath(os.path.join(ROOT, '..', 'hybrid_engine', 'assets', 'animations'))
FPS = 24
SPEAK_CPS = 15   # same as src/systems/talk.js

# the panels in src/data/map1.js (text copied here; keep in step if the script changes)
SHOTS = {
    'intro_01': dict(set='tower', text='Vale Dynamics HQ. 2:14 AM. Quarterly results are due at nine.'),
    'intro_02': dict(set='desk', who='Maya', clip='actions/sitting_talking.glb', text='Rook, lockdown just hit every floor. You seeing this?'),
    'intro_03': dict(set='monitor', who='Rook', clip='emotes/breathing_idle.glb', text='They clocked out hours ago.'),
    'intro_04': dict(set='badge', text='Get to the Security Hub. That terminal can open the building.'),
    'intro_05': dict(set='title', text='MAP 1: THE CORPORATE OFFICE'),
    'outro_01': dict(set='terminal', text='PROJECT LAZARUS. PHASE 3: WORKFORCE CONTINUITY.'),
    'outro_02': dict(set='vale', who='MrVale', clip='emotes/angry_gesture.glb', text='Death is only a gap in productivity. We closed it.'),
    'outro_03': dict(set='city', text="This isn't a leak, Rook. It's a rollout."),
    'outro_04': dict(set='stairs', who='Rook', clip='locomotion/walking.glb', text='Next stop, the garage.'),
}

MOUTH = {}
for cs, v in (('a', 'viseme_aa'), ('hkgqr', 'viseme_aa'), ('eiy', 'viseme_E'), ('ouw', 'viseme_O'),
              ('fvsztdcjxln', 'viseme_SS'), ('mbp', 'viseme_PP')):
    for c in cs: MOUTH[c] = v
VISEMES = ['viseme_aa', 'viseme_E', 'viseme_O', 'viseme_SS', 'viseme_PP']


# ---------------------------------------------------------------- basics
def new_file(shot_id, seconds):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = shot_id
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, int(seconds * FPS)
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    try: sc.view_settings.view_transform = 'AgX'
    except Exception: pass
    sc.render.filepath = f'//renders/{shot_id}.mp4'
    try:
        try: sc.render.image_settings.media_type = 'VIDEO'
        except Exception: pass
        sc.render.image_settings.file_format = 'FFMPEG'
        sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
        sc.render.ffmpeg.constant_rate_factor = 'MEDIUM'
    except Exception as e:
        print('[cutscene] video output not set:', e)
    w = bpy.data.worlds.new('World'); sc.world = w
    return sc


def world(color, strength=1.0):
    w = bpy.context.scene.world; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background')
    bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength


def mat(name, color, emit=0.0, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = (*color, 1)
        p.inputs['Emission Strength'].default_value = emit
    return m


def windows_mat(name, lit=0.25, scale=6.0, warm=(1.0, 0.78, 0.45), wall=(0.03, 0.035, 0.05)):
    """Building facade: a grid of windows, some lit."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes.get('Principled BSDF')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.0; brick.inputs['Scale'].default_value = scale
    brick.inputs['Mortar Size'].default_value = 0.05
    brick.inputs['Color1'].default_value = (1, 1, 1, 1); brick.inputs['Color2'].default_value = (0.2, 0.2, 0.2, 1)
    noise = nt.nodes.new('ShaderNodeTexWhiteNoise'); noise.noise_dimensions = '3D'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 1 - lit - 0.001; ramp.color_ramp.elements[1].position = 1 - lit
    snap = nt.nodes.new('ShaderNodeVectorMath'); snap.operation = 'SNAP'; snap.inputs[1].default_value = (1 / scale, 1 / scale, 1 / scale)
    nt.links.new(tc.outputs['Object'], brick.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], snap.inputs[0])
    nt.links.new(snap.outputs[0], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Value'], ramp.inputs['Fac'])
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY'
    nt.links.new(ramp.outputs['Color'], mix.inputs[0]); nt.links.new(brick.outputs['Fac'], mix.inputs[1])
    mix.inputs[1].default_value = 1
    p.inputs['Base Color'].default_value = (*wall, 1)
    p.inputs['Emission Color'].default_value = (*warm, 1)
    nt.links.new(mix.outputs[0], p.inputs['Emission Strength'])
    return m


def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    o.data.materials.append(m)
    return o


def plane(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = (size[0], size[1], 1)
    o.data.materials.append(m)
    return o


def text(body, loc, rot, size, m, align='CENTER', name=None):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name or ('Text ' + body[:16])
    o.data.body = body; o.data.size = size; o.data.align_x = align; o.data.align_y = 'CENTER'
    o.data.materials.append(m)
    return o


def light(kind, loc, energy, color=(1, 1, 1), rot=(0, 0, 0), size=1.0, name=None):
    ld = bpy.data.lights.new(name or kind, kind); ld.energy = energy; ld.color = color
    if hasattr(ld, 'size'): ld.size = size
    o = bpy.data.objects.new(ld.name, ld); o.location = loc; o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)
    return o


def camera(start, end, target, lens=35, target_end=None):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('Camera'); cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 500
    cam = bpy.data.objects.new('Camera', cd); sc.collection.objects.link(cam); sc.camera = cam
    aim = bpy.data.objects.new('Camera Target', None); sc.collection.objects.link(aim)
    con = cam.constraints.new('TRACK_TO'); con.target = aim; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    for f, loc, tgt in ((sc.frame_start, start, target), (sc.frame_end, end, target_end or target)):
        cam.location = loc; cam.keyframe_insert('location', frame=f)
        aim.location = tgt; aim.keyframe_insert('location', frame=f)
    return cam


# ---------------------------------------------------------------- characters
def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def key(n):
    return n.split(':')[-1]


def character(who, loc, facing_deg, clip, seconds, speak=None, speak_start=0.3, drop_to_seat=None, path_end=None):
    """Import an Avaturn character, bake `clip` onto it (rotations only), add lip sync for `speak`.
    facing_deg: 0 = facing the -Y axis (towards a camera standing at -Y)."""
    sc = bpy.context.scene
    objs = imp(os.path.join(CHARS, who + '.glb'))
    arm = next(o for o in objs if o.type == 'ARMATURE')
    root = bpy.data.objects.new(who, None); sc.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, math.radians(facing_deg))
    bpy.context.view_layer.update()
    for o in objs:   # hide unskinned helper meshes
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers): o.hide_render = o.hide_viewport = True
    hips = next(b for b in arm.pose.bones if key(b.name) == 'Hips')
    hips_rest_z = (arm.matrix_world @ hips.bone.head_local).z - root.location.z
    if drop_to_seat is not None:   # rotation-only retarget keeps the hips at standing height: sit them down
        root.location.z += drop_to_seat - hips_rest_z
    if path_end is not None:
        root.keyframe_insert('location', frame=sc.frame_start)
        root.location = path_end; root.keyframe_insert('location', frame=sc.frame_end)
        root.location = loc
    bpy.context.view_layer.update()

    # bake the clip
    sobj = imp(os.path.join(ANIM, clip))
    src = next(o for o in sobj if o.type == 'ARMATURE')
    for o in sobj:   # turn the clip's rig the same way as the character, so its rotations map body-relative
        if o.parent is None: o.matrix_world = Matrix.Rotation(math.radians(facing_deg), 4, 'Z') @ o.matrix_world
    act = bpy.data.actions[-1]
    src.animation_data_create(); src.animation_data.action = act
    f0, f1 = act.frame_range
    sb_by = {key(b.name): b for b in src.pose.bones}
    order = []
    def walk(b):
        order.append(b.name)
        for c in b.children: walk(c)
    walk(next(b for b in arm.data.bones if b.parent is None))
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    rot = lambda m: m.to_quaternion()
    for f in range(sc.frame_start, sc.frame_end + 1):
        cf = f0 + ((f - sc.frame_start) % max(1, int(f1 - f0)))
        sc.frame_set(int(cf)); bpy.context.view_layer.update()
        if path_end is not None:   # frame_set moved the root to the clip frame's place: put it back on this frame
            root.location = Vector(loc).lerp(Vector(path_end), (f - sc.frame_start) / max(1, sc.frame_end - sc.frame_start))
            bpy.context.view_layer.update()
        for name in order:
            sb = sb_by.get(key(name))
            if not sb: continue
            tb = arm.pose.bones[name]
            delta = rot(src.matrix_world @ sb.matrix) @ rot(src.matrix_world @ sb.bone.matrix_local).inverted()
            want = delta @ rot(arm.matrix_world @ tb.bone.matrix_local)
            bpy.context.view_layer.update()
            cur = arm.matrix_world @ tb.matrix
            tb.matrix = arm.matrix_world.inverted() @ Matrix.LocRotScale(cur.translation, want, cur.to_scale())
        bpy.context.view_layer.update()
        for name in order:
            if name in sb_by or key(name) in sb_by:
                pb = arm.pose.bones[name]
                pb.keyframe_insert('rotation_quaternion', frame=f)
                pb.keyframe_insert('location', frame=f)
    for o in sobj: bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.actions.remove(act)
    sc.frame_set(sc.frame_start)

    # lip sync + blinks
    meshes = [o for o in objs if o.type == 'MESH' and o.data.shape_keys]
    def setk(names, values, f):
        for o in meshes:
            kbs = o.data.shape_keys.key_blocks
            for n in names:
                kb = kbs.get(n)
                if kb: kb.value = values.get(n, 0.0); kb.keyframe_insert('value', frame=f)
    if speak:
        start = sc.frame_start + int(speak_start * FPS)
        n = len(speak)
        for i in range(0, int(n / SPEAK_CPS * FPS) + 2, 2):
            ci = int(i / FPS * SPEAK_CPS)
            v = MOUTH.get(speak[ci].lower()) if ci < n else None
            setk(VISEMES, {v: 0.9} if v else {}, start + i)
    for f in range(sc.frame_start + 20, sc.frame_end, int(3.4 * FPS)):
        setk(['eyeBlinkLeft', 'eyeBlinkRight'], {}, f)
        setk(['eyeBlinkLeft', 'eyeBlinkRight'], {'eyeBlinkLeft': 1, 'eyeBlinkRight': 1}, f + 2)
        setk(['eyeBlinkLeft', 'eyeBlinkRight'], {}, f + 4)
    return root, arm


# ---------------------------------------------------------------- sets
def office_room(w=10, d=10, h=3.0, carpet=(0.12, 0.14, 0.18)):
    plane('Floor', (0, 0, 0), (w, d), mat('Carpet', carpet, rough=0.95))
    box('Back Wall', (0, d / 2, h / 2), (w, 0.1, h), mat('Wall', (0.32, 0.34, 0.36)))
    box('Ceiling', (0, 0, h), (w, d, 0.05), mat('Ceiling', (0.25, 0.25, 0.27)))
    for x in (-2.5, 0, 2.5):
        plane('Ceiling Light', (x, 0, h - 0.03), (1.2, 0.4), mat('Panel', (0.9, 0.95, 1.0), emit=2.0), rot=(math.pi, 0, 0))


def set_tower(sc):
    world((0.01, 0.015, 0.035), 1.0)
    plane('Ground', (0, 0, 0), (400, 400), mat('Asphalt', (0.02, 0.02, 0.025), rough=0.9))
    box('Vale Dynamics HQ', (0, 0, 45), (26, 26, 90), windows_mat('HQ windows', lit=0.18))
    box('HQ crown', (0, 0, 91), (20, 20, 3), mat('Crown', (0.05, 0.05, 0.07)))
    text('VALE DYNAMICS', (0, -13.2, 84), (math.pi / 2, 0, 0), 3.2, mat('Sign', (0.4, 0.85, 1.0), emit=6))
    random.seed(4)
    for i in range(14):
        a = i / 14 * math.tau; r = random.uniform(50, 90); h = random.uniform(20, 60)
        box(f'Building {i}', (math.cos(a) * r, math.sin(a) * r + 30, h / 2), (random.uniform(12, 22), random.uniform(12, 22), h),
            windows_mat(f'Windows {i}', lit=random.uniform(0.05, 0.2)))
    light('SUN', (0, 0, 50), 0.4, (0.55, 0.65, 1.0), rot=(math.radians(50), 0, math.radians(30)), name='Moon')
    camera((6, -75, 2.5), (4, -62, 4), (0, 0, 40), lens=24, target_end=(0, 0, 55))


def set_desk(sc, text_line):
    world((0.02, 0.02, 0.03), 0.5)
    office_room()
    box('Desk', (0, 0.05, 0.75), (1.8, 0.8, 0.05), mat('Desk wood', (0.32, 0.2, 0.12), rough=0.5))
    for x in (-0.85, 0.85): box('Desk leg', (x, 0.05, 0.37), (0.05, 0.75, 0.74), mat('Metal', (0.2, 0.2, 0.22), metal=0.8))
    box('Monitor', (0.8, 0.1, 1.0), (0.6, 0.04, 0.38), mat('Monitor case', (0.03, 0.03, 0.03)), rot=(0, 0, math.radians(25)))
    plane('Monitor screen', (0.79, 0.075, 1.0), (0.55, 0.33), mat('Screen glow', (0.4, 0.7, 1.0), emit=3), rot=(math.pi / 2, 0, math.radians(205)))
    box('Chair', (0, 1.05, 0.45), (0.55, 0.55, 0.08), mat('Chair', (0.05, 0.05, 0.06)))
    box('Chair back', (0, 1.32, 0.85), (0.55, 0.08, 0.7), mat('Chair', (0.05, 0.05, 0.06)))
    character('Maya', (0, 1.05, 0), 0, SHOTS['intro_02']['clip'], sc.frame_end / FPS, speak=text_line, drop_to_seat=0.52)
    light('AREA', (0, -1.5, 2.6), 120, (1.0, 0.95, 0.9), rot=(math.radians(40), 0, 0), size=2, name='Key')
    light('POINT', (0.5, 0.3, 1.1), 15, (0.4, 0.7, 1.0), name='Monitor spill')
    light('SPOT', (-1.5, 3, 2.5), 300, (1.0, 0.3, 0.25), rot=(math.radians(-50), 0, math.radians(200)), name='Red lockdown light')
    camera((-0.6, -2.3, 1.45), (-0.4, -1.8, 1.4), (0, 1.0, 1.1), lens=40)


def set_monitor(sc, text_line):
    world((0.01, 0.012, 0.02), 0.4)
    office_room(carpet=(0.1, 0.11, 0.13))
    box('CCTV wall', (0, 1.6, 1.4), (2.6, 0.1, 1.6), mat('Bezel', (0.02, 0.02, 0.02)))
    for i, (x, z) in enumerate(((-0.65, 1.8), (0.65, 1.8), (-0.65, 1.0), (0.65, 1.0))):
        plane(f'CCTV {i + 1}', (x, 1.54, z), (1.2, 0.72), mat(f'Feed {i}', (0.3, 0.42, 0.36), emit=0.35 if i else 0.55), rot=(math.pi / 2, 0, 0))
    green = mat('Overlay', (0.7, 1.0, 0.8), emit=4)
    text('CAM 04 · FLOOR 12', (-1.15, 1.52, 2.08), (math.pi / 2, 0, 0), 0.07, green, align='LEFT')
    text('● REC', (-0.15, 1.52, 2.08), (math.pi / 2, 0, 0), 0.07, mat('Rec', (1, 0.2, 0.2), emit=5), align='RIGHT')
    character('Rook', (0, 0.2, 0), 180, SHOTS['intro_03']['clip'], sc.frame_end / FPS, speak=text_line)
    light('POINT', (0, 1.0, 1.4), 40, (0.5, 0.8, 0.6), name='Screen glow')
    camera((0.55, -1.3, 1.75), (0.45, -0.9, 1.7), (0, 1.6, 1.4), lens=32)


def set_badge(sc):
    world((0.01, 0.01, 0.012), 0.3)
    plane('Desk top', (0, 0, 0), (2, 2), mat('Desk wood', (0.3, 0.18, 0.1), rough=0.45))
    card = box('Badge', (0, 0, 0.004), (0.54, 0.86, 0.006), mat('Card', (0.92, 0.92, 0.9), rough=0.3))
    box('Badge header', (0, 0.33, 0.009), (0.54, 0.18, 0.002), mat('Blue', (0.07, 0.15, 0.35)))
    box('Photo', (-0.13, 0.05, 0.009), (0.18, 0.24, 0.002), mat('Photo', (0.4, 0.33, 0.3)))
    top = (0, 0, 0)
    text('VALE DYNAMICS', (0, 0.33, 0.012), top, 0.06, mat('White ink', (1, 1, 1)))
    text('D. PARK\nACCOUNTS', (0.1, 0.05, 0.012), top, 0.045, mat('Ink', (0.05, 0.05, 0.05)), align='LEFT')
    text('EMPLOYEE OF THE MONTH', (0, -0.3, 0.012), top, 0.035, mat('Gold', (0.75, 0.55, 0.1), metal=1, rough=0.3))
    plane('Blood smear', (0.15, -0.12, 0.011), (0.25, 0.12), mat('Blood', (0.25, 0.01, 0.01), rough=0.2), rot=(0, 0, 0.6))
    light('SPOT', (0.6, -0.6, 1.4), 60, (1.0, 0.85, 0.65), rot=(math.radians(35), 0, math.radians(45)), size=0.3, name='Desk lamp')
    camera((0.05, -0.55, 1.1), (0.02, -0.35, 0.8), (0, 0, 0), lens=50)


def set_title(sc):
    world((0, 0, 0), 0)
    text('MAP 1', (0, 0, 0.55), (math.pi / 2, 0, 0), 0.35, mat('Green', (0.62, 0.89, 0.42), emit=5))
    text('THE CORPORATE\nOFFICE', (0, 0, -0.15), (math.pi / 2, 0, 0), 0.5, mat('White', (0.9, 0.94, 0.9), emit=3))
    camera((0, -5.5, 0.2), (0, -4.6, 0.2), (0, 0, 0.2), lens=35)


def set_terminal(sc):
    world((0.005, 0.01, 0.008), 0.3)
    box('Terminal', (0, 0.05, 1.2), (1.4, 0.12, 0.9), mat('Case', (0.04, 0.045, 0.05)))
    plane('Terminal screen', (0, -0.02, 1.2), (1.25, 0.78), mat('Black glass', (0.0, 0.02, 0.01), emit=0.5), rot=(math.pi / 2, 0, 0))
    lines = ['> AUTH LEVEL 4 ... OK', '> OPEN /lazarus/phase3', '', 'PROJECT LAZARUS', 'PHASE 3: WORKFORCE CONTINUITY', 'STATUS: ROLLOUT IN PROGRESS', 'SITES: 1 OF 214']
    for i, l in enumerate(lines):
        if l: text(l, (-0.56, -0.03, 1.5 - i * 0.09), (math.pi / 2, 0, 0), 0.055, mat(f'Line {i}', (0.3, 1.0, 0.6) if i >= 3 else (0.2, 0.7, 0.4), emit=4), align='LEFT')
    light('POINT', (0, -0.6, 1.2), 20, (0.3, 1, 0.6), name='Screen glow')
    camera((0.25, -2.0, 1.25), (0.05, -1.25, 1.22), (0, 0, 1.2), lens=35)


def set_vale(sc, text_line):
    world((0.01, 0.01, 0.015), 0.3)
    plane('Floor', (0, 0, 0), (8, 8), mat('Dark wood', (0.08, 0.05, 0.035), rough=0.4))
    box('Back wall', (0, 1.6, 1.5), (6, 0.1, 3), mat('Panelled wall', (0.12, 0.1, 0.09)))
    plane('Window light', (0, 1.54, 1.6), (2.2, 1.6), mat('Night sky', (0.25, 0.35, 0.6), emit=1.5), rot=(math.pi / 2, 0, math.pi))
    blind = mat('Blinds', (0.05, 0.05, 0.05))
    for i in range(14): box(f'Blind {i}', (0, 1.5, 0.85 + i * 0.11), (2.3, 0.02, 0.05), blind)
    box('Exec desk', (0, -0.5, 0.38), (2.0, 0.9, 0.06), mat('Exec wood', (0.15, 0.07, 0.04), rough=0.3))
    character('MrVale', (0, 0.35, 0), 0, SHOTS['outro_02']['clip'], sc.frame_end / FPS, speak=text_line)
    light('AREA', (-1.2, -1.6, 2.2), 90, (1.0, 0.85, 0.7), rot=(math.radians(50), 0, math.radians(-30)), size=1.5, name='Key')
    light('AREA', (0, 2.6, 2.0), 150, (0.5, 0.6, 1.0), rot=(math.radians(-60), 0, 0), size=2, name='Rim')
    cam = camera((0, -2.6, 1.55), (0, -2.3, 1.55), (0, 0.35, 1.45), lens=40)
    rec = text('● REC  VIDEO LOG 0117', (-0.55, 0.3, -2), (0, 0, 0), 0.04, mat('Rec', (1, 0.2, 0.2), emit=6), align='LEFT')
    rec.parent = cam; rec.location = (-0.33, 0.17, -1)


def set_city(sc):
    world((0.015, 0.02, 0.05), 1.0)
    plane('Ground', (0, 0, 0), (600, 600), mat('Ground', (0.02, 0.02, 0.02)))
    random.seed(9)
    for i in range(60):
        x = random.uniform(-150, 150); y = random.uniform(40, 260); h = random.uniform(15, 90)
        box(f'Tower {i}', (x, y, h / 2), (random.uniform(10, 24), random.uniform(10, 24), h), windows_mat(f'City windows {i}', lit=random.uniform(0.05, 0.25)))
    frame = mat('Window frame', (0.02, 0.02, 0.02))
    for x in (-3.2, 0, 3.2): box('Mullion', (x, 8, 30), (0.15, 0.15, 6), frame)
    box('Sill', (0, 8, 27.2), (7, 0.6, 0.3), frame)
    light('SUN', (0, 0, 50), 0.3, (0.6, 0.7, 1.0), rot=(math.radians(60), 0, 0), name='Moon')
    camera((0, 0, 30), (0.5, 2, 30), (0, 100, 25), lens=24)


def set_stairs(sc, text_line):
    world((0.01, 0.01, 0.01), 0.2)
    concrete = mat('Concrete', (0.25, 0.25, 0.24), rough=0.9)
    for i in range(12):
        box(f'Step {i}', (0, i * 0.3, 2.0 - i * 0.18 - 0.09), (1.4, 0.3, 0.18), concrete)
    plane('Landing', (0, 4.6, -0.18), (2, 2), concrete)
    box('Wall L', (-0.8, 2.2, 1.0), (0.1, 6, 4), mat('Stair wall', (0.2, 0.22, 0.2)))
    box('Wall R', (0.8, 2.2, 1.0), (0.1, 6, 4), mat('Stair wall', (0.2, 0.22, 0.2)))
    text('EXIT', (0, 5.3, 2.0), (math.pi / 2, 0, 0), 0.3, mat('Exit sign', (0.2, 1, 0.3), emit=8))
    text('B1 · GARAGE', (0.74, 4.0, 1.0), (math.pi / 2, 0, -math.pi / 2), 0.15, mat('Paint', (0.9, 0.8, 0.2)))
    light('POINT', (0, 2.5, 3.2), 90, (1.0, 0.25, 0.2), name='Emergency light')
    light('AREA', (0, -1.0, 3.6), 40, (0.8, 0.85, 1.0), rot=(math.radians(20), 0, 0), size=1.5, name='Fill')
    light('POINT', (0, 5.0, 1.8), 20, (0.3, 1.0, 0.4), name='Exit glow')
    # walk down: from the top step to the landing (walking in place on the rig, the root slides)
    character('Rook', (0, -0.2, 2.0), 180, SHOTS['outro_04']['clip'], sc.frame_end / FPS, speak=text_line, path_end=(0, 3.6, -0.18))
    camera((0.3, -1.6, 3.4), (0.3, 1.0, 2.2), (0, 1.0, 1.6), lens=28, target_end=(0, 4.0, 0.6))


# ---------------------------------------------------------------- build
os.makedirs(OUT, exist_ok=True)
for sid, s in SHOTS.items():
    if ONLY and sid not in ONLY: continue
    secs = max(3.5, len(s['text']) / SPEAK_CPS + 1.5)
    sc = new_file(sid, secs)
    kind = s['set']
    if kind in ('desk', 'monitor', 'vale', 'stairs'): globals()['set_' + kind](sc, s['text'])
    else: globals()['set_' + kind](sc)
    note = bpy.data.texts.new('SHOT NOTES')
    note.write(f"{sid}: {s.get('who', 'no on-screen speaker')}\nLine: {s['text']}\n\n"
               f"Render (Ctrl+F12) writes //renders/{sid}.mp4. Copy it to Skuffed-mobile/public/assets/cutscenes/{sid}.mp4.\n"
               "The game draws the caption over the bottom quarter, so keep faces in the top 3/4.\n"
               "Lip sync = shape-key keyframes (viseme_*) at 15 letters/s from 0.3 s; the body animation is baked onto the rig.\n")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, sid + '.blend'))
    print('[cutscene] saved', sid)

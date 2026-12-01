"""Render top-down frames of a mix-and-match Avaturn zombie (the zombiegrowlface models).

    blender -b --python render_zombie_variant.py -- head=<a.glb> outfit=<b.glb> face=<c.glb> clip=<clip.glb>
        out=<out prefix> n=8 [ortho=2.4] [size=384] [hold=1] [seed=1] [tilt=38] [facefrom=0]

  head    the model whose head, hair, skin and rig are used
  outfit  the model whose clothes, shoes and bare-skin pieces are used (refitted to the head model's body;
          the skin takes the head model's skin material)
  face    the model whose growl animation drives the face (its shape keys, sampled at the most
          expressive moments: one per frame, so the snarl changes as the zombie walks)
  clip    body animation (bones matched by name, rotations only so it stays in place)
  hold    death clips: keep the first frame's centre and end on the clip's last pose
  seed    where the blood splatters land
  tilt    degrees the head (and a bit of the neck) is tipped back so the face shows from above

Eyes are made opaque. Blood is a 3D noise pattern on each mesh's rest position (so it sticks to the body
while it moves), mixed into the colour of the skin, clothes and hair. Writes <out>01.png ... (transparent).
"""
import bpy, sys, math, os, json, tempfile
from mathutils import Matrix, Vector

A = dict(x.split('=', 1) for x in sys.argv[sys.argv.index("--") + 1:])
HEAD, OUTFIT, FACE, CLIP, OUT = A['head'], A.get('outfit', A['head']), A.get('face', A['head']), A['clip'], A['out']
OUT = os.path.abspath(OUT)   # opening the temp .blend changes what a relative path means
N = int(A.get('n', 8)); ORTHO = float(A.get('ortho', 2.4)); SIZE = int(A.get('size', 384))
HOLD = A.get('hold') == '1'; SEED = int(A.get('seed', 1)); TILT = math.radians(float(A.get('tilt', 70)))
FACEFROM = int(A.get('facefrom', 0))   # offset into the chosen face moments (so two looks sharing a face differ)
TMP = os.path.join(tempfile.gettempdir(), 'zvariant_' + os.path.basename(OUT).strip('_') + '.blend')
FACE_MESHES = ('Head_Mesh', 'Teeth_Mesh', 'Tongue_Mesh', 'EyeAO_Mesh', 'Eyelash_Mesh', 'Eye_Mesh')
OUTFIT_PARTS = ('avaturn_look', 'avaturn_shoes', 'Body_Mesh')
NO_BLOOD = ('Eye', 'Teeth', 'Tongue', 'Eyelash', 'EyeAO', 'glasses')


def imp(p):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    return [o for o in bpy.data.objects if o not in before]


def key(n):
    return n.split(':')[-1]


def base(n):
    return n.split('.')[0]


def bone_order(arm):
    out = []
    def walk(b):
        out.append(b.name)
        for c in b.children: walk(c)
    walk(next(b for b in arm.data.bones if b.parent is None))
    return out


def strip_anim(objs):
    for o in objs:
        if o.animation_data: o.animation_data.action = None
        if o.type == 'MESH' and o.data.shape_keys and o.data.shape_keys.animation_data:
            o.data.shape_keys.animation_data.action = None


# ---------------------------------------------------------------- 1. face moments from the growl animation
def face_moments(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objs = imp(FACE)
    act = next(a for a in bpy.data.actions)
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    meshes = [o for o in objs if o.type == 'MESH' and base(o.name) in FACE_MESHES and o.data.shape_keys]
    head = next(o for o in meshes if base(o.name) == 'Head_Mesh')
    kb = head.data.shape_keys.key_blocks
    def score():
        g = lambda k: kb[k].value if k in kb else 0
        return (g('jawOpen') + 0.6 * (g('mouthStretchLeft') + g('mouthStretchRight')) + 0.5 * (g('mouthUpperUpLeft') + g('mouthUpperUpRight'))
                + 0.4 * (g('noseSneerLeft') + g('noseSneerRight')) + 0.3 * (g('browDownLeft') + g('browDownRight')) - 0.5 * (g('eyeBlinkLeft') + g('eyeBlinkRight')))
    samples = []
    sc = bpy.context.scene
    for f in range(f0, f1, 3):
        sc.frame_set(f)
        samples.append((score(), f))
    # the most expressive moment in each of n even slices of the animation
    picks = []
    for i in range(n):
        seg = samples[len(samples) * i // n: max(len(samples) * (i + 1) // n, len(samples) * i // n + 1)]
        picks.append(max(seg)[1])
    picks = picks[FACEFROM % n:] + picks[:FACEFROM % n]
    out = []
    for f in picks:
        sc.frame_set(f)
        out.append({base(o.name): {k.name: round(k.value, 4) for k in o.data.shape_keys.key_blocks[1:]} for o in meshes})
    print('[zvariant] face frames', picks)
    return out


# ---------------------------------------------------------------- 2. build the variant once, save to a temp .blend
def blood_material(mat, seed, amount):
    if not mat or not mat.use_nodes: return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bsdf: return
    col_in = bsdf.inputs['Base Color']
    src = col_in.links[0].from_socket if col_in.is_linked else None
    attr = nt.nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'restpos'; attr.attribute_type = 'GEOMETRY'
    off = nt.nodes.new('ShaderNodeVectorMath'); off.operation = 'ADD'
    off.inputs[1].default_value = (seed * 7.31, seed * 3.17, seed * 5.53)
    nt.links.new(attr.outputs['Vector'], off.inputs[0])
    big = nt.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 3.2; big.inputs['Detail'].default_value = 2.0
    small = nt.nodes.new('ShaderNodeTexNoise'); small.inputs['Scale'].default_value = 14.0; small.inputs['Detail'].default_value = 4.0
    nt.links.new(off.outputs['Vector'], big.inputs['Vector']); nt.links.new(off.outputs['Vector'], small.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'MULTIPLY_ADD'
    nt.links.new(small.outputs['Fac'], mix.inputs[0]); mix.inputs[1].default_value = 0.35; nt.links.new(big.outputs['Fac'], mix.inputs[2])
    ramp = nt.nodes.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = 0.73 + amount; ramp.inputs['From Max'].default_value = 0.76 + amount
    nt.links.new(mix.outputs['Value'], ramp.inputs['Value'])
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'MIX'
    nt.links.new(ramp.outputs['Result'], mixc.inputs['Factor'])
    if src: nt.links.new(src, mixc.inputs['A'])
    else: mixc.inputs['A'].default_value = col_in.default_value
    mixc.inputs['B'].default_value = (0.11, 0.006, 0.004, 1)
    nt.links.new(mixc.outputs['Result'], col_in)
    # wet: a bit glossier where the blood is
    rough = bsdf.inputs['Roughness']
    if not rough.is_linked:
        r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough.default_value; r.inputs['To Max'].default_value = 0.3
        nt.links.new(ramp.outputs['Result'], r.inputs['Value']); nt.links.new(r.outputs['Result'], rough)


def opaque(mat):
    if not mat or not mat.use_nodes: return
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            a = n.inputs['Alpha']
            for l in list(a.links): mat.node_tree.links.remove(l)
            a.default_value = 1.0
    try: mat.surface_render_method = 'DITHERED'
    except Exception: pass
    mat.blend_method = 'OPAQUE'


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a_objs = imp(HEAD)
    arm = next(o for o in a_objs if o.type == 'ARMATURE')
    strip_anim(a_objs)
    for o in a_objs:   # stray helper sphere etc.
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers): bpy.data.objects.remove(o, do_unlink=True)
    if os.path.abspath(OUTFIT) != os.path.abspath(HEAD):
        body_mat = next(o for o in arm.children if base(o.name) == 'Body_Mesh').active_material
        for o in list(arm.children):
            if o.type == 'MESH' and base(o.name) in OUTFIT_PARTS: bpy.data.objects.remove(o, do_unlink=True)
        b_objs = imp(OUTFIT)
        barm = next(o for o in b_objs if o.type == 'ARMATURE')
        strip_anim(b_objs)
        keep = [o for o in b_objs if o.type == 'MESH' and base(o.name) in OUTFIT_PARTS]
        # pose B's rig into A's rest shape, so its clothes take A's proportions, then bake that in
        for name in bone_order(barm):
            if name not in arm.data.bones: continue
            want = arm.matrix_world @ arm.data.bones[name].matrix_local
            bpy.context.view_layer.update()
            barm.pose.bones[name].matrix = barm.matrix_world.inverted() @ want
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for o in keep:
            ev = o.evaluated_get(dg).data
            cos = [v.co.copy() for v in ev.vertices]
            mw = o.matrix_world.copy()
            for v, c in zip(o.data.vertices, cos): v.co = c
            o.parent = arm; o.matrix_world = mw
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = arm
            if base(o.name) == 'Body_Mesh' and body_mat: o.data.materials[0] = body_mat   # bare skin in the head model's skin tone
        for o in b_objs:
            if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    done = set()
    for o in arm.children:
        if o.type != 'MESH': continue
        at = o.data.attributes.new('restpos', 'FLOAT_VECTOR', 'POINT')
        mw = o.matrix_world
        at.data.foreach_set('vector', [c for v in o.data.vertices for c in (mw @ v.co)])
        for m in o.data.materials:
            if not m or m.name in done: continue
            done.add(m.name)
            if base(o.name) == 'Eye_Mesh': opaque(m)
            elif not any(s in o.name for s in NO_BLOOD):
                blood_material(m, SEED, 0.07 if 'hair' in o.name else 0.05 if 'shoes' in o.name else 0.0)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=TMP)


# ---------------------------------------------------------------- 3. per frame: pose, face, tilt, render
def clip_range():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    imp(CLIP)
    a = bpy.data.actions[-1]
    return a.frame_range[0], a.frame_range[1]


def pose(frame, face):
    bpy.ops.wm.open_mainfile(filepath=TMP)
    sc = bpy.context.scene
    tgt = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    acts = set(bpy.data.actions)
    sobj = imp(CLIP)
    src = next(o for o in sobj if o.type == 'ARMATURE')
    src.animation_data_create(); src.animation_data.action = next(a for a in bpy.data.actions if a not in acts)   # the clip's (the .blend also holds the models' own)
    sc.frame_set(int(frame), subframe=frame - int(frame))
    bpy.context.view_layer.update()
    sb_by = {key(b.name): b for b in src.pose.bones}
    rot = lambda m: m.to_quaternion()
    for name in bone_order(tgt):
        sb = sb_by.get(key(name))
        if not sb: continue
        tb = tgt.pose.bones[name]
        delta = rot(src.matrix_world @ sb.matrix) @ rot(src.matrix_world @ sb.bone.matrix_local).inverted()
        want = delta @ rot(tgt.matrix_world @ tb.bone.matrix_local)
        bpy.context.view_layer.update()
        cur = tgt.matrix_world @ tb.matrix
        tb.matrix = tgt.matrix_world.inverted() @ Matrix.LocRotScale(cur.translation, want, cur.to_scale())
    bpy.context.view_layer.update()
    # tip the head back (rotate about the body's left-right axis, which is world X: the rig faces -Y)
    for name, share in (('Neck', 0.35), ('Head', 0.65)):
        if name not in tgt.pose.bones: continue
        pb = tgt.pose.bones[name]
        cur = tgt.matrix_world @ pb.matrix
        h = cur.translation.copy()
        r = Matrix.Translation(h) @ Matrix.Rotation(-TILT * share, 4, 'X') @ Matrix.Translation(-h)
        pb.matrix = tgt.matrix_world.inverted() @ (r @ cur)
        bpy.context.view_layer.update()
    for o in sobj: bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys and base(o.name) in face:
            vals = face[base(o.name)]
            for kb in o.data.shape_keys.key_blocks[1:]: kb.value = vals.get(kb.name, 0.0)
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
    try: sc.view_settings.view_transform = 'Standard'
    except Exception: pass
    sc.render.filepath = out
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cd.ortho_scale = ORTHO; cd.clip_end = 200
    cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
    cam.location = (centre.x, centre.y, 20); cam.rotation_euler = (0, 0, -math.pi / 2)   # glTF +Z forward = Blender -Y -> image right
    if A.get('view') == 'front':   # checking only: a front three-quarter view
        cd.ortho_scale = 2.2; cam.location = centre + Vector((1.2, -3, 0.2)) - Vector((0, 0, 0.5))
        cam.rotation_euler = (Vector((0, 0, -0.5)) + centre - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    for e, r_, c in ((3.0, (25, -15, 0), (1, 1, 1)), (0.8, (-40, 20, 0), (0.75, 0.85, 1))):
        ld = bpy.data.lights.new("Sun", "SUN"); ld.energy = e; ld.color = c
        lo = bpy.data.objects.new("Sun", ld); lo.rotation_euler = [math.radians(a) for a in r_]
        sc.collection.objects.link(lo)
    bpy.ops.render.render(write_still=True)


faces = face_moments(N)
f0, f1 = clip_range()
build()
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
fixed = None
for i in range(N):
    fr = f0 + (f1 - f0) * (i / (N - 1) if HOLD and N > 1 else i / N)
    tgt = pose(fr, faces[i])
    c = chest(tgt)
    if fixed is None: fixed = c
    out = f"{OUT}{i + 1:02d}.png"
    render(out, fixed if HOLD else c)
    print(f"[zvariant] frame {fr:.1f} -> {out}")
if os.path.exists(TMP): os.remove(TMP)
print('[zvariant] done', OUT)

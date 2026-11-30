"""Render a waist-up talking portrait sheet set for one Avaturn character (the talking-face box).

    blender -b --python render_talker.py -- <character.glb> <out prefix> <name=clip.glb[|turn=..|zoom=..|win=a:b],...> [frames=8] [size=160] [framing clip]

For every gesture clip it samples `frames` poses (bones matched by name, rotations only so the
character stays in place). Each pose is rendered once with the mouth at rest, then again with each
mouth shape (Avaturn/Oculus visemes) and with the eyes blinking; only the small patch that changed is
kept. The game draws the base frame and pastes the patch for the current mouth shape on top, so it
stays light on memory.

Writes <out prefix>_<gesture>.png (row 0: base frames, then one row of patches per shape) and
<out prefix>.json:
  { size, gestures: { <g>: { n, fps, sheet, base: [[x, y]], shapes: { <shape>: [[ax, ay, dx, dy, w, h] | null] } } } }
(ax, ay) = patch in the sheet, (dx, dy) = where it goes on the frame. Camera, lights and framing are
fixed per character (from the first frame of the first gesture), so the body moves inside the frame.
"""
import bpy, sys, math, os, json
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
CHAR, PREFIX, SPEC = argv[:3]
N = int(argv[3]) if len(argv) > 3 else 8
S = int(argv[4]) if len(argv) > 4 else 160
# each entry: name=clip.glb, optionally followed by |turn=<deg>|zoom=<x>|win=<start s>:<end s>
#   turn: body angle to the camera (default 14; a point reads across the frame at ~45, not aimed at the viewer)
#   zoom: frame height as a multiple of waist-to-head (default 1.12; wider so an outstretched arm fits)
#   win:  which part of the clip to loop (default: the first MAX_SECONDS)
def parse(x):
    head, *opts = x.split('|')
    name, clip = head.split('=', 1)
    o = dict(kv.split('=', 1) for kv in opts)
    return name, clip, float(o.get('turn', 14)), float(o.get('zoom', 1.12)), o.get('win')
GESTURES = [parse(x) for x in SPEC.split(',')]
SHAPES = {   # shape -> shape keys set to 1 (everything else 0)
    'open': ['viseme_aa'], 'wide': ['viseme_E'], 'round': ['viseme_O'], 'teeth': ['viseme_SS'],
    'press': ['viseme_PP'], 'blink': ['eyeBlinkLeft', 'eyeBlinkRight', 'eyesClosed'],
}
MAX_SECONDS = 4
TMP = os.path.join(__import__('tempfile').gettempdir(), os.path.basename(PREFIX) + '_talker_tmp.png')   # not next to the output (OneDrive can lock it)


def imp(p):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    return [o for o in bpy.data.objects if o not in before]


def key(n):
    return n.split(':')[-1]


def clip_range(clip):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    imp(clip)
    a = bpy.data.actions[-1]
    return a.frame_range[0], a.frame_range[1]


def pose(clip, frame):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    tgt = next(o for o in imp(CHAR) if o.type == 'ARMATURE')
    sobj = imp(clip)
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
        tb.matrix = tgt.matrix_world.inverted() @ Matrix.LocRotScale(cur.translation, want, cur.to_scale())
    bpy.context.view_layer.update()
    for o in sobj: bpy.data.objects.remove(o, do_unlink=True)
    for o in bpy.data.objects:
        if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers): o.hide_render = True
    return tgt


def wpos(tgt, n):
    b = next((b for b in tgt.pose.bones if key(b.name) == n), None)
    return (tgt.matrix_world @ b.head) if b else None


def set_shape(names):
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.shape_keys: continue
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = 1.0 if kb.name in names else 0.0


def setup(frame_spec, turn_deg=14):
    sc = bpy.context.scene
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    try: sc.eevee.taa_render_samples = 16
    except Exception: pass
    sc.render.resolution_x = sc.render.resolution_y = S
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    try: sc.view_settings.view_transform = 'Standard'
    except Exception: pass
    centre, height = frame_spec
    cd = bpy.data.cameras.new("Cam"); cd.lens = 50; cd.clip_start = 0.05
    cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
    turn = math.radians(turn_deg)
    d = Vector((math.sin(turn), -math.cos(turn), 0.03)).normalized()
    dist = (height / 2) / math.tan(cd.angle / 2)
    cam.location = centre + d * dist
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    for kind, energy, rot_, col in (('SUN', 3.2, (70, 0, 35), (1, 1, 1)), ('SUN', 1.0, (75, 0, -50), (0.8, 0.85, 1)),
                                    ('SUN', 2.5, (-60, 0, 180), (0.7, 0.9, 1))):
        ld = bpy.data.lights.new(kind + str(energy), kind); ld.energy = energy; ld.color = col
        o = bpy.data.objects.new(ld.name, ld); o.rotation_euler = [math.radians(a) for a in rot_]
        sc.collection.objects.link(o)


def shot():
    bpy.context.scene.render.filepath = TMP
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(TMP, check_existing=False)
    a = np.empty(S * S * 4, dtype=np.float32); img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(S, S, 4)[::-1].copy()   # top-left origin


def write_png(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(arr[::-1].ravel())
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)


# fixed framing from the first frame of the first gesture: waist to just above the head
REF = argv[5] if len(argv) > 5 else GESTURES[0][1]   # clip whose first frame sets the framing (pass the idle clip to match earlier sheets)
f0, f1 = clip_range(REF)
t = pose(REF, f0)
head, hips = wpos(t, 'Head'), wpos(t, 'Hips')
top = head.z + 0.22
waist = hips.z + 0.02
CENTRE, SPAN = Vector((head.x, head.y, (top + waist) / 2)), top - waist

meta = {'size': S, 'gestures': {}}
if os.path.exists(PREFIX + '.json'):   # re-rendering some gestures keeps the others
    meta = json.load(open(PREFIX + '.json')); meta['size'] = S
os.makedirs(os.path.dirname(PREFIX) or '.', exist_ok=True)
for gname, clip, turn, zoom, win in GESTURES:
    frame = (CENTRE + Vector((0, 0, SPAN * (zoom - 1.12) * 0.25)), SPAN * zoom)
    f0, f1 = clip_range(clip)
    fps = bpy.context.scene.render.fps
    if win: a, b = map(float, win.split(':')); f0, f1 = f0 + a * fps, min(f1, f0 + b * fps)
    else: f1 = min(f1, f0 + MAX_SECONDS * fps)   # long clips: loop their first few seconds so the gesture reads
    bases, patches = [], {s: [] for s in SHAPES}
    for i in range(N):
        fr = f0 + (f1 - f0) * i / N
        pose(clip, fr); setup(frame, turn)
        set_shape([]); base = shot(); bases.append(base)
        for sname, keys in SHAPES.items():
            set_shape(keys); v = shot()
            m = (np.abs(v - base) > 0.03).any(axis=2)
            ys, xs = np.nonzero(m)
            if len(xs) == 0: patches[sname].append(None); continue
            x0, x1 = max(0, xs.min() - 2), min(S, xs.max() + 3)
            y0, y1 = max(0, ys.min() - 2), min(S, ys.max() + 3)
            patches[sname].append((int(x0), int(y0), v[y0:y1, x0:x1]))
        print(f"[talker] {gname} {i + 1}/{N}")
    # sheet: base frames on row 0, then one row of patches per shape
    rows = [(s, max((p[2].shape[0] for p in patches[s] if p), default=0), max((p[2].shape[1] for p in patches[s] if p), default=0)) for s in SHAPES]
    W = N * S; H = S + sum(r[1] for r in rows)
    sheet = np.zeros((H, W, 4), dtype=np.float32)
    g = {'n': N, 'fps': round(N / max(0.1, (f1 - f0) / fps), 3), 'sheet': os.path.basename(PREFIX) + f'_{gname}.png', 'base': [], 'shapes': {}}
    for i, b in enumerate(bases):
        sheet[0:S, i * S:(i + 1) * S] = b; g['base'].append([i * S, 0])
    y = S
    for s, rh, rw in rows:
        cells = []
        for i, p in enumerate(patches[s]):
            if not p: cells.append(None); continue
            dx, dy, a = p; h, w = a.shape[:2]
            ax = i * S
            sheet[y:y + h, ax:ax + w] = a
            cells.append([ax, y, dx, dy, w, h])
        g['shapes'][s] = cells
        y += rh
    write_png(sheet, PREFIX + f'_{gname}.png')
    meta['gestures'][gname] = g

json.dump(meta, open(PREFIX + '.json', 'w'), indent=1)
if os.path.exists(TMP): os.remove(TMP)
print('[talker] done', PREFIX)

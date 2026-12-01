"""Intro panel 1: Vale Dynamics HQ at 2:14 AM, a stormy establishing shot of the city (Arkham-City mood).

    blender -b --factory-startup --python build_intro01_city.py -- <out.blend> [still=<frame,frame,...> <still prefix>]

Builds everything procedurally (no downloads):
  - a dense gothic city: ~900 buildings with setbacks, pointed roofs, spires, water tanks, antenna masts with
    blinking red lights; one joined mesh so the window shader works in world space
  - windows: a shader grid in real metres (2 m x 3.6 m floors), ~17% lit warm sodium / some cold office white,
    the rest dark wet glass that catches the lightning
  - Vale Dynamics HQ: a tiered gothic tower (~400 m) with lit corner strips, a red VALE DYNAMICS sign and a
    crown, searchlights sweeping the clouds from its base
  - ground fog (volume, thicker near the ground), city-glow on the low clouds, rain streaks with motion blur,
    two lightning strikes (bolt + sky flash + frame lit)
  - camera: on a wet stone rooftop parapet in the foreground, slow push toward the HQ with a slight rise
1280x720, 24 fps, 144 frames (6 s), output //renders/intro_01.mp4 (Ctrl+F12).
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else None
STILLS = [int(x) for x in argv[1].split('=')[1].split(',')] if len(argv) > 1 and argv[1].startswith('still=') else []
STILL_PREFIX = os.path.abspath(argv[2]) if len(argv) > 2 else None
FRAMES = 144
HQ = Vector((40, 680, 0))
CAM0 = Vector((0, 17.2, 237.6))   # on our rooftop parapet
rng = random.Random(214)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, FRAMES
sc.render.fps = 24
sc.render.resolution_x, sc.render.resolution_y = 1280, 720


# ------------------------------------------------------------------ helpers
def node(nt, kind, loc=(0, 0), **inputs):
    n = nt.nodes.new(kind); n.location = loc
    for k, v in inputs.items(): n.inputs[k].default_value = v
    return n


def link(nt, a, b):
    nt.links.new(a, b)


def mat_emit(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = node(nt, 'ShaderNodeEmission', Color=(*color, 1), Strength=strength)
    o = node(nt, 'ShaderNodeOutputMaterial', (300, 0)); link(nt, e.outputs[0], o.inputs['Surface'])
    return m, e


def obj_from_bm(name, bm, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o


def box(bm, cx, cy, z0, w, d, h):
    m = Matrix.Translation((cx, cy, z0 + h / 2)) @ Matrix.Diagonal((w, d, h, 1))
    bmesh.ops.create_cube(bm, size=1, matrix=m)


def pyramid(bm, cx, cy, z0, w, d, h):
    v = [bm.verts.new((cx + sx * w / 2, cy + sy * d / 2, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = bm.verts.new((cx, cy, z0 + h))
    for i in range(4): bm.faces.new((v[i], v[(i + 1) % 4], top))


def cyl(bm, cx, cy, z0, r, h, seg=10):
    m = Matrix.Translation((cx, cy, z0 + h / 2))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h, matrix=m)


def cone(bm, cx, cy, z0, r, h, seg=8):
    m = Matrix.Translation((cx, cy, z0 + h / 2))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=0.01, depth=h, matrix=m)


# ------------------------------------------------------------------ materials
def building_material():
    """Dark wet concrete with a grid of windows in world metres; some lit."""
    m = bpy.data.materials.new('City facade + windows'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    geo = node(nt, 'ShaderNodeNewGeometry', (-1400, 0))
    # u runs along the wall, v up it: u = dot(P, normalize(cross(N, Z)))
    cr = node(nt, 'ShaderNodeVectorMath', (-1200, 200)); cr.operation = 'CROSS_PRODUCT'; cr.inputs[1].default_value = (0, 0, 1)
    link(nt, geo.outputs['Normal'], cr.inputs[0])
    nrm = node(nt, 'ShaderNodeVectorMath', (-1050, 200)); nrm.operation = 'NORMALIZE'; link(nt, cr.outputs[0], nrm.inputs[0])
    dot = node(nt, 'ShaderNodeVectorMath', (-900, 200)); dot.operation = 'DOT_PRODUCT'
    link(nt, nrm.outputs[0], dot.inputs[0]); link(nt, geo.outputs['Position'], dot.inputs[1])
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-1200, -100)); link(nt, geo.outputs['Position'], sep.inputs[0])
    sepn = node(nt, 'ShaderNodeSeparateXYZ', (-1200, -300)); link(nt, geo.outputs['Normal'], sepn.inputs[0])

    def math(op, a, b=None, loc=(0, 0), clamp=False):
        n = node(nt, 'ShaderNodeMath', loc); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: link(nt, x, n.inputs[i])
        return n.outputs[0]

    u = math('DIVIDE', dot.outputs['Value'], 1.8, (-750, 200))
    v = math('DIVIDE', sep.outputs['Z'], 3.4, (-750, 0))
    cu, cv = math('FLOOR', u, None, (-600, 200)), math('FLOOR', v, None, (-600, 0))
    fu, fv = math('FRACT', u, None, (-600, 300)), math('FRACT', v, None, (-600, -100))
    # window shape: inside [0.18, 0.82] x [0.28, 0.86]
    wu = math('MULTIPLY', math('GREATER_THAN', fu, 0.18), math('LESS_THAN', fu, 0.82), (-400, 300))
    wv = math('MULTIPLY', math('GREATER_THAN', fv, 0.28), math('LESS_THAN', fv, 0.86), (-400, -100))
    wall = math('LESS_THAN', math('ABSOLUTE', sepn.outputs['Z']), 0.5, (-400, -300))
    above = math('GREATER_THAN', sep.outputs['Z'], 6.0, (-400, -400))   # no windows at street level (shop fronts instead)
    win = math('MULTIPLY', math('MULTIPLY', wu, wv), math('MULTIPLY', wall, above), (-200, 100))
    # which windows are lit: hash of the cell (and the wall it is on)
    cell = node(nt, 'ShaderNodeCombineXYZ', (-450, 100)); link(nt, cu, cell.inputs[0]); link(nt, cv, cell.inputs[1])
    nz = node(nt, 'ShaderNodeVectorMath', (-300, 0)); nz.operation = 'ADD'
    link(nt, cell.outputs[0], nz.inputs[0]); link(nt, geo.outputs['Normal'], nz.inputs[1])
    wn = node(nt, 'ShaderNodeTexWhiteNoise', (-150, 0)); wn.noise_dimensions = '3D'; link(nt, nz.outputs[0], wn.inputs['Vector'])
    # whole floors tend to be lit together: add a per-floor noise
    fl = node(nt, 'ShaderNodeTexWhiteNoise', (-150, -200)); fl.noise_dimensions = '1D'; link(nt, cv, fl.inputs['W'])
    lit_score = math('ADD', wn.outputs['Value'], math('MULTIPLY', fl.outputs['Value'], 0.35), (0, 0))
    lit = math('MULTIPLY', math('GREATER_THAN', lit_score, 1.17), win, (150, 0))
    # warm sodium most, cold office white some
    hue = node(nt, 'ShaderNodeMix', (150, -250)); hue.data_type = 'RGBA'
    link(nt, math('GREATER_THAN', math('FRACT', math('MULTIPLY', wn.outputs['Value'], 7.3)), 0.78), hue.inputs['Factor'])
    hue.inputs['A'].default_value = (1.0, 0.55, 0.2, 1); hue.inputs['B'].default_value = (0.65, 0.85, 1.0, 1)
    # facade: dark concrete, streaky
    noi = node(nt, 'ShaderNodeTexNoise', (-300, -600)); noi.inputs['Scale'].default_value = 0.08; noi.inputs['Detail'].default_value = 6
    link(nt, geo.outputs['Position'], noi.inputs['Vector'])
    conc = node(nt, 'ShaderNodeMix', (0, -600)); conc.data_type = 'RGBA'; link(nt, noi.outputs['Fac'], conc.inputs['Factor'])
    conc.inputs['A'].default_value = (0.006, 0.007, 0.009, 1); conc.inputs['B'].default_value = (0.022, 0.022, 0.024, 1)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', (400, -200))
    col = node(nt, 'ShaderNodeMix', (250, -450)); col.data_type = 'RGBA'; link(nt, win, col.inputs['Factor'])
    link(nt, conc.outputs['Result'], col.inputs['A']); col.inputs['B'].default_value = (0.01, 0.012, 0.016, 1)
    link(nt, col.outputs['Result'], bsdf.inputs['Base Color'])
    rough = math('SUBTRACT', 0.55, math('MULTIPLY', win, 0.5), (250, -650))   # glass is glossy
    link(nt, rough, bsdf.inputs['Roughness'])
    link(nt, hue.outputs['Result'], bsdf.inputs['Emission Color'])
    # lit windows glow; dark ones keep a faint glow so the grid reads at a distance
    link(nt, math('ADD', math('MULTIPLY', lit, 7.0), math('MULTIPLY', win, 0.05), (300, 0)), bsdf.inputs['Emission Strength'])
    out = node(nt, 'ShaderNodeOutputMaterial', (700, 0)); link(nt, bsdf.outputs[0], out.inputs['Surface'])
    return m


def wet_material(name, base, rough=0.12):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    return m


def street_material():
    """Wet asphalt with sodium street-lamp pools along the street grid."""
    m = bpy.data.materials.new('Wet streets'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    geo = node(nt, 'ShaderNodeNewGeometry', (-900, 0))
    sep = node(nt, 'ShaderNodeSeparateXYZ', (-700, 0)); link(nt, geo.outputs['Position'], sep.inputs[0])
    def lamp_axis(c):   # pools every 30 m along the streets (streets every 64 m)
        a = node(nt, 'ShaderNodeMath', (-500, 0)); a.operation = 'PINGPONG'; link(nt, c, a.inputs[0]); a.inputs[1].default_value = 15
        b = node(nt, 'ShaderNodeMath', (-350, 0)); b.operation = 'LESS_THAN'; link(nt, a.outputs[0], b.inputs[0]); b.inputs[1].default_value = 4
        return b.outputs[0]
    mx = node(nt, 'ShaderNodeMath', (-200, 0)); mx.operation = 'MULTIPLY'
    link(nt, lamp_axis(sep.outputs['X']), mx.inputs[0]); link(nt, lamp_axis(sep.outputs['Y']), mx.inputs[1])
    b = node(nt, 'ShaderNodeBsdfPrincipled', (100, 0))
    b.inputs['Base Color'].default_value = (0.01, 0.01, 0.012, 1); b.inputs['Roughness'].default_value = 0.08
    b.inputs['Emission Color'].default_value = (1.0, 0.45, 0.12, 1)
    s = node(nt, 'ShaderNodeMath', (-50, -150)); s.operation = 'MULTIPLY'; link(nt, mx.outputs[0], s.inputs[0]); s.inputs[1].default_value = 3.0
    link(nt, s.outputs[0], b.inputs['Emission Strength'])
    o = node(nt, 'ShaderNodeOutputMaterial', (400, 0)); link(nt, b.outputs[0], o.inputs['Surface'])
    return m


M_CITY = building_material()
M_STREET = street_material()
M_STONE = wet_material('Wet rooftop stone', (0.03, 0.03, 0.032), 0.18)
M_METAL = wet_material('Dark metal', (0.02, 0.02, 0.022), 0.3)
M_RED, _ = mat_emit('Aircraft warning red', (1, 0.05, 0.03), 40)
M_SIGN, _ = mat_emit('VALE DYNAMICS sign', (1.0, 0.08, 0.05), 25)
M_STRIP, _ = mat_emit('HQ light strips', (0.55, 0.8, 1.0), 14)
M_SHOP, _ = mat_emit('Shop fronts', (1.0, 0.5, 0.2), 3)

# ------------------------------------------------------------------ the city
bm = bmesh.new(); bm_metal = bmesh.new(); bm_shop = bmesh.new()
reds = []
ROOFS = []   # (x, y, roof z, width) for billboards
STEP, STREET = 64, 18
for gx in range(-26, 27):
    for gy in range(2, 36):
        bx, by = gx * STEP, gy * STEP
        if (Vector((bx, by, 0)) - HQ).length < 120: continue   # the HQ plaza
        # 1-4 buildings per block
        n = rng.choice((1, 1, 2, 2, 3, 4))
        for k in range(n):
            w = rng.uniform(18, (STEP - STREET) / (1 if n == 1 else 1.6)); d = rng.uniform(18, (STEP - STREET) / (1 if n < 3 else 1.6))
            cx = bx + rng.uniform(-(STEP - STREET - w) / 2, (STEP - STREET - w) / 2)
            cy = by + rng.uniform(-(STEP - STREET - d) / 2, (STEP - STREET - d) / 2)
            # taller toward the HQ (downtown), lower at the edges
            dist = (Vector((cx, cy, 0)) - HQ).length
            base_h = 40 + 170 * math.exp(-dist / 520)
            h = max(14, rng.lognormvariate(math.log(base_h), 0.45))
            # keep the view to the HQ open: low buildings along the sight line and right under the camera
            ax = Vector((HQ.x - CAM0.x, HQ.y - CAM0.y)); t_ = max(0, min(1, Vector((cx - CAM0.x, cy - CAM0.y)).dot(ax) / ax.length_squared))
            off = (Vector((cx - CAM0.x, cy - CAM0.y)) - ax * t_).length
            if off < 90 and t_ < 0.85: h = min(h, 60 + 220 * t_)
            if Vector((cx - CAM0.x, cy - CAM0.y)).length < 260: h = min(h, 150)
            h = min(h, 330)
            z = 0
            tiers = 1 if h < 50 else rng.choice((1, 2, 2, 3))
            tw, td = w, d
            for t in range(tiers):
                th = h / tiers * (1.2 if t == 0 else 0.9)
                box(bm, cx, cy, z, tw, td, th); z += th
                tw *= rng.uniform(0.62, 0.82); td *= rng.uniform(0.62, 0.82)
            box(bm_shop, cx, cy, 0.5, w + 0.3, d + 0.3, 3.2)   # glowing shop fronts at street level
            if 60 < h < 200 and abs(cx) < 700: ROOFS.append((cx, cy, z, tw))
            r = rng.random()
            if r < 0.22 and h > 60: pyramid(bm, cx, cy, z, tw, td, rng.uniform(10, 30) + tw * 0.6)   # gothic pointed roof
            elif r < 0.32 and h > 90:
                cone(bm, cx, cy, z, min(tw, td) * 0.25, rng.uniform(25, 60)); reds.append((cx, cy, z + 40))
            elif r < 0.55: cyl(bm_metal, cx + rng.uniform(-tw, tw) / 4, cy + rng.uniform(-td, td) / 4, z, rng.uniform(2.5, 4), rng.uniform(5, 8))   # water tank
            if h > 150 and rng.random() < 0.45:
                mh = rng.uniform(12, 30); box(bm_metal, cx, cy, z, 0.6, 0.6, mh); reds.append((cx, cy, z + mh))

# Vale Dynamics HQ: tiered gothic tower
z = 0
HQ_TIERS = ((100, 150), (84, 130), (70, 110), (60, 62))
bms = bmesh.new()
for w, h in HQ_TIERS:
    box(bm, HQ.x, HQ.y, z, w, w, h)
    for sx in (-1, 1):   # cold light strips up the corners
        for sy in (-1, 1): box(bms, HQ.x + sx * w / 2, HQ.y + sy * w / 2, z, 1.6, 1.6, h)
    box(bms, HQ.x, HQ.y, z + h - 0.8, w + 1.2, w + 1.2, 0.9)   # and a band at each setback
    for sx in (-1, 1):   # gothic corner pinnacles on each setback
        for sy in (-1, 1): cone(bm, HQ.x + sx * (w / 2 - 4), HQ.y + sy * (w / 2 - 4), z + h, 3, 22)
    z += h
HQ_ROOF = z
pyramid(bm, HQ.x, HQ.y, z, 60, 60, 46)
cone(bm, HQ.x, HQ.y, z + 36, 3, 90); HQ_TOP = z + 126
obj_from_bm('HQ light strips', bms, M_STRIP)
reds.append((HQ.x, HQ.y, HQ_TOP))

# neon billboards on some rooftops, facing the camera
NEON = [((1.0, 0.1, 0.6), 'magenta'), ((0.1, 0.9, 1.0), 'cyan'), ((1.0, 0.75, 0.1), 'amber'), ((0.4, 1.0, 0.3), 'green')]
neon_bms = {n: bmesh.new() for _, n in NEON}
for (cx, cy, top, w) in rng.sample(ROOFS, min(26, len(ROOFS))):
    col, n = rng.choice(NEON)
    bw, bh = min(w * 0.8, rng.uniform(10, 22)), rng.uniform(4, 8)
    box(neon_bms[n], cx, cy - 2, top + 3, bw, 0.4, bh)
    box(bm_metal, cx, cy, top, bw * 0.9, 0.5, 3)   # its frame/legs
for col, n in NEON:
    obj_from_bm(f'Neon billboards {n}', neon_bms[n], mat_emit(f'Neon {n}', col, 12)[0])
city = obj_from_bm('City buildings', bm, M_CITY)
obj_from_bm('Rooftop tanks + masts', bm_metal, M_METAL)
obj_from_bm('Shop fronts', bm_shop, M_SHOP)
bms = bmesh.new()
bmesh.ops.create_grid(bms, x_segments=1, y_segments=1, size=2600, matrix=Matrix.Translation((0, 1200, 0)))
obj_from_bm('Streets', bms, M_STREET)

# blinking red aircraft lights (each with its own phase)
red_objs = []
for i, (x, y, zz) in enumerate(reds):
    bmr = bmesh.new(); bmesh.ops.create_uvsphere(bmr, u_segments=8, v_segments=6, radius=0.8, matrix=Matrix.Translation((x, y, zz)))
    m, e = mat_emit(f'red blink {i}', (1, 0.05, 0.03), 60)
    ph = rng.randint(0, 23)
    for f in range(1 - ph, FRAMES + 24, 24):
        e.inputs['Strength'].default_value = 80; e.inputs['Strength'].keyframe_insert('default_value', frame=f)
        e.inputs['Strength'].default_value = 0; e.inputs['Strength'].keyframe_insert('default_value', frame=f + 6)
    obj_from_bm(f'Red light {i}', bmr, m)

# the sign on the HQ's face toward the camera
bpy.ops.object.text_add(location=(HQ.x, HQ.y - 30.6, HQ_ROOF - 40), rotation=(math.pi / 2, 0, 0))
sign = bpy.context.object; sign.name = 'VALE DYNAMICS sign'
sign.data.body = 'VALE DYNAMICS'; sign.data.align_x = 'CENTER'; sign.data.size = 6.2; sign.data.extrude = 0.4
sign.data.materials.append(M_SIGN)

# ------------------------------------------------------------------ foreground: the gothic rooftop we stand on
P = CAM0.z - 1.0   # parapet top
bmf = bmesh.new()
box(bmf, 0, 0, 0, 70, 44, P - 2.4)          # our building (its windows use the city shader below)
bmo = bmesh.new()
box(bmo, 0, 0, P - 2.4, 70, 44, 0.6)        # roof slab
box(bmo, 0, 21.4, P - 2.4, 70, 1.6, 2.0)    # parapet wall
for x in range(-32, 34, 6):
    box(bmo, x, 21.4, P - 0.4, 2.0, 2.2, 0.6)   # merlons
pyramid(bmo, -9, 21.6, P + 0.2, 2.6, 2.6, 4.0); box(bmo, -9, 21.6, P - 0.4, 2.8, 2.8, 0.7)   # stone finials
pyramid(bmo, 14, 21.6, P + 0.2, 2.6, 2.6, 4.0); box(bmo, 14, 21.6, P - 0.4, 2.8, 2.8, 0.7)
# a hunched stone gargoyle on the corner (blocky, reads as a silhouette)
for (x, y, z0, w, d, h) in ((-9, 23.4, P, 1.4, 2.6, 1.2), (-9, 24.8, P + 0.6, 1.0, 1.4, 0.9), (-9.6, 23.0, P + 1.0, 0.3, 1.6, 1.4), (-8.4, 23.0, P + 1.0, 0.3, 1.6, 1.4)):
    box(bmo, x, y, z0, w, d, h)
obj_from_bm('Our building', bmf, M_CITY)
obj_from_bm('Our rooftop', bmo, M_STONE)
bmt = bmesh.new()
cyl(bmt, -26, 6, P, 4.5, 8, 16); cone(bmt, -26, 6, P + 8, 5.2, 4, 16)
obj_from_bm('Water tower', bmt, M_METAL)

# ------------------------------------------------------------------ world: storm clouds lit orange by the city
world = bpy.data.worlds.new('Storm sky'); sc.world = world; world.use_nodes = True
nt = world.node_tree; nt.nodes.clear()
tc = node(nt, 'ShaderNodeTexCoord', (-1000, 0))
sepw = node(nt, 'ShaderNodeSeparateXYZ', (-800, 200)); link(nt, tc.outputs['Generated'], sepw.inputs[0])
grad = node(nt, 'ShaderNodeMapRange', (-600, 200)); link(nt, sepw.outputs['Z'], grad.inputs['Value'])
grad.inputs['From Min'].default_value = -0.02; grad.inputs['From Max'].default_value = 0.35
cl = node(nt, 'ShaderNodeTexNoise', (-800, -100)); cl.inputs['Scale'].default_value = 2.2; cl.inputs['Detail'].default_value = 10; cl.inputs['Roughness'].default_value = 0.62
mp = node(nt, 'ShaderNodeMapping', (-950, -100)); mp.inputs['Scale'].default_value = (1, 1, 3.5)
link(nt, tc.outputs['Generated'], mp.inputs['Vector']); link(nt, mp.outputs[0], cl.inputs['Vector'])
cr = node(nt, 'ShaderNodeValToRGB', (-600, -100)); link(nt, cl.outputs['Fac'], cr.inputs['Fac'])
cr.color_ramp.elements[0].position = 0.36; cr.color_ramp.elements[0].color = (0.002, 0.005, 0.01, 1)
cr.color_ramp.elements[1].position = 0.74; cr.color_ramp.elements[1].color = (0.03, 0.055, 0.075, 1)
horizon = node(nt, 'ShaderNodeMix', (-350, 100)); horizon.data_type = 'RGBA'
link(nt, grad.outputs['Result'], horizon.inputs['Factor'])
horizon.inputs['A'].default_value = (0.11, 0.05, 0.025, 1)   # city glow on the low cloud
link(nt, cr.outputs['Color'], horizon.inputs['B'])
bg = node(nt, 'ShaderNodeBackground', (-100, 0)); link(nt, horizon.outputs['Result'], bg.inputs['Color'])
WSTR = bg.inputs['Strength']; WSTR.default_value = 1.0
wo = node(nt, 'ShaderNodeOutputWorld', (150, 0)); link(nt, bg.outputs[0], wo.inputs['Surface'])

# fog: a big volume box, thicker near the ground
bmv = bmesh.new(); box(bmv, 0, 1300, -5, 3600, 2700, 700)
fogm = bpy.data.materials.new('Ground fog'); fogm.use_nodes = True; fnt = fogm.node_tree; fnt.nodes.clear()
fg = node(fnt, 'ShaderNodeNewGeometry', (-600, 0)); fs = node(fnt, 'ShaderNodeSeparateXYZ', (-450, 0)); link(fnt, fg.outputs['Position'], fs.inputs[0])
fd = node(fnt, 'ShaderNodeMapRange', (-300, 0)); link(fnt, fs.outputs['Z'], fd.inputs['Value'])
fd.inputs['From Min'].default_value = 0; fd.inputs['From Max'].default_value = 170
fd.inputs['To Min'].default_value = 0.0075; fd.inputs['To Max'].default_value = 0.0012
pv = node(fnt, 'ShaderNodeVolumePrincipled', (-50, 0)); link(fnt, fd.outputs['Result'], pv.inputs['Density'])
pv.inputs['Color'].default_value = (0.5, 0.62, 0.78, 1); pv.inputs['Anisotropy'].default_value = 0.55
fo = node(fnt, 'ShaderNodeOutputMaterial', (250, 0)); link(fnt, pv.outputs[0], fo.inputs['Volume'])
obj_from_bm('Fog volume', bmv, fogm)

# ------------------------------------------------------------------ lights
def light(name, kind, energy, color, loc, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o)
    return o, ld

moon, moond = light('Cold moonlight', 'SUN', 0.5, (0.5, 0.65, 0.95), (0, 0, 500), (math.radians(62), 0, math.radians(195)))
# lightning: a sun flash from behind the HQ (rims the towers) + a bolt + the clouds lighting up
flash, flashd = light('Lightning flash', 'SUN', 0, (0.7, 0.82, 1.0), (0, 0, 600), (math.radians(-60), 0, math.radians(10)))
STRIKES = [(38, 1.0, (-330, 1250)), (104, 0.8, (380, 1400))]
for key, val in ((1, 0),):
    flashd.energy = val; flashd.keyframe_insert('energy', frame=key)
    WSTR.default_value = 1.0; WSTR.keyframe_insert('default_value', frame=key)
for f, k, _ in STRIKES:
    for df, e in ((-1, 0), (0, 4), (1, 1), (2, 3), (3, 0.6), (5, 0)):
        flashd.energy = e * k; flashd.keyframe_insert('energy', frame=f + df)
        WSTR.default_value = 1 + e * k * 1.3; WSTR.keyframe_insert('default_value', frame=f + df)

M_BOLT, BOLT_E = mat_emit('Lightning bolt', (0.75, 0.85, 1.0), 0)
for f, k, (x, y) in STRIKES:
    pts = [Vector((x, y, 900))]
    while pts[-1].z > 60:
        p = pts[-1]; pts.append(p + Vector((rng.uniform(-14, 14), rng.uniform(-5, 5), -rng.uniform(8, 20))))
    branches = []
    for i in rng.sample(range(1, len(pts) - 3), 9):
        b = [pts[i]]
        dx_ = rng.choice((-1, 1))
        for _ in range(rng.randint(6, 14)): b.append(b[-1] + Vector((dx_ * rng.uniform(2, 14), rng.uniform(-4, 4), -rng.uniform(4, 14))))
        branches.append(b)
    cu = bpy.data.curves.new(f'Bolt {f}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0
    for chain, wdt in [(pts, 1.0)] + [(b, 0.45) for b in branches]:
        sp = cu.splines.new('POLY'); sp.points.add(len(chain) - 1)
        for i, q in enumerate(chain): sp.points[i].co = (*q, 1); sp.points[i].radius = wdt
    bo = bpy.data.objects.new(f'Lightning bolt {f}', cu); sc.collection.objects.link(bo); cu.materials.append(M_BOLT)
    for df, vis in ((-1, False), (0, True), (2, True), (3, False)):
        bo.hide_render = not vis; bo.keyframe_insert('hide_render', frame=f + df)
        bo.hide_viewport = not vis; bo.keyframe_insert('hide_viewport', frame=f + df)
    bo.hide_render = True
s = BOLT_E.inputs['Strength']
s.default_value = 0; s.keyframe_insert('default_value', frame=1)
for f, k, _ in STRIKES:
    for df, e in ((-1, 0), (0, 60), (1, 25), (2, 55), (3, 0)): s.default_value = e; s.keyframe_insert('default_value', frame=f + df)

# searchlights sweeping from the HQ plaza into the clouds
SEARCH = [((HQ.x - 26, HQ.y - 26, HQ_ROOF + 2), 0.0, -1), ((HQ.x + 26, HQ.y - 26, HQ_ROOF + 2), 1.9, 1),
          ((-420, 900, 180), 3.3, 1), ((520, 1100, 220), 4.6, -1)]
for i, (pos, ph, side) in enumerate(SEARCH):
    o, ld = light(f'Searchlight {i}', 'SPOT', 7e7, (0.85, 0.92, 1.0), pos)
    ld.spot_size = math.radians(2.6); ld.spot_blend = 0.25; ld.shadow_soft_size = 0.3
    try: ld.volume_factor = 6.0
    except Exception: pass
    for f in range(1, FRAMES + 2, 4):
        t = f / 24 * 0.45 + ph
        o.rotation_euler = (math.radians(180 - 22 - 12 * math.sin(t * 0.8)), math.radians(side * (14 + 16 * math.sin(t))), 0)   # spots shine down -Z: 180 = straight up
        o.keyframe_insert('rotation_euler', frame=f)
# warm sodium glow from the streets below + light washing up the HQ's face
light('Street glow', 'AREA', 3e6, (1.0, 0.42, 0.12), (0, 900, 12), (0, 0, 0))[1].size = 1600
for dx in (-30, 30):
    l = light('HQ uplight', 'SPOT', 6e6, (0.55, 0.75, 1.0), (HQ.x + dx, HQ.y - 120, 6), (math.radians(160), 0, 0))[1]
    l.spot_size = math.radians(16); l.spot_blend = 0.6

# ------------------------------------------------------------------ rain: streak layers riding in front of the camera
# (a shader texture scrolling down; reliable in background renders, unlike a particle sim jumping to a frame)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
cd = bpy.data.cameras.new('Camera'); cd.lens = 28; cd.clip_end = 6000; cd.clip_start = 0.3
cam = bpy.data.objects.new('Camera', cd); sc.collection.objects.link(cam); sc.camera = cam
HALF_W = 18 / 28   # tan(half the horizontal view) for a 36 mm sensor


def rain_layer(name, dist, cells_x, cells_y, fall, alpha, density=0.35, slant=0.10):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    try: m.surface_render_method = 'BLENDED'
    except Exception: m.blend_method = 'BLEND'
    tcn = node(nt, 'ShaderNodeTexCoord', (-900, 0))
    mpn = node(nt, 'ShaderNodeMapping', (-700, 0)); link(nt, tcn.outputs['UV'], mpn.inputs['Vector'])
    mpn.inputs['Scale'].default_value = (cells_x, cells_y, 1); mpn.inputs['Rotation'].default_value = (0, 0, slant)
    loc = mpn.inputs['Location']
    loc.default_value = (0, 0, 0); loc.keyframe_insert('default_value', frame=1)
    loc.default_value = (0, fall, 0); loc.keyframe_insert('default_value', frame=FRAMES)
    # one thin streak per column: a random share of columns carry rain, each a dash at its own offset
    sxyz = node(nt, 'ShaderNodeSeparateXYZ', (-550, 0)); link(nt, mpn.outputs[0], sxyz.inputs[0])
    def m_(op, x, y=None):
        n = node(nt, 'ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: link(nt, v, n.inputs[i])
        return n.outputs[0]
    col = m_('FLOOR', sxyz.outputs['X'])
    w1 = node(nt, 'ShaderNodeTexWhiteNoise'); w1.noise_dimensions = '1D'; link(nt, col, w1.inputs['W'])
    w2 = node(nt, 'ShaderNodeTexWhiteNoise'); w2.noise_dimensions = '1D'; link(nt, m_('ADD', col, 0.37), w2.inputs['W'])
    line = m_('LESS_THAN', m_('ABSOLUTE', m_('SUBTRACT', m_('FRACT', sxyz.outputs['X']), 0.5)), 0.09)
    dash = m_('LESS_THAN', m_('FRACT', m_('ADD', sxyz.outputs['Y'], m_('MULTIPLY', w1.outputs['Value'], 13.0))), 0.22)
    keep = m_('GREATER_THAN', w2.outputs['Value'], 1 - density)
    mask = m_('MULTIPLY', m_('MULTIPLY', line, dash), m_('MULTIPLY', keep, alpha))
    class _R: pass
    rp = _R(); rp.outputs = {'Color': mask}
    em = node(nt, 'ShaderNodeEmission', (-100, -150), Color=(0.62, 0.74, 0.92, 1), Strength=1.6)
    tr = node(nt, 'ShaderNodeBsdfTransparent', (-100, 100))
    mx = node(nt, 'ShaderNodeMixShader', (150, 0)); link(nt, rp.outputs['Color'], mx.inputs['Fac'])
    link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
    o_ = node(nt, 'ShaderNodeOutputMaterial', (350, 0)); link(nt, mx.outputs[0], o_.inputs['Surface'])
    w = 2 * dist * HALF_W * 1.15; h = w * 0.6
    bmr = bmesh.new(); bmr.loops.layers.uv.new('UVMap'); bmesh.ops.create_grid(bmr, x_segments=1, y_segments=1, size=0.5, calc_uvs=True,
                                             matrix=Matrix.Translation((0, 0, -dist)) @ Matrix.Diagonal((w, h, 1, 1)))
    o = obj_from_bm(name, bmr, m); o.parent = cam
    o.visible_shadow = False
    return o


rain_layer('Rain near', 3.5, 90, 1.6, -26, 0.24, 0.16)
rain_layer('Rain mid', 9, 220, 2.4, -30, 0.2, 0.26)
rain_layer('Rain far', 24, 480, 3.4, -34, 0.14, 0.38)

# ------------------------------------------------------------------ camera: creeping over the parapet edge toward the HQ
for f, p, lz in ((1, Vector((-1.5, 12.0, 238.0)), 318), (FRAMES, Vector((1.0, 18.0, 238.9)), 336)):
    cam.location = p
    cam.rotation_euler = (Vector((HQ.x - 6, HQ.y, lz)) - p).to_track_quat('-Z', 'Y').to_euler()
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)

# ------------------------------------------------------------------ render settings
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items}
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
ee = sc.eevee
for k, v in (('taa_render_samples', 32), ('volumetric_start', 1.0), ('volumetric_end', 3200.0), ('volumetric_tile_size', '4'),
             ('volumetric_samples', 96), ('use_volumetric_shadows', True), ('use_shadows', True), ('use_raytracing', True)):
    try: setattr(ee, k, v)
    except Exception as ex: print('[intro01] skip', k, ex)
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.6
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
except Exception:
    try: sc.view_settings.look = 'Punchy'
    except Exception: pass
sc.view_settings.exposure = 0.4

# bloom/glare through the compositor (Blender 5 node-group compositor; skipped if the API differs)
try:
    ng = bpy.data.node_groups.new('Intro glow', 'CompositorNodeTree')
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    gl = ng.nodes.new('CompositorNodeGlare')
    print('[intro01] glare inputs', [i.name for i in gl.inputs])
    if 'Type' in gl.inputs:
        try: gl.inputs['Type'].default_value = 'Bloom'
        except Exception as ex: print('[intro01] glare type', ex)
    for name, val in (('Threshold', 0.7), ('Strength', 1.0), ('Size', 0.85)):
        if name in gl.inputs: gl.inputs[name].default_value = val
    out = ng.nodes.new('NodeGroupOutput')
    ng.links.new(rl.outputs['Image'], gl.inputs['Image']); ng.links.new(gl.outputs['Image'], out.inputs['Image'])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
except Exception as ex:
    print('[intro01] no compositor glow:', ex)

sc.render.filepath = '//renders/intro_01.mp4'
try:
    sc.render.image_settings.media_type = 'VIDEO'
except Exception: pass
try:
    sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'
    sc.render.ffmpeg.constant_rate_factor = 'HIGH'
except Exception as ex: print('[intro01] video settings:', ex)

notes = bpy.data.texts.new('SHOT NOTES')
notes.write(__doc__ + '\nTweak: building heights in the city loop, window lit share (lit_score > 1.13), fog density (Ground fog material),\n'
            'lightning frames (STRIKES), searchlight sweep, camera keys on frames 1 and 144.\n')
if OUT:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print('[intro01] saved', OUT)
if STILLS:
    # stills render as PNG
    try: sc.render.image_settings.media_type = 'IMAGE'
    except Exception: pass
    sc.render.image_settings.file_format = 'PNG'
    for f in STILLS:
        sc.frame_set(f); sc.render.filepath = f'{STILL_PREFIX}{f:03d}.png'
        bpy.ops.render.render(write_still=True)
        print('[intro01] still', f)

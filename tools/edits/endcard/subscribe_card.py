"""Subscribe end card for Shorts, built in Blender (run with the bpy module or blender -b -P).

A play-button plaque pops in as bronze, then a giant footstep shakes the room three times; on each
thud the plaque hops and turns platinum, then onyx, then diamond. "SUBSCRIBE" lands under it with
a ding. 4.5 s at 30 fps, vertical.

    python subscribe_card.py OUT_DIR [--res 720] [--samples 32] [--frames 1-135] [--fonts DIR]

Frames go to OUT_DIR/f####.png; make_card.sh joins them with the sound.
"""
import argparse
import math
import os
import sys

import bpy

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--res", type=int, default=720)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--frames", default="1-135")
ap.add_argument("--fonts", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts"))
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

FPS = 30
POP, THUDS, TEXT_IN, END = 1, (30, 54, 78), 90, 135  # frame numbers
TIERS = ["BRONZE", "PLATINUM", "ONYX", "DIAMOND"]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
f0, f1 = (int(x) for x in args.frames.split("-"))
sc.frame_start, sc.frame_end = f0, f1
sc.render.resolution_x, sc.render.resolution_y = args.res, args.res * 16 // 9
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = args.samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.cycles.transmission_bounces = 8
sc.cycles.glossy_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(args.out, "f")

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.012, 0.016, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0


def mat(name, color, metal, rough, transmission=0.0, ior=1.5, coat=0.0, emission=None, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = transmission
    b.inputs["IOR"].default_value = ior
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    if emission:
        b.inputs["Emission Color"].default_value = (*emission[0], 1)
        b.inputs["Emission Strength"].default_value = emission[1]
    return m


MATS = {
    "BRONZE": mat("bronze", (0.42, 0.17, 0.055), 1.0, 0.28),
    "PLATINUM": mat("platinum", (0.92, 0.93, 0.95), 1.0, 0.10),
    "ONYX": mat("onyx", (0.002, 0.002, 0.003), 0.0, 0.06, spec=0.12),
    "DIAMOND": mat("diamond", (0.62, 0.84, 1.0), 0.0, 0.0, transmission=1.0, ior=2.42),
}
INLAY = {  # the play triangle: a contrasting finish on each tier
    "BRONZE": mat("i_bronze", (0.95, 0.62, 0.32), 1.0, 0.12),
    "PLATINUM": mat("i_plat", (0.30, 0.32, 0.36), 1.0, 0.35),
    "ONYX": mat("i_onyx", (0.85, 0.85, 0.88), 1.0, 0.12),
    "DIAMOND": mat("i_dia", (0.75, 0.90, 1.0), 0.0, 0.0, transmission=1.0, ior=2.0,
                   emission=((0.25, 0.65, 1.0), 6.0)),
}
YELLOW = mat("yellow", (1.0, 0.55, 0.0), 0.0, 0.35, emission=((1.0, 0.50, 0.0), 0.9))
WHITE = mat("white", (0.9, 0.9, 0.9), 0.0, 0.5, emission=((1, 1, 1), 0.6))
FLOOR = mat("floor", (0.004, 0.004, 0.006), 0.0, 0.9)
STAGE = mat("stage", (0.02, 0.02, 0.024), 0.0, 0.1, spec=0.1)
GLOW = mat("glow", (0.05, 0.05, 0.07), 0.0, 1.0, emission=((0.20, 0.22, 0.32), 0.35))


def plaque(tier):
    """Rounded slab with a raised play triangle, parented to one empty so they hop together."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    slab = bpy.context.object
    slab.name = "slab_" + tier
    slab.scale = (1.7, 0.32, 1.2)
    bv = slab.modifiers.new("bevel", "BEVEL")
    bv.width, bv.segments, bv.limit_method = 0.28, 10, "NONE"
    slab.modifiers.new("ws", "WEIGHTED_NORMAL")
    bpy.ops.object.shade_smooth()
    slab.data.materials.append(MATS[tier])
    # play triangle, pointing right, on the front face (-y)
    import bmesh
    me = bpy.data.meshes.new("tri_" + tier)
    bm = bmesh.new()
    pts = [(-0.30, 0, -0.36), (-0.30, 0, 0.36), (0.40, 0, 0.0)]
    front = [bm.verts.new((x, -0.17, z)) for x, _, z in pts]
    back = [bm.verts.new((x, -0.05, z)) for x, _, z in pts]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bm.to_mesh(me)
    bm.free()
    tri = bpy.data.objects.new("tri_" + tier, me)
    bpy.context.collection.objects.link(tri)
    b2 = tri.modifiers.new("bevel", "BEVEL")
    b2.width, b2.segments = 0.035, 4
    tri.data.materials.append(INLAY[tier])
    tri.parent = slab
    tri.matrix_parent_inverse = slab.matrix_world.inverted()
    return slab, tri


PLAQUES = bpy.data.collections.new("plaques")  # light-linking target: everything that makes up the plaques
rig = bpy.data.objects.new("rig", None)
bpy.context.collection.objects.link(rig)
slabs = []
for t in TIERS:
    s, tri = plaque(t)
    s.parent = rig
    slabs.append((s, tri))
    PLAQUES.objects.link(s)
    PLAQUES.objects.link(tri)


def show(objs, frame, visible):
    for o in objs:
        o.hide_render = not visible
        o.keyframe_insert("hide_render", frame=frame)


# which tier is visible when: bronze from the start, then one tier per thud
starts = [POP] + list(THUDS)
for i, (s, tri) in enumerate(slabs):
    show((s, tri), 0, False)
    show((s, tri), starts[i], True)
    if i + 1 < len(starts):
        show((s, tri), starts[i + 1], False)


# pop in: scale 0 -> 1.12 -> 0.96 -> 1, with a half turn
rig.location = (0, 0, 0.15)
for f, s, rz in ((POP, 0.0, -1.6), (POP + 7, 1.12, 0.15), (POP + 11, 0.96, -0.05), (POP + 15, 1.0, 0.0)):
    rig.scale = (s, s, s)
    rig.keyframe_insert("scale", frame=f)
    rig.rotation_euler = (0, 0, rz)
    rig.keyframe_insert("rotation_euler", frame=f)

# each thud: a short hop with a squash on landing, like a cup on a table when something huge walks by
for t in THUDS:
    for f, z, sq in ((t - 1, 0.15, 1.0), (t + 3, 0.55, 1.03), (t + 7, 0.15, 0.94), (t + 10, 0.24, 1.01), (t + 13, 0.15, 1.0)):
        rig.location = (0, 0, z)
        rig.keyframe_insert("location", frame=f)
        rig.scale = (1 / sq ** 0.5, 1 / sq ** 0.5, sq)
        rig.keyframe_insert("scale", frame=f)
# after the last tier: a slow, proud turn
for f, rz in ((THUDS[-1] + 13, 0.0), (END, 0.35)):
    rig.rotation_euler = (0, 0, rz)
    rig.keyframe_insert("rotation_euler", frame=f)
rig.location = (0, 0, 0.15)
rig.keyframe_insert("location", frame=END)


# a dark backdrop with a soft glow behind the plaque, and soft boxes for the metals to reflect
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6.0, 0), rotation=(math.pi / 2, 0, 0))
bpy.context.object.data.materials.append(FLOOR)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.455))
bpy.context.object.data.materials.append(STAGE)
halo = bpy.data.lights.new("halo", "SPOT")
halo.energy, halo.spot_size, halo.spot_blend, halo.color = 1500, math.radians(55), 1.0, (0.55, 0.62, 1.0)
ho = bpy.data.objects.new("halo", halo)
ho.location, ho.rotation_euler = (0, 0.5, 0.2), (math.pi / 2, 0, 0)
bpy.context.collection.objects.link(ho)
for name, loc, rot, size, energy, color in (
        ("key", (-3.2, -4.5, 3.0), (1.1, 0, -0.6), 4.0, 900, (1.0, 0.92, 0.82)),
        ("fill", (3.6, -3.5, 1.0), (1.3, 0, 0.8), 5.0, 350, (0.75, 0.85, 1.0)),
        ("rim", (0, 3.5, 3.0), (-1.0, 0, 0), 4.0, 700, (1.0, 1.0, 1.0)),
        ("top", (0, -1.0, 5.0), (0.2, 0, 0), 3.0, 400, (1.0, 1.0, 1.0)),
        ("front", (0, -12.0, 8.0), (math.radians(56), 0, 0), 12.0, 1500, (1.0, 0.98, 0.95))):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size, ld.energy, ld.color = size, energy, color
    lo = bpy.data.objects.new(name, ld)
    lo.location, lo.rotation_euler = loc, rot
    bpy.context.collection.objects.link(lo)
    if True:  # light the plaque only: on a glossy floor any of these becomes a white sheet of glare
        ll = getattr(lo, "light_linking", None)
        if ll is not None:
            ll.receiver_collection = PLAQUES

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 50
cam = bpy.data.objects.new("cam", cam_d)
bpy.context.collection.objects.link(cam)
sc.camera = cam
aim = bpy.data.objects.new("aim", None)
bpy.context.collection.objects.link(aim)
aim.location = (0, 0, 0.15)
tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
# (first frame, start position, end position): a hard cut on each thud, a slow push-in between them
SHOTS = [(POP, (0, -9.0, 0.3), (0, -8.2, 0.25)),                       # bronze: straight on
         (THUDS[0], (-4.6, -5.8, 0.02), (-4.1, -5.2, 0.05)),          # platinum: low hero angle from the left
         (THUDS[1], (4.9, -5.0, 3.4), (4.4, -4.5, 3.0)),               # onyx: high angle from the right
         (THUDS[2], (0.7, -8.4, 0.05), (0.2, -7.4, 0.1))]           # diamond: low and close, pushing in
ends = [f - 1 for f, _, _ in SHOTS[1:]] + [END]
for (start, p0, p1), stop in zip(SHOTS, ends):
    cam.location = p0
    cam.keyframe_insert("location", frame=start)
    cam.location = p1
    cam.keyframe_insert("location", frame=stop)
# the ground shakes on each thud: a sharp jolt of the camera and the aim point, settling in 8 frames
for t in THUDS:
    for f, dz in ((t, 0.0), (t + 1, -0.12), (t + 2, 0.08), (t + 3, -0.05), (t + 5, 0.02), (t + 8, 0.0)):
        aim.location = (0, 0, 0.15 + dz)
        aim.keyframe_insert("location", frame=f)

os.makedirs(args.out, exist_ok=True)
bpy.ops.render.render(animation=True)
print("done", f0, f1)

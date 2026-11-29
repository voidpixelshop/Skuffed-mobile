# Usage: blender -b --python pose_avaturn_rifle.py -- <character.glb> <mixamo clip.glb> <gun.glb> <out.blend> <frame>
# Retargets one frame of a Mixamo clip onto an Avaturn rig, puts the gun (grip points from hybrid_engine weapons/*.json) in its hands,
# turns the barrel to -Y and saves a .blend for render_topdown.py. Then run centre_on_head.py on that .blend.
# Builds a posed avatar + rifle scene for render_topdown.py and saves it as a .blend.
import bpy, sys, math
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index("--")+1:]
CHAR, CLIP, GUN, OUT, FRAME = argv[0], argv[1], argv[2], argv[3], float(argv[4])
GRIP_R = Vector((0.0, 0.0619, 0.1063)); GRIP_L = Vector((0.0384, -0.2076, 0.1191))   # tommygun.json hands, glTF -> Blender axes
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def imp(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in before]
cobj = imp(CHAR); tgt = next(o for o in cobj if o.type == 'ARMATURE')
sobj = imp(CLIP); src = next(o for o in sobj if o.type == 'ARMATURE')
act = bpy.data.actions[-1]
src.animation_data_create(); src.animation_data.action = act
sc.frame_set(int(FRAME))
bpy.context.view_layer.update()
def rot(m): return m.to_quaternion()
for o in list(bpy.data.objects):        # clear target animation
    if o is tgt and o.animation_data: o.animation_data.action = None
order = []
def walk(b):
    order.append(b.name); [walk(c) for c in b.children]
walk(next(b for b in tgt.data.bones if b.parent is None))
done = 0
for name in order:
    sb = src.pose.bones.get('mixamorig:' + name)
    tb = tgt.pose.bones[name]
    if not sb: continue
    s_pose = rot(src.matrix_world @ sb.matrix); s_rest = rot(src.matrix_world @ sb.bone.matrix_local)
    t_rest = rot(tgt.matrix_world @ tb.bone.matrix_local)
    want = s_pose @ s_rest.inverted() @ t_rest
    bpy.context.view_layer.update()
    head = (tgt.matrix_world @ tb.matrix).translation
    mw = Matrix.Translation(head) @ want.to_matrix().to_4x4()
    tb.matrix = tgt.matrix_world.inverted() @ mw
    done += 1
bpy.context.view_layer.update()
print("[prep] retargeted bones:", done)
for o in sobj: bpy.data.objects.remove(o, do_unlink=True)
# palms: between the hand bone and the middle finger's base
def palm(side):
    h = tgt.pose.bones[side + 'Hand']; m = tgt.pose.bones.get(side + 'HandMiddle1')
    a = (tgt.matrix_world @ h.matrix).translation
    return (a + (tgt.matrix_world @ m.matrix).translation) / 2 if m else a
pr, pl = palm('Right'), palm('Left')
gobj = imp(GUN)
groot = bpy.data.objects.new('Gun', None); sc.collection.objects.link(groot)
for o in gobj:
    if o.parent is None: o.parent = groot
fwd = (pl - pr).normalized()                     # barrel direction from the hands
gfwd = (GRIP_L - GRIP_R).normalized()
up = Vector((0, 0, 1)); up = (up - fwd * up.dot(fwd)).normalized()
gup = Vector((0, 0, 1)); gup = (gup - gfwd * gup.dot(gfwd)).normalized()
def basis(f, u): r = f.cross(u); return Matrix((f, u, r)).transposed()
R = basis(fwd, up) @ basis(gfwd, gup).inverted()
groot.matrix_world = Matrix.Translation(pr) @ R.to_4x4() @ Matrix.Translation(-GRIP_R)
bpy.context.view_layer.update()
# muzzle = the gun's furthest vertex along the barrel
dg = bpy.context.evaluated_depsgraph_get(); best = None
for o in gobj:
    if o.type != 'MESH': continue
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    for v in me.vertices:
        p = ev.matrix_world @ v.co
        if best is None or p.dot(fwd) > best.dot(fwd): best = p
    ev.to_mesh_clear()
# turn everything about the armature origin so the barrel points -Y (Blender default forward)
centre = tgt.matrix_world.translation.copy()
ang = math.atan2(fwd.y, fwd.x); spin = Matrix.Rotation(-math.pi / 2 - ang, 4, 'Z')
piv = Matrix.Translation(centre) @ spin @ Matrix.Translation(-centre)
for o in bpy.data.objects:
    if o.parent is None: o.matrix_world = piv @ o.matrix_world
best = piv @ best
bpy.context.view_layer.update()
print("[prep] barrel pitch deg", round(math.degrees(math.asin(max(-1, min(1, fwd.z)))), 1))
print("[prep] muzzle offset from centre (m): along %.3f side %.3f" % (-(best - centre).y, (best - centre).x))
bpy.ops.wm.save_as_mainfile(filepath=OUT)

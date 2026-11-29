# Usage: blender -b <posed.blend> --python centre_on_head.py  (shifts the pose so the head/shoulders sit on the sprite's turning centre; saves in place)
import bpy, math
from mathutils import Vector, Matrix
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bpy.context.view_layer.update()
def wpos(n): return arm.matrix_world @ arm.pose.bones[n].head
mid = (wpos('Head') + (wpos('LeftShoulder') + wpos('RightShoulder')) / 2) / 2
c = arm.matrix_world.translation
d = Vector((mid.x - c.x, mid.y - c.y, 0))
# move every root object by -d so the head/shoulder point sits on the armature origin
print("[rc] moved", tuple(round(x, 3) for x in d))
hips = arm.pose.bones['Hips']
hips.matrix = arm.matrix_world.inverted() @ Matrix.Translation(-d) @ arm.matrix_world @ hips.matrix
for o in bpy.data.objects:
    if o.parent is None and o.type != 'ARMATURE' and not any(m.type == 'ARMATURE' for m in getattr(o, 'modifiers', [])):
        o.matrix_world = Matrix.Translation(-d) @ o.matrix_world
bpy.context.view_layer.update()
c = arm.matrix_world.translation
dg = bpy.context.evaluated_depsgraph_get(); reach = 0; muz = None
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    for v in me.vertices:
        p = ev.matrix_world @ v.co
        reach = max(reach, abs(p.x - c.x), abs(p.y - c.y))
        if o.name.startswith(('Plane', 'Cyl', 'Cube')) and (muz is None or p.y < muz.y): muz = p
    ev.to_mesh_clear()
sh = (wpos('LeftShoulder') - wpos('RightShoulder')).length
ortho = 2 * reach * 1.16
print("[rc] reach %.3f ortho %.3f muzzle along %.3f side %.3f shoulders %.3f" % (reach, ortho, -(muz - c).y, (muz - c).x, sh))
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)

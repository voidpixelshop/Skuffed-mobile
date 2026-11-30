"""Render a head-and-shoulders portrait of an Avaturn character for the talking-face box.

    blender -b --python render_portrait.py -- <character.glb> <out.png> [size=256] [turn_degrees=12]

Front view (Avaturn faces glTF +Z = Blender -Y), a slight three-quarter turn, framed on the Head bone,
dark background with a coloured rim light so the face reads at small sizes.
"""
import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[:2]
SIZE = int(argv[2]) if len(argv) > 2 else 256
TURN = math.radians(float(argv[3]) if len(argv) > 3 else 12)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in bpy.data.objects:   # hide helper meshes that are not skinned
    if o.type == 'MESH' and not any(m.type == 'ARMATURE' for m in o.modifiers): o.hide_render = True
bpy.context.view_layer.update()
head_b = next(b for b in arm.pose.bones if b.name.split(':')[-1] == 'Head')
head = arm.matrix_world @ head_b.head
top = arm.matrix_world @ head_b.tail
hh = max(0.18, (top - head).length * 2.4)          # rough head height
target = head + Vector((0, 0, hh * 0.25))          # centre a little above the neck joint

sc = bpy.context.scene
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = OUT
try: sc.view_settings.view_transform = 'Standard'
except Exception: pass

cd = bpy.data.cameras.new("Cam"); cd.lens = 85; cd.clip_start = 0.01
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
dist = 1.05
d = Vector((math.sin(TURN), -math.cos(TURN), 0.04)).normalized()
cam.location = target + d * dist
cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
sc.camera = cam


def light(kind, energy, rot, color=(1, 1, 1), size=None):
    ld = bpy.data.lights.new(kind + str(energy), kind); ld.energy = energy; ld.color = color
    if size is not None and hasattr(ld, 'size'): ld.size = size
    o = bpy.data.objects.new(ld.name, ld); o.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(o)


light('SUN', 3.2, (70, 0, 35))                        # key, from the front-left above
light('SUN', 1.0, (75, 0, -50), (0.8, 0.85, 1.0))     # fill
light('SUN', 2.5, (-60, 0, 180), (0.7, 0.9, 1.0))     # rim from behind
bpy.ops.render.render(write_still=True)
print('[portrait]', OUT)

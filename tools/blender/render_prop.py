"""Render a prop (e.g. a weapon .glb) as a pickup icon: lying on its side, longest side across the image.

    blender -b --python render_prop.py -- <model.glb> <out.png> [size=192]

Looks along the model's thinnest axis (so a gun shows its side profile, not its thin top edge), turns
the longest axis to image-right, fits it with a small margin, transparent background.
"""
import bpy, sys, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[:2]
SIZE = int(argv[2]) if len(argv) > 2 else 192

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
ext = hi - lo; centre = (lo + hi) / 2
axes = sorted(range(3), key=lambda i: ext[i])          # thin, mid, long
thin, long_ = axes[0], axes[2]
E = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
# rotate the model so thin -> world Z (towards the camera) and long -> world X
x, z = E[long_], E[thin]; y = z.cross(x)
R = Matrix((x, y, z)).to_4x4()                         # rows: model axes -> world axes
root = bpy.data.objects.new('Root', None); bpy.context.scene.collection.objects.link(root)
for o in bpy.data.objects:
    if o.parent is None and o is not root: o.parent = root
root.matrix_world = R @ Matrix.Translation(-centre)
bpy.context.view_layer.update()

sc = bpy.context.scene
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
sc.render.resolution_x = sc.render.resolution_y = SIZE
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = OUT
cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cd.ortho_scale = ext[long_] * 1.12; cd.clip_end = 100
cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam)
cam.location = (0, 0, 10); sc.camera = cam
ld = bpy.data.lights.new("Sun", "SUN"); ld.energy = 3.5
lo_ = bpy.data.objects.new("Sun", ld); lo_.rotation_euler = (math.radians(30), math.radians(-20), 0)
sc.collection.objects.link(lo_)
bpy.ops.render.render(write_still=True)
print('[prop]', OUT)

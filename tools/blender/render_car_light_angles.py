"""Render CPU Cycles previews for an animated car from eight azimuths.
blender -t 3 -b car_lights.blend --python render_car_light_angles.py -- OUTPUT_DIR PREFIX [ANGLE_COUNT]
"""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);name=args[1];count=int(args[2]) if len(args)>2 else 8
out.mkdir(parents=True,exist_ok=True);s=bpy.context.scene;cam=s.camera
meshes=[o for o in s.objects if o.type=='MESH' and 'light' not in o.name.lower() and not o.hide_render]
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);mid=(lo+hi)/2;extent=hi-lo
cam.data.ortho_scale=max(extent.x,extent.y)*1.32;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=4;s.cycles.use_denoising=True;s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.film_transparent=True
for direction in range(count):
 angle=2*math.pi*direction/8;cam.location=mid+Vector((math.sin(angle)*8,-math.cos(angle)*8,3));cam.rotation_euler=(mid-cam.location).to_track_quat('-Z','Y').to_euler()
 for frame in (1,4,7,13,19,22,25):
  s.frame_set(frame);s.render.filepath=str(out/f'{name}_d{direction}_f{frame:02}.png');bpy.ops.render.render(write_still=True)
 print('RENDERED DIRECTION',name,direction,flush=True)

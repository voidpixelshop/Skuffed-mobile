"""Combine near-side hinged doors, interiors and baked car-light frames.
blender -t 3 -b car_lights.blend --python render_car_door_lights.py -- OUTPUT_DIR CAR_ID [PREVIEW]
"""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];out=Path(args[0]);car=int(args[1]);preview=len(args)>2;out.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
objects=list(s.objects);door=next(o for o in objects if o.type=='MESH' and o.name.endswith('Door_R'))
points=[door.matrix_world@Vector(c) for c in door.bound_box];hinge=Vector(((min(p.x for p in points)+max(p.x for p in points))/2,min(p.y for p in points),0))
pivot=bpy.data.objects.new('Front door hinge',None);s.collection.objects.link(pivot);pivot.location=hinge;bpy.context.view_layer.update();world=door.matrix_world.copy();door.parent=pivot;door.matrix_parent_inverse=pivot.matrix_world.inverted();door.matrix_world=world;bpy.context.view_layer.update()
interior=[];base=Path('C:/Users/Jonah/OneDrive/Desktop/Skuffed-mobile/art/props/car_interior')
def insert(filename,name,center,scale):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(base/filename));added=list(set(bpy.data.objects)-before);bpy.context.view_layer.update()
 pts=[o.matrix_world@Vector(c) for o in added if o.type=='MESH' for c in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);mid=(lo+hi)/2
 group=bpy.data.objects.new(name,None);s.collection.objects.link(group)
 for o in added:
  if o.parent is None:o.parent=group
  if o.type=='MESH':
   interior.append(o)
   for mat in o.data.materials:
    if not mat or not mat.use_nodes or mat.get('garage_neutralized'):continue
    bsdf=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bsdf:continue
    c=bsdf.inputs['Base Color'];link=c.links[0].from_socket if c.is_linked else None;mix=mat.node_tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.8;mix.inputs[2].default_value=(.24,.24,.24,1)
    if link:mat.node_tree.links.new(link,mix.inputs[1])
    else:mix.inputs[1].default_value=c.default_value
    mat.node_tree.links.new(mix.outputs[0],c);mat['garage_neutralized']=True
 group.scale=(scale,)*3;group.location=(center[0]-mid.x*scale,center[1]-mid.y*scale,center[2]-lo.z*scale)
for x in (-.31,.31):insert('car-seat.glb','Seat',(x,-.35,.30),.65)
insert('car-dashboard.glb','Dashboard',(0,-.83,.49),.64)
cabin_data=bpy.data.lights.new('Door courtesy light','POINT');cabin_data.energy=22;cabin_data.color=(1,.78,.52);cabin_data.shadow_soft_size=.5
cabin=bpy.data.objects.new('Door courtesy light',cabin_data);s.collection.objects.link(cabin);cabin.location=(0,-.3,1.12)
bpy.context.view_layer.update();pts=[o.matrix_world@Vector(c) for o in objects if o.type=='MESH' and not o.hide_render for c in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);mid=(lo+hi)/2;ext=hi-lo
cam=s.camera;cam.data.ortho_scale=max(ext.x,ext.y)*1.32;cam.location=mid+Vector((-8,0,3));cam.rotation_euler=(mid-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=4;s.cycles.use_denoising=True;s.render.resolution_x=384;s.render.resolution_y=192;s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.film_transparent=True
for angle in ([0,3,5] if preview else range(6)):
 for light in ([1,4] if preview else [1,4,7,13,19,22,25]):
  s.frame_set(light);pivot.rotation_euler.z=math.radians(angle*20)
  for ob in interior:ob.hide_render=angle==0
  cabin.hide_render=angle==0
  s.render.filepath=str(out/f'car_{car}_door_light_{angle}_{light:02}.png');bpy.ops.render.render(write_still=True)
 print('RENDERED DOOR',car,angle,flush=True)

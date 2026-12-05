"""Prepare editable animated lights on the four garage cars.
Usage: blender -t 1 -b --python prepare_car_lights.py -- INPUT.glb OUTPUT.blend
CPU Cycles preview frames; existing car and door files are not modified.
"""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index('--')+1:3+sys.argv.index('--')]);bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(src));bpy.context.view_layer.update();objects=list(s.objects)
for o in objects:
 if 'DoorHole' in o.name:o.hide_render=True
meshes=[o for o in objects if o.type=='MESH' and not o.hide_render]
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);mid=(lo+hi)/2;ext=hi-lo
long=1 if ext.y>ext.x else 0;short=1-long; police='police' in src.name.lower();s.render.fps=12
for m in bpy.data.materials:
 if not m.use_nodes:continue
 b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if not b:continue
 name=m.name.lower()
 if name.startswith('headlights') or name.startswith('taillights'):
  head=name.startswith('headlights');b.inputs['Emission Color'].default_value=(1,.88,.7,1) if head else (1,.012,.006,1)
  strength=3 if head else 2
  for f,on in [(1,1),(19,1),(22,0),(25,0)]:
   b.inputs['Emission Strength'].default_value=strength*on;b.inputs['Emission Strength'].keyframe_insert(data_path='default_value',frame=f)
# Small emissive indicator meshes and nearby real lights supply the animated spill.
def lamp(name,location,color,frames):
 mat=bpy.data.materials.new(name);mat.use_nodes=True;b=mat.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Emission Color'].default_value=(*color,1)
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=.06,location=location);o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 data=bpy.data.lights.new(name+' spill','POINT');data.color=color;data.shadow_soft_size=.35;ob=bpy.data.objects.new(name+' spill',data);s.collection.objects.link(ob);ob.location=location
 for f,on in frames:
  b.inputs['Emission Strength'].default_value=8 if on else 0;b.inputs['Emission Strength'].keyframe_insert(data_path='default_value',frame=f)
  data.energy=18 if on else 0;data.keyframe_insert(data_path='energy',frame=f)
for end in (-1,1):
 for side in (-1,1):
  pos=mid.copy();pos[long]=mid[long]+end*ext[long]*.47;pos[short]=mid[short]+side*ext[short]*.39;pos.z=lo.z+ext.z*.38
  lamp(f'Indicator {end} {side}',pos,(1,.24,.015),[(1,0),(7,1 if side<0 else 0),(13,0),(19,1 if side>0 else 0),(25,0)])
  beam=pos.copy();beam[short]=mid[short]+side*ext[short]*.27
  lamp(('Headlight' if end<0 else 'Tail light')+f' {side}',beam,(1,.85,.6) if end<0 else (1,.015,.01),[(1,1),(19,1),(22,0),(25,0)])
if police:
 for side,color in [(-1,(1,.005,.01)),(1,(.005,.1,1))]:
  pos=mid.copy();pos[short]=mid[short]+side*ext[short]*.09;pos.z=hi.z+.05
  lamp('Police red' if side<0 else 'Police blue',pos,color,[(1,side<0),(4,side>0),(7,side<0),(10,side>0),(13,side<0),(16,side>0),(19,side<0),(22,side>0),(25,side<0)])
s.frame_start=1;s.frame_end=25;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=4;s.cycles.use_denoising=True;s.render.resolution_x=384;s.render.resolution_y=192;s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.film_transparent=True
world=bpy.data.worlds.new('Garage lighting');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Strength'].default_value=.18;s.world=world
light=bpy.data.lights.new('Garage softbox','AREA');light.energy=250;light.size=5;o=bpy.data.objects.new('Garage softbox',light);s.collection.objects.link(o);o.location=mid+Vector((0,-3,5));o.rotation_euler=(mid-o.location).to_track_quat('-Z','Y').to_euler()
camd=bpy.data.cameras.new('Camera');camd.type='ORTHO';camd.ortho_scale=max(ext.x,ext.y)*1.25;cam=bpy.data.objects.new('Camera',camd);s.collection.objects.link(cam);cam.location=mid+Vector((0,-8,3));cam.rotation_euler=(mid-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
out.parent.mkdir(parents=True,exist_ok=True);s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out));print('PREPARED',src.name,'long_axis',long,'police',police,flush=True)

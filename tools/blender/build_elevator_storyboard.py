"""Build a separate low-cost elevator storyboard using existing character assets.
Background: blender -t 1 -b rook_equipped.blend --python this_file -- OUT.blend yes|no
The video is a blocking draft. Source models are never overwritten.
"""
import bpy,sys,math,random
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]);with_priya=sys.argv[-1]=='yes';s=bpy.context.scene
root=Path('C:/Users/Jonah/OneDrive/Desktop');hybrid=root/'hybrid_engine/assets';s.render.fps=12;s.frame_start=1;s.frame_end=300
rook=next(o for o in s.objects if o.type=='ARMATURE');rook.name='Rook rig'
# Record the existing retargeted rig pose samples, then build a fresh shot timeline.
samples={}
for f in list(range(1,37,5))+list(range(41,77,5))+list(range(81,117,5))+list(range(121,157,5)):
 s.frame_set(f);bpy.context.view_layer.update();samples[f]={b.name:(b.rotation_mode,b.rotation_quaternion.copy(),b.rotation_euler.copy()) for b in rook.pose.bones}
rook.animation_data_clear()
for start,source in [(1,1),(42,1),(62,81),(84,81),(100,41),(130,41),(162,1),(210,121),(254,1),(275,1)]:
 for i in range(8):
  frame=start+i*3;key=source+i*5
  if key not in samples:continue
  for bone in rook.pose.bones:
   mode,q,e=samples[key][bone.name];bone.rotation_mode=mode
   if mode=='QUATERNION':bone.rotation_quaternion=q;bone.keyframe_insert(data_path='rotation_quaternion',frame=frame)
   else:bone.rotation_euler=e;bone.keyframe_insert(data_path='rotation_euler',frame=frame)
for ob in list(s.objects):
 if ob.type=='CAMERA' or (ob.type=='MESH' and ob.name=='Icosphere'):bpy.data.objects.remove(ob,do_unlink=True)
rook.location=(0,1,0);rook.keyframe_insert(data_path='location',frame=1);rook.keyframe_insert(data_path='location',frame=100);rook.location=(0,-2.75,0);rook.keyframe_insert(data_path='location',frame=150);rook.keyframe_insert(data_path='location',frame=300)
def material(name,color,metal=0,rough=.65):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
metal=material('Aged elevator metal',(.12,.15,.16),.65);wall=material('Concrete',(.12,.13,.13));floor=material('Blood on concrete',(.11,.014,.012),.05,.38);red=material('Blood droplets',(.38,.006,.004),.05,.35);rock=material('Cave rock',(.075,.08,.075));amber=material('Lamp',(.85,.48,.08))
def box(name,loc,scale,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);return o
box('Concrete floor',(0,-2,-.1),(11,24,.2),wall);box('Bloodied lift floor',(0,-3.45,.005),(2.65,2.4,.025),floor)
box('Left corridor wall',(-3,-.3,1.7),(.25,7,3.4),wall);box('Right corridor wall',(3,-.3,1.7),(.25,7,3.4),wall)
for x in [-1,1]:
 o=box('Elevator door '+str(x),(x*.66,-2.35,1.42),(1.3,.11,2.8),metal);o.keyframe_insert(data_path='location',frame=1);o.keyframe_insert(data_path='location',frame=42);o.location.x=x*2.02;o.keyframe_insert(data_path='location',frame=64)
box('Elevator left frame',(-1.45,-2.35,1.5),(.2,.3,3),metal);box('Elevator right frame',(1.45,-2.35,1.5),(.2,.3,3),metal);box('Lift top',(0,-2.35,2.95),(3.1,.3,.2),metal)
box('Glass-wall rim L',(-1.4,-4.65,1.5),(.14,.14,3),metal);box('Glass-wall rim R',(1.4,-4.65,1.5),(.14,.14,3),metal);box('Lift upper rear rim',(0,-4.65,2.9),(2.9,.14,.14),metal)
# Cave depth and figures are low-detail blocking for a review, not a final environment.
random.seed(24)
for i in range(28):
 x=random.choice((-1,1))*random.uniform(4.5,7);y=random.uniform(-18,-5);z=random.uniform(2,5);o=box('Cave rock',(x,y,z),(random.uniform(.8,2),random.uniform(.8,2),random.uniform(2,5)),rock);o.rotation_euler=(random.uniform(-.35,.35),random.uniform(-.35,.35),random.uniform(-.7,.7))
def import_glb(path):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path));return list(set(bpy.data.objects)-before)
def import_rig(path):
 with bpy.data.libraries.load(str(path),link=False) as (available,chosen):
  chosen.objects=[name for name in available.objects if name not in {'Garage sprite camera','Icosphere'}]
 objects=[o for o in chosen.objects if o is not None]
 for o in objects:s.collection.objects.link(o)
 return objects
zobjs=import_rig(root/'Skuffed-mobile/cutscenes_blend/garage_sprite_zombie_walker_1_draft.blend');z=next(o for o in zobjs if o.type=='ARMATURE');z.name='Elevator zombie rig';z.rotation_mode='XYZ';z.location=(0,-3.7,0);z.rotation_euler.z=math.pi
z.keyframe_insert(data_path='location',frame=1);z.keyframe_insert(data_path='rotation_euler',frame=1);z.keyframe_insert(data_path='rotation_euler',frame=67);z.rotation_euler.x=math.radians(80);z.location.z=-.35;z.keyframe_insert(data_path='rotation_euler',frame=78);z.keyframe_insert(data_path='location',frame=78)
# Distant figures use linked duplicate rig/meshes to keep the sample inexpensive.
for i in range(12):
 parent=z.copy();parent.data=z.data;parent.name=f'Cave infected {i+1}';s.collection.objects.link(parent);parent.animation_data_clear();parent.rotation_mode='XYZ';parent.location=((i%4-1.5)*1.35,-7-(i//4)*2.2,0);parent.rotation_euler=(0,0,math.pi)
 for bone in parent.pose.bones:
  original=z.pose.bones.get(bone.name)
  if original:bone.rotation_mode=original.rotation_mode;bone.rotation_quaternion=original.rotation_quaternion;bone.rotation_euler=original.rotation_euler
 for ob in zobjs:
  if ob.parent==z and ob.type=='MESH':
   du=ob.copy();du.data=ob.data;du.parent=parent;s.collection.objects.link(du)
   for modifier in du.modifiers:
    if modifier.type=='ARMATURE' and modifier.object==z:modifier.object=parent
# Priya is a separate variant, retained as a named collection for editing.
if with_priya:
 prior=import_rig(root/'Skuffed-mobile/cutscenes_blend/garage_sprite_priya_draft.blend');pa=next(o for o in prior if o.type=='ARMATURE');pa.name='Priya rig';pa.location=(.85,1.9,0);pa.keyframe_insert(data_path='location',frame=1);pa.keyframe_insert(data_path='location',frame=100);pa.location=(.75,-2.2,0);pa.keyframe_insert(data_path='location',frame=150)
# Blood burst is timed to shot; edit individual droplets later.
for i in range(22):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=random.uniform(.025,.09),location=(0,-3.7,1.55));o=bpy.context.object;o.name='Blood burst';o.data.materials.append(red);o.scale=(0,0,0);o.keyframe_insert(data_path='scale',frame=66);o.scale=(1,1,1);o.keyframe_insert(data_path='scale',frame=69);o.location=(random.uniform(-.8,.8),random.uniform(-4.2,-3.2),random.uniform(.5,2.1));o.keyframe_insert(data_path='location',frame=80);o.scale=(0,0,0);o.keyframe_insert(data_path='scale',frame=90)
cd=bpy.data.cameras.new('Cinematic camera');cam=bpy.data.objects.new('Cinematic camera',cd);s.collection.objects.link(cam);s.camera=cam;cd.lens=34
for frame,loc,target in [(1,(1.9,5.8,2.15),(0,-2.8,1.25)),(92,(1.9,5.8,2.15),(0,-2.8,1.25)),(160,(1.1,.2,1.85),(0,-5,1.5)),(240,(0,-3.25,1.65),(0,-10,1.4)),(300,(0,-3.4,1.62),(0,-12,1.4))]:
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert(data_path='location',frame=frame);cam.keyframe_insert(data_path='rotation_euler',frame=frame)
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=1;s.render.resolution_x=320;s.render.resolution_y=180;s.render.resolution_percentage=100;s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.film_transparent=False
world=bpy.data.worlds.new('Cave ambience');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.06,.075,.08,1);world.node_tree.nodes['Background'].inputs['Strength'].default_value=.3;s.world=world
for loc,power,color in [((0,1,3),260,(.8,.83,1)),((0,-5,3.8),450,(.5,.7,1)),((0,-11,4),600,(.4,.55,.7))]:
 ld=bpy.data.lights.new('Scene light','AREA');ld.energy=power;ld.color=color;ld.size=5;lo=bpy.data.objects.new('Scene light',ld);s.collection.objects.link(lo);lo.location=loc;lo.rotation_euler=(Vector((0,loc[1],0))-lo.location).to_track_quat('-Z','Y').to_euler()
s.frame_set(1);out.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(out));print('BUILT',out,'PRIYA',with_priya,flush=True)

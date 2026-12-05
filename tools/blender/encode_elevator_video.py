import bpy,sys
from pathlib import Path
folder=Path(sys.argv[sys.argv.index('--')+1]);out=Path(sys.argv[-1]);bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.fps=3;s.render.resolution_x=320;s.render.resolution_y=180;s.render.resolution_percentage=100;s.frame_start=1;s.frame_end=75
seq=s.sequence_editor_create();strip=seq.strips.new_image(name='Preview frames',filepath=str(folder/'frame_0001.png'),channel=1,frame_start=1)
for i in range(2,76):strip.elements.append(f'frame_{i:04}.png')
audio=folder.parent;fx=Path('C:/Users/Jonah/OneDrive/Desktop/hybrid_engine/assets/sounds')
for channel,name,path,frame,volume in [(2,'Rook armor',audio/'rook_armor.mp3',2,1),(3,'Maya warning',audio/'maya_warning.mp3',24,1),(4,'Rook ready',audio/'rook_ready.mp3',68,1),(5,'Gun',fx/'gun_mg.mp3',18,.6),(6,'Impact',fx/'gore.mp3',18,.7),(7,'Wet step',fx/'hit_flesh.mp3',29,.3)]:
 sound=seq.strips.new_sound(name=name,filepath=str(path),channel=channel,frame_start=frame);sound.volume=volume
s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.audio_codec='AAC';s.render.ffmpeg.constant_rate_factor='MEDIUM';s.render.filepath=str(out);s.render.use_sequencer=True
bpy.ops.render.render(animation=True);print('VIDEO',out,flush=True)

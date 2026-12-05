import bpy,sys
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True);s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=1;s.cycles.use_denoising=True;s.render.resolution_x=320;s.render.resolution_y=180;s.render.resolution_percentage=100;s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.use_sequencer=False
for index,frame in enumerate(range(1,301,4),1):
 if (out/f'frame_{index:04}.png').is_file():continue
 s.frame_set(frame);s.render.filepath=str(out/f'frame_{index:04}.png');bpy.ops.render.render(write_still=True)
 if index%10==0:print('PREVIEW FRAME',index,'OF 75',flush=True)

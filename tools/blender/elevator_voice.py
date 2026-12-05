import asyncio,sys,json
from pathlib import Path
sys.path.insert(0,r'C:\Users\Jonah\AppData\Local\skuffed_tools\edge_tts')
import edge_tts
out=Path(r'C:\Users\Jonah\OneDrive\Desktop\Skuffed-mobile\cutscenes_blend\elevator_sequence')
lines=[('rook_armor','Thank goodness for that SWAT pack.','en-US-ChristopherNeural','-6%','-7Hz'),('maya_warning','Rook, that was the last one. That elevator goes down to the lower levels. Be careful! There is no telling what is down there.','en-US-AvaMultilingualNeural','-5%','+0Hz'),('rook_ready',"I'm fucking ready!",'en-US-ChristopherNeural','-6%','-7Hz')]
async def run():
 for name,text,voice,rate,pitch in lines:
  audio=bytearray();words=[]
  async for c in edge_tts.Communicate(text,voice,rate=rate,pitch=pitch,boundary='WordBoundary').stream():
   if c['type']=='audio':audio.extend(c['data'])
   elif c['type']=='WordBoundary':words.append({'text':c['text'],'start':c['offset']/10000000,'duration':c['duration']/10000000})
  if not audio:raise RuntimeError('No speech for '+name)
  (out/(name+'.mp3')).write_bytes(audio);(out/(name+'.json')).write_text(json.dumps({'voice':voice,'text':text,'words':words},indent=2),encoding='utf8');print('SAVED',name,len(audio),flush=True)
asyncio.run(run())

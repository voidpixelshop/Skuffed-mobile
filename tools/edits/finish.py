"""Final master for any Short, ours or a Blender render: one command before it can be posted.

    python finish.py IN.mp4 OUT.mp4

1080x1920, constant 30 fps (60 if the source is 60), H.264 high profile CRF 17 with a high bitrate cap so
dark, gradient-heavy 3D lighting doesn't band, AAC 256k 48 kHz, loudness set to -14 LUFS with true peak
under -1.5 dBTP (two-pass loudnorm), then qa.py on the result. Exits 1 if QA fails.
"""
import json
import re
import subprocess
import sys

import qa

src, dst = sys.argv[1], sys.argv[2]
info = qa.probe(src)
v = next(s for s in info["streams"] if s["codec_type"] == "video")
fps = 60 if round(qa.rate(v["r_frame_rate"])) >= 60 else 30
has_audio = any(s["codec_type"] == "audio" for s in info["streams"])
vf = (f"scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,"
      f"fps={fps},setsar=1,format=yuv420p")
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-vf", vf,
       "-c:v", "libx264", "-profile:v", "high", "-preset", "slow", "-crf", "17", "-maxrate", "16M", "-bufsize", "32M",
       "-g", str(fps * 2), "-movflags", "+faststart"]
if has_audio:
    m = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", src, "-af",
                        "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(re.findall(r"\{[^{}]*\}", m)[-1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,"
          "aresample=48000")
    cmd += ["-af", af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest"]
subprocess.run(cmd + [dst], check=True)
res, _ = qa.check(dst)
for r in res:
    print(f"{r['result']:4}  {r['check']:9} {r['detail']}")
sys.exit(1 if any(r["result"] == "FAIL" for r in res) else 0)

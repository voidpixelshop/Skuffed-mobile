"""3D vs original, split screen. Needs the original clip, which is not in this repo.

    python3 versus.py ORIGINAL.mp4 OUR_3D.mp4 OUT.mp4 "HOOK LINE" [--offset 0.0] [--wide] [--sound original|3d]

Vertical (default, 1080x1920): the two clips side by side in the middle, labels above,
hook on top. --wide makes a 1920x1080 version for YouTube. --offset shifts the original
by that many seconds if the two are not in step. Sound comes from our 3D version unless
you pass --sound original. Credit the original creator in the caption when you post.
"""
import argparse
import os

from engine import FONTS, FPS, run

p = argparse.ArgumentParser()
p.add_argument("original")
p.add_argument("ours")
p.add_argument("out")
p.add_argument("hook")
p.add_argument("--offset", type=float, default=0.0)
p.add_argument("--wide", action="store_true")
p.add_argument("--sound", choices=("original", "3d"), default="3d")
a = p.parse_args()

W, H = (1920, 1080) if a.wide else (1080, 1920)
pw, ph = (608, 1080) if a.wide else (540, 960)  # one pane
x0 = (W - 2 * pw) // 2
y0 = 0 if a.wide else 520
font = os.path.join(FONTS, "Anton.ttf")


def pane(i, label, colour):
    """One half. Wide: label inside the pane. Vertical: label goes above it, on the canvas."""
    tag = (f",drawtext=fontfile='{font}':text='{label}':fontsize=54:fontcolor={colour}:borderw=6"
           f":bordercolor=black:x=(w-text_w)/2:y=24") if a.wide else ""
    return f"[{i}:v]fps={FPS},scale={pw}:{ph}:force_original_aspect_ratio=increase,crop={pw}:{ph}{tag}[p{i}]"


def label(text_, colour, centre):
    return (f",drawtext=fontfile='{font}':text='{text_}':fontsize=60:fontcolor={colour}:borderw=6"
            f":bordercolor=black:x={centre}-text_w/2:y={y0 - 84}")


hook = a.hook.replace("\\", "").replace("'", "’").replace(":", "\\:")
hy = 40 if a.wide else 250
fc = ";".join([
    pane(0, "ORIGINAL", "white"), pane(1, "3D", "0xFFD23F"),
    f"color=c=black:s={W}x{H}:r={FPS}[bg]",
    f"[bg][p0]overlay={x0}:{y0}:shortest=1[a]",
    f"[a][p1]overlay={x0 + pw}:{y0}:shortest=1,drawbox=x={x0 + pw - 3}:y={y0}:w=6:h={ph}:color=white:t=fill"
    + ("" if a.wide else f",drawtext=fontfile='{font}':text='{hook}':fontsize=92:fontcolor=0xFFD23F:borderw=7"
       f":bordercolor=black:x=(w-text_w)/2:y={hy}" + label("ORIGINAL", "white", x0 + pw // 2)
       + label("3D", "0xFFD23F", x0 + pw + pw // 2))
    + f",drawtext=fontfile='{font}':text='@SKUFFEDFRAMES':fontsize=44:fontcolor=white@0.8:borderw=4"
      f":bordercolor=black:x=(w-text_w)/2:y={y0 + ph + 30 if not a.wide else H - 70}[v]",
])
run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(max(0, a.offset)), "-i", a.original,
     "-ss", str(max(0, -a.offset)), "-i", a.ours, "-filter_complex", fc, "-map", "[v]",
     "-map", "0:a?" if a.sound == "original" else "1:a?", "-shortest", "-c:v", "libx264", "-crf", "20",
     "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out])
print(a.out)

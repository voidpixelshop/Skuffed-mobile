"""Small ffmpeg edit engine: shots -> joined video -> text and music pass.

A shot is cut from one clip with a zoom, an optional drift, a speed and an
optional white flash. build() renders every shot to the same format, joins
them, then burns in the text and mixes the music in one final encode.
"""
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.environ.get("SKUFFED_CLIPS", os.path.join(HERE, "clips"))
FONTS = os.environ.get("SKUFFED_FONTS", os.path.join(HERE, "fonts"))
OUT = os.environ.get("SKUFFED_OUT", os.path.join(HERE, "out"))
FPS = 30

# Playblasts with a "Frame 123" counter in the bottom-left corner: crop it away.
FRAME_COUNTER = {
    "1_bedroom_dance_v1", "1_dylan_rainy_day_take_1", "1_gavin_chair_and_window_v4",
    "1_hallway_dance_v3", "1_office_dance_v5", "1_rain_cliff_v1", "1_tim_the_knight_take_1",
    "1_trio_dance_v3", "1_tyrell_new_track_take_1", "1_tyrells_dad_new_hit_single_take_1",
    "2_rig_tools_stunt_finale_v7", "4_rig_tools_skate_and_rifle_combo", "4_rig_tools_stadium_action_scene",
}
# Measured mean volume (dB) of each clip, used to bring voices to the same level.
MEAN_DB = {
    "1_but_did_you_die_v1": -22.0, "2_pulled_over_v1": -18.9, "6_looks_like_hes_floating_v2": -22.4,
    "1_bedroom_dance_v1": -14.0, "1_dylan_rainy_day_take_1": -26.7, "1_gavin_chair_and_window_v4": -23.5,
    "1_grease_shack_burger_to_the_face": -19.3, "1_hallway_dance_v3": -16.7, "1_office_dance_v5": -13.4,
    "1_rain_cliff_v1": -30.3, "1_tim_the_knight_take_1": -26.4, "1_trio_dance_v3": -17.8,
    "1_tyrell_new_track_take_1": -24.3, "1_tyrells_dad_new_hit_single_take_1": -25.4,
    "2_rig_tools_stunt_finale_v7": -34.2,
    # Skuffed Latest 3 and 4, as uploaded (captions and a title are already burned in)
    "yt_pick_a_card": -14.1, "yt_bleeped_commercial": -14.9, "yt_media_day": -17.2, "yt_burger_truck": -14.4,
    "yt_rex_kwon_do": -27.9, "yt_slow_friend": -17.3, "yt_worst_detective": -11.3,
}
TARGET_DB = -17.0


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg failed:\n" + " ".join(cmd)[:600] + "\n" + r.stderr[-1500:])


def shot(clip, ss, dur, zoom=1.0, z1=None, cx=0.5, cy=0.3, speed=1.0, rev=False,
         flash=False, audio=False, glitch=False, grade=True):
    return dict(clip=clip, ss=ss, dur=dur, zoom=zoom, z1=z1, cx=cx, cy=cy, speed=speed,
                rev=rev, flash=flash, audio=audio, glitch=glitch, grade=grade)


def _render_shot(s, path, wide):
    src = os.path.join(CLIPS, s["clip"] + ".mp4")
    take = s["dur"] * s["speed"]
    vf = ["crop='min(iw,ih*9/16)':ih"]
    if s["clip"] in FRAME_COUNTER:
        vf.append("crop=iw*0.93:ih*0.93:iw*0.035:0")
    vf.append(f"fps={FPS}")
    if s["rev"]:
        vf.append("reverse")
    if s["speed"] != 1:
        vf.append(f"setpts=PTS/{s['speed']}")
    z0, z1 = s["zoom"], s["z1"]
    if z1 is None:
        if z0 > 1:
            vf.append(f"crop=iw/{z0}:ih/{z0}:(iw-iw/{z0})*{s['cx']}:(ih-ih/{z0})*{s['cy']}")
        vf.append("scale=1080:1920:flags=lanczos")
    else:  # drifting zoom
        frames = max(1, round(s["dur"] * FPS))
        vf.append("scale=2160:3840:flags=bicubic")
        vf.append(
            f"zoompan=z='{z0}+({z1}-{z0})*on/{frames}':x='(iw-iw/zoom)*{s['cx']}':y='(ih-ih/zoom)*{s['cy']}'"
            f":d=1:s=1080x1920:fps={FPS}")
    vf.append("unsharp=5:5:0.6")
    if s["grade"]:
        vf.append("eq=contrast=1.06:saturation=1.22:gamma=1.12")
    if s["glitch"]:
        vf.append("rgbashift=rh=-10:bh=10")
    if s["flash"]:
        vf.append("fade=t=in:st=0:d=0.14:color=white")
    if wide:  # vertical clip centred on a blurred copy of itself, 1920x1080
        vf.append("split[a][b];[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,"
                  "gblur=sigma=28,eq=brightness=-0.18[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0")
    vf.append("format=yuv420p")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{s['ss']:.3f}", "-t", f"{take:.3f}", "-i", src]
    has_audio = s["audio"] and s["clip"] in MEAN_DB and not s["rev"]
    if has_audio:
        gain = min(14.0, TARGET_DB - MEAN_DB[s["clip"]])
        af = f"volume={gain}dB"
        if s["speed"] != 1:
            af += f",atempo={s['speed']}"
        af += ",aresample=48000,alimiter=limit=0.9"
        cmd += ["-filter_complex", f"[0:v]{','.join(vf)}[v];[0:a]{af}[a]", "-map", "[v]", "-map", "[a]"]
    else:
        cmd += ["-f", "lavfi", "-t", f"{s['dur']:.3f}", "-i", "anullsrc=r=48000:cl=stereo",
                "-filter_complex", f"[0:v]{','.join(vf)}[v]", "-map", "[v]", "-map", "1:a"]
    cmd += ["-t", f"{s['dur']:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "15",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-video_track_timescale", "15360", path]
    run(cmd)


def text(t0, t1, body, y, size=84, color="white", font="Anton", border=7, x=None):
    """One text card; lines in `body` are centred separately."""
    return dict(t0=t0, t1=t1, body=body, y=y, size=size, color=color, font=font, border=border, x=x)


def words_to_caps(words, offset, y, size=92, group=3, color="white", fix=None, until=None):
    """Word timings -> short pop-up captions: a few words at a time, breaking at punctuation.

    until: no caption runs past this time on the timeline.
    """
    fix = fix or {}
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= group or w[2][-1] in ",.?!":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, chunk in enumerate(chunks):
        end = chunks[i + 1][0][0] if i + 1 < len(chunks) else chunk[-1][1] + 0.35
        t0, t1 = offset + chunk[0][0], offset + min(end, chunk[-1][1] + 0.9)
        if until is not None:
            t1 = min(t1, until)
        if t1 - t0 < 0.08:
            continue
        body = " ".join(fix.get(w[2], w[2]) for w in chunk).upper()
        out.append(text(t0, t1, body, y, size, color))
    return out


def _drawtext(items, tmp):
    parts = []
    for n, it in enumerate(items):
        for k, line in enumerate(it["body"].split("\n")):
            tf = os.path.join(tmp, f"t{n}_{k}.txt")
            with open(tf, "w", encoding="utf8") as f:
                f.write(line)
            x = "(w-text_w)/2" if it["x"] is None else str(it["x"])
            parts.append(
                f"drawtext=fontfile='{os.path.join(FONTS, it['font'] + '.ttf')}':textfile='{tf}'"
                f":fontsize={it['size']}:fontcolor={it['color']}:borderw={it['border']}:bordercolor=black"
                f":shadowcolor=black@0.6:shadowx=4:shadowy=5:x={x}:y={it['y'] + k * int(it['size'] * 1.18)}"
                f":enable='between(t,{it['t0']:.3f},{it['t1']:.3f})'")
    return parts


def build(name, shots, texts=(), music=None, music_gain=0.8, duck=(), only=(), wide=False, extra_vf=(), bar=False,
          wide_kbps=850):
    """Render `shots`, join them, add `texts` and `music`, write OUT/name.mp4.

    duck: (t0, t1) windows where the music drops under a voice.
    only: if given, the music plays in these (t0, t1) windows and nowhere else.
    bar: draw a progress bar along the top edge.
    wide_kbps: video bitrate cap of the 720p long-form encode.
    """
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            for i, s in enumerate(shots):
                p = os.path.join(tmp, f"s{i:03d}.mp4")
                _render_shot(s, p, wide)
                f.write(f"file '{p}'\n")
        joined = os.path.join(tmp, "joined.mp4")
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])
        vf = list(extra_vf) + _drawtext(texts, tmp)
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", joined]
        chain = ",".join(vf) if vf else "null"
        if bar:
            w = 1920 if wide else 1080
            fc = (f"color=c=0xFFD23F:s={w}x14:r={FPS}[bar];[0:v][bar]overlay=x='-w+W*t/{total(shots):.3f}':y=0"
                  f":shortest=1,{chain}[v]")
        else:
            fc = f"[0:v]{chain}[v]"
        if music:
            cmd += ["-i", music]
            vol = "0" if only else str(music_gain)
            for a, b in only:
                vol = f"if(between(t,{a:.2f},{b:.2f}),{music_gain},{vol})"
            for a, b in duck:
                vol = f"if(between(t,{a:.2f},{b:.2f}),{music_gain * 0.22:.3f},{vol})"
            fc += (f";[1:a]volume='{vol}':eval=frame[m];[0:a][m]amix=inputs=2:normalize=0:duration=first,"
                   "alimiter=limit=0.95[a]")
            amap = "[a]"
        else:
            amap = "0:a"
        out = os.path.join(OUT, name + ".mp4")
        # Sized to stay under the 32 MB per-file limit of an artifact page: verticals at 1080x1920,
        # the long-form cut at 720p (set SKUFFED_FULL=1 to keep it at 1080p for a direct upload).
        if wide and not os.environ.get("SKUFFED_FULL"):
            fc = fc.replace("[v]", ",scale=1280:720:flags=lanczos[v]", 1)
            rate = ["-crf", "24", "-maxrate", f"{wide_kbps}k", "-bufsize", f"{wide_kbps * 4}k", "-preset", "slow", "-b:a", "128k"]
        else:
            rate = ["-crf", "21", "-maxrate", "4200k", "-bufsize", "8400k", "-preset", "medium", "-b:a", "192k"]
        cmd += ["-filter_complex", fc, "-map", "[v]", "-map", amap, "-c:v", "libx264", *rate,
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", out]
        run(cmd)
    return out


def total(shots):
    return sum(s["dur"] for s in shots)

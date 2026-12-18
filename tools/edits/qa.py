"""Quality gate for a finished Short: catches the glitches viewers judge hardest.

    python qa.py VIDEO.mp4 [--json]

Checks, each PASS / WARN / FAIL:
  format      1080x1920 (9:16), constant 30 or 60 fps, H.264 + AAC, bitrate high enough not to smear
  length      3 to 180 s (Shorts limit); 8-60 s is the playbook's sweet spot
  hook        something moves in the first 0.5 s (no static or black opening)
  black       no black frames anywhere (a missing render or a bad cut)
  freeze      no frozen stretch over 0.6 s (dropped frames, a render that stopped)
  dupes       few duplicate frames (stutter from a wrong frame rate)
  silence     no dead air over 1.2 s, and sound in the first 0.3 s
  loudness    integrated -16 to -12 LUFS (Shorts plays at about -14), true peak at or under -1 dBTP
  sync        audio and video tracks end within 0.1 s of each other
Exit code 0 when nothing FAILs.
"""
import json
import re
import subprocess
import sys


def ff(args):
    return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *args], capture_output=True, text=True).stderr


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def rate(s):
    a, b = s.split("/")
    return float(a) / float(b) if float(b) else 0.0


def check(path):
    out = []
    add = lambda name, level, msg: out.append({"check": name, "result": level, "detail": msg})
    info = probe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    if not v:
        add("format", "FAIL", "no video stream")
        return out, dur
    w, h, fps, afps = v["width"], v["height"], rate(v["r_frame_rate"]), rate(v.get("avg_frame_rate", "0/1"))
    kbps = int(info["format"].get("bit_rate", 0)) // 1000
    probs = []
    if (w, h) != (1080, 1920):
        probs.append(f"{w}x{h}, want 1080x1920")
    if round(fps) not in (30, 60) or abs(fps - afps) > 0.5:
        probs.append(f"frame rate {fps:.2f} (avg {afps:.2f}), want a constant 30 or 60")
    if v["codec_name"] != "h264" or not a or a["codec_name"] != "aac":
        probs.append(f"codecs {v['codec_name']}/{a['codec_name'] if a else 'no audio'}, want h264/aac")
    if kbps and kbps < 3000:
        probs.append(f"{kbps} kb/s is low for 1080p: gradients and dark scenes will band and smear")
    add("format", "FAIL" if any("want" in p for p in probs) else ("WARN" if probs else "PASS"),
        "; ".join(probs) or f"{w}x{h} {fps:.0f} fps, {kbps} kb/s")
    add("length", "FAIL" if not 3 <= dur <= 180 else ("PASS" if 8 <= dur <= 60 else "WARN"), f"{dur:.1f} s")

    # black frames and frozen stretches in one pass
    log = ff(["-i", path, "-vf", "blackdetect=d=0.04:pic_th=0.97,freezedetect=n=0.002:d=0.6", "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    freezes = re.findall(r"freeze_start: ([\d.]+).*?freeze_duration: ([\d.]+)", log, re.S)
    add("black", "FAIL" if blacks else "PASS",
        ", ".join(f"{float(s):.2f}-{float(e):.2f}s" for s, e in blacks[:5]) or "none")
    add("freeze", "FAIL" if freezes else "PASS",
        ", ".join(f"{float(s):.2f}s for {float(d):.2f}s" for s, d in freezes[:5]) or "none")
    # motion in the opening half second
    log = ff(["-t", "0.5", "-i", path, "-vf", "select='gt(scene,0)',metadata=print", "-an", "-f", "null", "-"])
    scores = [float(x) for x in re.findall(r"lavfi.scene_score=([\d.]+)", log)]
    moving = sum(s > 0.003 for s in scores)
    add("hook", "PASS" if moving >= 3 else "WARN", f"{moving} of {len(scores)} opening frames change")
    # duplicate frames (stutter)
    log = ff(["-i", path, "-vf", "mpdecimate=hi=64*2:lo=64*0.5:frac=0.1", "-an", "-f", "null", "-"])
    drops = len(re.findall(r"drop pts", log)) or log.count(" drop ")
    total = max(1, int(dur * (fps or 30)))
    kept = re.findall(r"frame=\s*(\d+)", log)
    if kept:
        drops = total - int(kept[-1])
    pct = 100 * max(0, drops) / total
    add("dupes", "PASS" if pct < 8 else ("WARN" if pct < 20 else "FAIL"), f"{pct:.0f}% repeated frames")
    if not a:
        add("silence", "FAIL", "no audio track")
        return out, dur
    log = ff(["-i", path, "-af", "silencedetect=n=-45dB:d=1.2", "-vn", "-f", "null", "-"])
    gaps = re.findall(r"silence_start: ([\d.]+).*?silence_duration: ([\d.]+)", log, re.S)
    log0 = ff(["-t", "0.3", "-i", path, "-af", "volumedetect", "-vn", "-f", "null", "-"])
    m = re.search(r"max_volume: ([-\d.]+) dB", log0)
    quiet_start = m is None or float(m.group(1)) < -40
    msg = ", ".join(f"{float(s):.1f}s for {float(d):.1f}s" for s, d in gaps[:5]) or "none"
    add("silence", "WARN" if gaps or quiet_start else "PASS", msg + ("; silent first 0.3 s" if quiet_start else ""))
    log = ff(["-i", path, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"])
    i = re.findall(r"I:\s+([-\d.]+) LUFS", log)
    tp = re.findall(r"Peak:\s+([-\d.]+) dBFS", log)
    lufs, peak = (float(i[-1]) if i else -99), (float(tp[-1]) if tp else 0)
    lvl = "PASS" if -16 <= lufs <= -12 and peak <= -1 else ("FAIL" if lufs < -22 or peak > 0 else "WARN")
    add("loudness", lvl, f"{lufs:.1f} LUFS, true peak {peak:.1f} dBTP (want -14 LUFS, at or under -1 dBTP)")
    vd, ad = float(v.get("duration", dur)), float(a.get("duration", dur))
    add("sync", "PASS" if abs(vd - ad) <= 0.1 else "WARN", f"video {vd:.2f}s, audio {ad:.2f}s")
    return out, dur


if __name__ == "__main__":
    res, dur = check(sys.argv[1])
    if "--json" in sys.argv:
        print(json.dumps(res))
    else:
        for r in res:
            print(f"{r['result']:4}  {r['check']:9} {r['detail']}")
    sys.exit(1 if any(r["result"] == "FAIL" for r in res) else 0)

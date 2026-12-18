"""Split one long voice-memo session from the voice prompter into a clean file per take.

    python split_takes.py SESSION.m4a lines.json OUT_DIR

The prompter plays a 0.4 s cue tone before each line at 500 + 40 x line id Hz. This finds every tone, reads its
pitch to know which line follows, and cuts the audio from the end of the tone to the next tone. If a line was
recorded twice, the later one wins. Inside each line's audio, takes are split on pauses of 0.45 s or more.
Writes OUT_DIR/line_<id>_take_<n>.wav (48 kHz mono) and OUT_DIR/takes.json.
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

SR = 48000


def load(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(float)


def find_cues(x, ids):
    """Tones: 0.4 s of one steady sine. Scan 50 ms windows for a dominant peak near a cue frequency."""
    win, hop = int(0.05 * SR), int(0.025 * SR)
    freqs = {500 + 40 * i: i for i in ids}
    hits = []
    w = np.hanning(win)
    for s in range(0, len(x) - win, hop):
        seg = x[s:s + win] * w
        spec = np.abs(np.fft.rfft(seg))
        k = int(np.argmax(spec[5:])) + 5
        f = k * SR / win
        tonal = spec[k] / (spec.sum() + 1e-9)
        if tonal > 0.08 and np.sqrt(np.mean(seg ** 2)) > 0.01:
            best = min(freqs, key=lambda c: abs(c - f))
            if abs(best - f) <= 15:
                hits.append((s, freqs[best]))
    cues = []  # merge runs of the same tone into one cue, keep runs of at least ~0.25 s
    for s, lid in hits:
        if cues and cues[-1][1] == lid and s - cues[-1][2] <= 2 * hop:
            cues[-1][2] = s + win
        else:
            cues.append([s, lid, s + win])
    return [(a, lid, b) for a, lid, b in cues if b - a >= int(0.25 * SR)]


def takes(seg):
    """Split on pauses: 20 ms frames under a threshold set from the segment's own loudness."""
    fr = int(0.02 * SR)
    n = len(seg) // fr
    if n == 0:
        return []
    rms = np.sqrt(np.mean(seg[:n * fr].reshape(n, fr) ** 2, axis=1))
    th = max(0.004, np.percentile(rms, 95) * 0.12)
    voiced = rms > th
    out, start, quiet = [], None, 0
    for k, v in enumerate(voiced):
        if v:
            if start is None:
                start = k
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet * 0.02 >= 0.45:
                out.append((start, k - quiet + 1))
                start, quiet = None, 0
    if start is not None:
        out.append((start, n))
    pad = int(0.08 * SR)
    return [(max(0, a * fr - pad), min(len(seg), b * fr + pad)) for a, b in out if (b - a) * 0.02 >= 0.15]


def write(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    src, lines_path, out = sys.argv[1:4]
    lines = {l["id"]: l for l in json.load(open(lines_path))}
    x = load(src)
    os.makedirs(out, exist_ok=True)
    cues = find_cues(x, lines)
    latest = {}
    for k, (a, lid, b) in enumerate(cues):
        end = cues[k + 1][0] if k + 1 < len(cues) else len(x)
        latest[lid] = x[b + int(0.05 * SR):end]
    report = []
    for lid in sorted(latest):
        for n, (a, b) in enumerate(takes(latest[lid]), 1):
            name = f"line_{lid:02d}_take_{n}.wav"
            write(os.path.join(out, name), latest[lid][a:b])
            report.append({"line": lid, "take": n, "file": name, "secs": round((b - a) / SR, 2),
                           "who": lines[lid]["who"], "text": lines[lid]["line"]})
    json.dump(report, open(os.path.join(out, "takes.json"), "w"), indent=1)
    missing = [i for i in lines if i not in latest]
    print(f"{len(cues)} cues, {len(latest)} lines, {len(report)} takes; missing lines: {missing or 'none'}")

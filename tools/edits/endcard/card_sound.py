"""Sound for the subscribe end card, built from real recorded effects (no synth dings).

    python card_sound.py SFX_DIR OUT.wav

SFX_DIR holds these vidIQ library effects as WAV files (search them with vidIQ's free sound effect search,
ask for audio URLs, download with curl -L and save each under the name on the left):
  cargo.wav    boom-cargo-container-tight-hit-3703       the body of every hit
  glass.wav    boom-glass-impact-heavy-01                the snap on top of every hit
  shutter.wav  whoosh-metal-shutter-wipe-slam-1159       metal rushing in, slamming on each finish and SUBSCRIBE
  stone.wav    boom-canyon-stone-tight-hit-3702          weight under the hits
  gate.wav     boom-heavy-gate-impact-0172               a little sub, for headphones and TVs
  crash.wav    fun-wide-metallic-crash-0180              SUBSCRIBE lands
  cheer.wav    reaction-high-cheer-team-3685             the crowd pays it off
Phone speakers play almost nothing below 200 Hz. v2 had 81% of its energy down there and sounded weak, so the
hits here are built from 200-2000 Hz sounds and the sub is only a garnish.
Timed to subscribe_card.py: pop at frame 1, thuds at 30/54/78, SUBSCRIBE lands at 90.
"""
import os
import subprocess
import sys
import wave

import numpy as np

SR, FPS, DUR = 48000, 30, 4.5
THUDS, SLAM = (30, 54, 78), 90
n = int(SR * DUR)
out = np.zeros(n)


def load(name):
    """Any WAV (16/24/32-bit, mono or stereo, any rate) to mono float at 48 kHz, via ffmpeg."""
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", os.path.join(sys.argv[1], name + ".wav"),
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(float)


def pitch(x, ratio):  # >1 higher and shorter, <1 lower and longer
    return np.interp(np.arange(0, len(x), ratio), np.arange(len(x)), x)


def add(x, frame, gain, offset_s=0.0):
    i = int(((frame - 1) / FPS + offset_s) * SR)
    j = min(n, i + len(x))
    if i < n:
        out[i:j] += gain * x[:j - i]


def hit(name, frame, gain, ratio=1.0):
    """Place a sound so its loudest moment, not its start, lands on the frame."""
    x = pitch(S[name], ratio)
    lead = int(np.abs(x).argmax())
    start = int((frame - 1) / FPS * SR) - lead
    x = x[max(0, -start):]
    add(x, 1, gain, max(0, start) / SR)


S = {k: load(k) for k in ("cargo", "glass", "shutter", "stone", "gate", "crash", "cheer")}
hit("glass", 3, 0.5, 1.3)                                         # the pop-in
hit("cargo", 3, 0.5, 1.3)
for i, t in enumerate(THUDS):                                     # three hits, each brighter and bigger
    k, g = 1.0 + 0.12 * i, 0.55 + 0.08 * i
    hit("cargo", t, g, k)
    hit("glass", t, 0.6 * g, k)
    hit("stone", t, 0.45 * g, k)
    hit("gate", t, 0.25)
    hit("shutter", t + 7, 0.55 * g, k)                            # the new finish slams on
hit("shutter", SLAM, 0.8, 0.9)                                    # SUBSCRIBE: whoosh in, slam, crowd
hit("cargo", SLAM, 1.1, 0.85)
hit("glass", SLAM, 0.7)
hit("crash", SLAM, 0.6)
hit("gate", SLAM, 0.35)
add(S["cheer"], SLAM + 3, 0.9)
out = np.tanh(1.4 * out / np.abs(out).max())                      # glue the layers, louder without clipping
fade = int(0.35 * SR)
out[-fade:] *= np.linspace(1, 0, fade)
out /= max(1e-9, np.abs(out).max()) / 0.89
pcm = (np.repeat(out[:, None], 2, axis=1) * 32767).astype(np.int16)
with wave.open(sys.argv[2], "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print(sys.argv[2])

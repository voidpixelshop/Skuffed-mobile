"""Sound for the subscribe end card, built from real recorded effects (no synth dings).

    python card_sound.py SFX_DIR OUT.wav

SFX_DIR holds these vidIQ library effects as 48 kHz WAV files (search them with vidIQ's free sound effect
search and save each under the name on the left):
  stomp_fall.wav    boom-giant-footsteps-pitch-fall-3878   the giant footstep on each thud
  stomp_punch.wav   boom-giant-footsteps-punch-3858        the pop-in, and the SUBSCRIBE slam
  deep_boom.wav     boom-deep-boom-with-granular-tail-1171 sub weight under each thud
  metal_impact.wav  boom-metal-impact-01                   the plaque landing (pitched per finish)
  plate_crash.wav   boom-long-plate-resonance-crash-1179   the diamond landing and the final slam
  rumble.wav        horror-cavern-bass-rumble-0916         ground rumble under the whole card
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


S = {k: load(k) for k in ("stomp_fall", "stomp_punch", "deep_boom", "metal_impact", "plate_crash", "rumble")}
rum = S["rumble"][:n] * np.minimum(1, np.arange(min(n, len(S["rumble"]))) / (0.4 * SR))
add(rum * np.linspace(1, 0.4, len(rum)), 1, 0.35)
add(pitch(S["stomp_punch"], 1.15), 1, 0.7)                       # the pop-in
landing = {30: (1.25, 0.55), 54: (0.85, 0.6), 78: (1.0, 0.5)}     # platinum bright, onyx heavy, diamond below
for i, t in enumerate(THUDS):
    add(pitch(S["stomp_fall"], 1.0 - 0.06 * i), t, 0.95)          # each footstep a little bigger
    add(pitch(S["deep_boom"], 0.8), t, 0.8)
    r, g = landing[t]
    add(pitch(S["metal_impact"], r), t + 7, g)
add(pitch(S["plate_crash"], 1.3), THUDS[-1] + 7, 0.3)             # the diamond rings out
add(S["stomp_punch"], SLAM, 0.9)                                  # SUBSCRIBE slams down
add(pitch(S["deep_boom"], 0.7), SLAM, 0.7)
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

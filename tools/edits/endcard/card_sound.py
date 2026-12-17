"""Sound for the subscribe end card: a whoosh in, three giant footsteps (each with the plaque's
landing clink), and a ding when SUBSCRIBE lands. Timed to subscribe_card.py's frames.

    python card_sound.py OUT.wav
"""
import sys
import wave

import numpy as np

SR, FPS, DUR = 48000, 30, 4.5
THUDS, DING = (30, 54, 78), 92
CLINK = {30: (2200, 0.10), 54: (3600, 0.16), 78: (1500, 0.06)}  # platinum bright, onyx short, diamond below
rng = np.random.default_rng(3)
n = int(SR * DUR)
out = np.zeros(n)
t = np.arange(n) / SR


def at(frame):
    return int((frame - 1) / FPS * SR)


def add(sig, start, gain=1.0):
    end = min(n, start + len(sig))
    out[start:end] += gain * sig[:end - start]


def lowpass(x, a):
    y = np.zeros_like(x)
    for i in range(1, len(x)):
        y[i] = y[i - 1] + a * (x[i] - y[i - 1])
    return y


# whoosh: rising band of noise over the pop-in
w = int(0.35 * SR)
env = np.sin(np.linspace(0, np.pi, w)) ** 2
add(lowpass(rng.standard_normal(w), 0.08) * env, 0, 0.35)

# footsteps: a pitch-dropping sub boom plus a short rumble, like something huge landing nearby
for f in THUDS:
    m = int(0.9 * SR)
    tt = np.arange(m) / SR
    boom = np.sin(2 * np.pi * (46 * tt - 9 * tt ** 2)) * np.exp(-tt * 5.5) * np.minimum(1, tt * 400)
    rumble = lowpass(rng.standard_normal(m), 0.02) * np.exp(-tt * 7) * 3
    add(boom + rumble, at(f), 0.95)
    # the plaque lands 7 frames later: a small clink, a different note for each new finish
    freq, length = CLINK[f]
    k = int(length * SR)
    tk = np.arange(k) / SR
    clink = (np.sin(2 * np.pi * freq * tk) + 0.5 * np.sin(2 * np.pi * freq * 2.7 * tk)) * np.exp(-tk * 40)
    add(clink, at(f + 7), 0.22)

# ding: a bell on G6 with inharmonic partials
m = int(1.4 * SR)
tt = np.arange(m) / SR
bell = sum(a * np.sin(2 * np.pi * 1568 * r * tt) * np.exp(-tt * d)
           for r, a, d in ((1, 1.0, 2.6), (2.0, 0.45, 4.0), (2.76, 0.3, 5.5), (5.4, 0.12, 9.0)))
add(bell * np.minimum(1, tt * 800), at(DING), 0.5)

out /= max(1e-9, np.abs(out).max()) / 0.89
pcm = (np.repeat(out[:, None], 2, axis=1) * 32767).astype(np.int16)
with wave.open(sys.argv[1], "wb") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print(sys.argv[1])

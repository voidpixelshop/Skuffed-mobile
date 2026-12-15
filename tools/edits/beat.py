"""Original backing beats, synthesized from scratch (numpy only, no samples).

make_beat() returns a stereo 48 kHz track: a short riser up to the drop, then a
trap/phonk-style loop (kick, 808, clap, hats, cowbell riff). Everything is
generated here, so the audio is free to post anywhere. Swap in a trending sound
in the TikTok / Shorts app if you'd rather ride one.
"""
import wave
import numpy as np

SR = 48000


def _env(n, rate):
    return np.exp(-np.arange(n) / SR * rate)


def _noise(n, rng, hp=1):
    x = rng.standard_normal(n + hp)
    for _ in range(hp):
        x = np.diff(x)
    return x / (np.abs(x).max() + 1e-9)


def kick(dur=0.45):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = 42 + 130 * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)


def bass808(freq, dur):
    n = int(SR * dur)
    t = np.arange(n) / SR
    f = freq * (1 + 0.5 * np.exp(-t * 40))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return np.tanh(2.6 * x) * np.exp(-t * 2.6) * np.minimum(1, (dur - t) * 40)


def clap(rng, dur=0.22):
    n = int(SR * dur)
    x = _noise(n, rng, 1)
    x = np.convolve(x, np.ones(6) / 6, "same")
    e = _env(n, 22)
    for d in (0.008, 0.017):  # the little flam that makes it a clap
        k = int(SR * d)
        e[k:] += 0.6 * _env(n - k, 30)
    return x * e


def hat(rng, dur=0.05, rate=75):
    n = int(SR * dur)
    return _noise(n, rng, 2) * _env(n, rate)


def cowbell(freq, dur=0.3):
    n = int(SR * dur)
    t = np.arange(n) / SR
    x = np.sign(np.sin(2 * np.pi * freq * t)) + 0.8 * np.sign(np.sin(2 * np.pi * freq * 1.48 * t))
    x = np.convolve(x, np.ones(5) / 5, "same")
    return x * np.exp(-t * 11)


def _put(buf, start, sound, gain=1.0):
    i = int(start * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sound))
    buf[i:j] += sound[: j - i] * gain


def make_beat(path, bpm=150, total=20.0, drop=3.0, root=49.0, seed=1, riff=(0, 3, 7, 3, 10, 7, 3, 5)):
    """Write a beat to `path`. The full loop starts exactly at `drop` seconds."""
    rng = np.random.default_rng(seed)
    n = int(SR * total)
    drums, bass, mel = np.zeros(n), np.zeros(n), np.zeros(n)
    step = 60 / bpm / 4  # one sixteenth
    bars = int((total - drop) / (step * 16)) + 1
    kick_a, kick_b = (0, 6, 10), (0, 3, 6, 10, 13)
    bass_notes = (0, 0, 3, -2)
    bell_steps = (0, 3, 6, 8, 11, 14)
    k = kick()
    for bar in range(bars):
        t0 = drop + bar * 16 * step
        note = root * 2 ** (bass_notes[bar % 4] / 12)
        for s in (kick_b if bar % 2 else kick_a):
            _put(drums, t0 + s * step, k, 1.0)
            _put(bass, t0 + s * step, bass808(note, step * 3.2), 0.8)
        for s in (4, 12):
            _put(drums, t0 + s * step, clap(rng), 0.75)
        for s in range(0, 16, 2):
            _put(drums, t0 + s * step, hat(rng), 0.22 + 0.1 * (s % 4 == 0))
        if bar % 2:  # hat roll into the next bar
            for r in range(8):
                _put(drums, t0 + (12 + r / 2) * step, hat(rng, 0.03, 110), 0.12 + 0.02 * r)
        for i, s in enumerate(bell_steps):
            semi = riff[(i + bar * 3) % len(riff)]
            _put(mel, t0 + s * step, cowbell(root * 8 * 2 ** (semi / 12)), 0.26)
    # riser into the drop, plus the riff played quietly under the hook
    if drop > 0.5:
        rl = min(drop, 2.0)
        m = int(SR * rl)
        t = np.arange(m) / SR
        rise = _noise(m, rng, 1) * (t / rl) ** 2.5 * 0.35
        rise += np.sin(2 * np.pi * np.cumsum(180 + 900 * (t / rl) ** 2) / SR) * (t / rl) ** 2 * 0.12
        _put(mel, drop - rl, rise)
        pre = int(drop / (step * 16) * 16)
        for s in range(pre):
            if s % 16 in bell_steps:
                semi = riff[(s // 2) % len(riff)]
                _put(mel, drop - (pre - s) * step, cowbell(root * 8 * 2 ** (semi / 12)), 0.1)
    mix = np.tanh(1.4 * (drums + bass + mel))
    mix /= np.abs(mix).max() + 1e-9
    fade = int(SR * 0.4)
    mix[-fade:] *= np.linspace(1, 0, fade)
    pcm = (mix * 0.85 * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.repeat(pcm, 2).tobytes())
    return 60 / bpm


def make_thuds(path, times, total):
    """A track of low thuds at the given times, for cuts in the compilations."""
    buf = np.zeros(int(SR * total))
    k = kick(0.6)
    for t in times:
        _put(buf, t, k, 0.9)
    pcm = (np.tanh(buf) * 0.8 * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.repeat(pcm, 2).tobytes())

"""Videos cut from the Skuffed Latest 3 and 4 sketches (the yt_* clips).

These clips already carry burned-in captions and a title, so dialogue shots stay
at full frame and get no extra captions.
"""
import os
import sys

import longform as lf
from beat import make_beat
from characters import BURGER, CARD, DIE, REX, make as character
from compilations import Reel, outro
from engine import OUT, build, text
from playbook import HOOK_TEXT_LEN, check, title

SLOW, BLEEP, MEDIA, DET = "yt_slow_friend", "yt_bleeped_commercial", "yt_media_day", "yt_worst_detective"


def short(name, hook, cuts, end="FULL SKETCH ON THE CHANNEL"):
    """One sketch boiled down to its best lines: (clip, start, length) cuts with a thud on each."""
    r = Reel()
    for clip, ss, dur in cuts:
        r.add(clip, ss, dur, counted=False)
    r.texts.append(text(r.t - 2.2, r.t, end, 300, 76, "0xFFD23F"))
    r.texts.append(text(r.t - 2.2, r.t, "@SKUFFEDFRAMES", 400, 60))
    return r.finish(name, hook, hook_y=300)


# One joke per Short, 8-15 s, starting on the first line and ending on the punchline so it loops.
# (name, clip, start, end, on-screen hook, title who, title what, reference)
JOKES = [
    ("rex_wrist", REX, 37.0, 47.3, "SELF DEFENSE 101", "Rex Kwon Do", "break the wrist, walk away", "Napoleon Dynamite"),
    ("rex_bad_boys", REX, 82.6, 96.0, "HIS SECRET WEAPON", "Rex Kwon Do", "would you kick a man in these?",
     "Napoleon Dynamite"),
    ("rex_volunteer", REX, 10.5, 21.6, "NEVER VOLUNTEER", "Rex Kwon Do", "bow to your sensei", "Napoleon Dynamite"),
    ("rex_starla", REX, 102.4, 114.4, "ONLY $300", "Rex Kwon Do", "do you think I'm a failure?",
     "Napoleon Dynamite"),
    ("slow_imbecile", SLOW, 22.2, 31.3, "HE HAD ONE JOB", "That one slow friend", "shoot me, you imbecile", None),
    ("slow_hot_water", SLOW, 42.5, 54.8, "NO BULLETS, BUT BETTER", "That one slow friend", "boiling hot water", None),
    ("det_shirt", DET, 6.0, 16.7, "CASE CLOSED", "The worst detective", "is that the shirt you're wearing?", None),
    ("det_confirm", DET, 26.7, 36.8, "ONE MORE THING", "The worst detective", "I just want to confirm", None),
    ("det_pants", DET, 78.1, 86.6, "THE EVIDENCE", "The worst detective", "look at the pants he's wearing", None),
    ("burger_math", BURGER, 36.7, 51.5, "$9 FOR ONE BURGER?", "Secret agents", "the boss does the math",
     "Key & Peele"),
]


def joke(name, clip, ss, end, hook):
    r = Reel()
    r.add(clip, ss, end - ss, counted=False, flash=False)
    r.texts.append(text(r.t - 1.2, r.t, "@SKUFFEDFRAMES", 430, 60))
    return r.finish(f"joke_{name}", (hook, ""), hook_y=420, hook_len=HOOK_TEXT_LEN, bar=False, music_gain=0.0)


def jokes():
    outs = []
    for name, clip, ss, end, hook, *_ in JOKES:
        out = joke(name, clip, ss, end, hook)
        for w in check(out, "short"):
            print("  playbook:", name, w)
        outs.append(out)
    return "\n".join(outs)


def detective():
    return short("l34_worst_detective_38s", ("THE WORST DETECTIVE", "CRACKS THE CASE"),
                 [(DET, 9.3, 7.3), (DET, 26.7, 10.1), (DET, 48.5, 5.1), (DET, 78.1, 8.5), (DET, 149.6, 8.9)])


def rex():
    return short("l34_rex_kwon_do_35s", ("REX KWON DO", "THE 35 SECOND COURSE"),
                 [(REX, 8.0, 2.2), (REX, 18.2, 3.1), (REX, 36.9, 10.5), (REX, 82.6, 13.3), (REX, 102.4, 6.2)])


def slow():
    return short("l34_slow_friend_28s", ("HE HAD ONE JOB", "POV: THAT ONE SLOW FRIEND"),
                 [(SLOW, 4.3, 6.6), (SLOW, 22.2, 8.8), (SLOW, 34.9, 3.0), (SLOW, 48.9, 5.7), (SLOW, 54.6, 4.3)])


def burger():
    return short("l34_burger_truck_22s", ("$9 FOR ONE BURGER?", "THE BOSS DOES THE MATH"),
                 [(BURGER, 30.2, 16.2), (BURGER, 51.4, 5.4)])


def compilation():
    r = Reel()
    r.add(CARD, 0, 9.9)
    r.add(BLEEP, 0, 8.0)
    r.add(DET, 9.3, 7.3)
    r.add(REX, 42.5, 4.9)
    r.add(SLOW, 22.2, 5.4)
    r.add(BURGER, 36.7, 6.3)
    r.add(DIE, 0, 6.3)
    r.add(REX, 90.3, 5.6)
    outro(r)
    return r.finish("l34_compilation_8_sketches", ("8 SKETCHES", "UNDER A MINUTE"), hook_y=300)


def longform():
    lf.chapter("COLD OPEN")
    lf.add(REX, 42.5, 3.4, "")
    lf.add(MEDIA, 0, 3.2, "", audio=False)
    lf.texts.append(text(3.4, 6.6, "SKUFFED FRAMES", 380, 150, "0xFFD23F", "Bangers", 10))
    lf.texts.append(text(3.4, 6.6, "THE SKETCH SHOW  VOL. 2", 560, 70))
    for title, clip, ss, dur in (("REX KWON DO", REX, 0, 118.9), ("THAT ONE SLOW FRIEND", SLOW, 0, 58.9),
                                 ("THE BURGER TRUCK", BURGER, 0, 56.8), ("PAST THE CENSORS", BLEEP, 0, 22.9),
                                 ("PICK A CARD", CARD, 0, 9.9), ("THE WORST DETECTIVE", DET, 0, 86.6),
                                 ("MEDIA DAY", MEDIA, 0, 15.3)):
        lf.chapter(title)
        lf.add(clip, ss, dur, "")
    t = lf.t()
    lf.texts.append(text(t - 3, t, "SUBSCRIBE  @SKUFFEDFRAMES", 420, 90, "0xFFD23F"))
    music = os.path.join(OUT, "_beat_long2.wav")
    make_beat(music, bpm=140, total=t, drop=0.0, root=49.0, seed=12)
    out = build("l34_longform_sketch_show_vol2_16x9", lf.shots, lf.texts, music=music, music_gain=0.45,
                only=lf.quiet, wide=True, bar=True, wide_kbps=520)
    with open(os.path.join(OUT, "l34_longform_chapters.txt"), "w") as f:
        for ts, title in lf.chapters:
            f.write(f"{int(ts // 60)}:{int(ts % 60):02d} {title.title()}\n")
    return out


TODO = {"jokes": jokes, "detective": detective, "rex": rex, "slow": slow, "burger": burger, "compilation": compilation,
        "rico": lambda: character("rico"), "longform": longform}

if __name__ == "__main__":
    for n in (sys.argv[1:] or TODO):
        print(TODO[n]())

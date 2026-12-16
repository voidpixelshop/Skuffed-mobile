"""Three funny compilations for Shorts / TikTok / Reels, each under a minute."""
import os
import sys

from beat import make_beat, make_thuds
from characters import DAD, DIE, COP, CLIFF, BED, DYLAN, FIX, GAVIN, STUNT, TIM, TRIO, TYRELL, WORDS
from engine import OUT, build, shot, text, total, words_to_caps

FLOAT, GREASE, HALL, OFFICE = ("6_looks_like_hes_floating_v2", "1_grease_shack_burger_to_the_face",
                               "1_hallway_dance_v3", "1_office_dance_v5")
STADIUM, SKATE = "4_rig_tools_stadium_action_scene", "4_rig_tools_skate_and_rifle_combo"
CAP_Y = 1210


def caps(clip, a, b, at, cut_from, group=3, size=92):
    """Captions for the words of `clip` spoken between a and b, placed on the timeline."""
    w = [x for x in WORDS[clip] if a <= x[0] < b]
    return words_to_caps(w, at - cut_from, CAP_Y, size, group, fix=FIX, until=at - cut_from + b)


class Reel:
    """Collects shots and texts while keeping track of the running time."""

    def __init__(self):
        self.shots, self.texts, self.cuts, self.items = [], [], [], 0

    @property
    def t(self):
        return total(self.shots)

    def add(self, clip, ss, dur, speak=None, counted=True, label=None, **kw):
        t0 = self.t
        self.cuts.append(t0)
        kw.setdefault("audio", True)
        kw.setdefault("flash", True)
        self.shots.append(shot(clip, ss, dur, **kw))
        if counted:
            self.items += 1
            self.texts.append(("count", t0, t0 + dur, self.items))
        if speak:
            self.texts += caps(clip, speak[0], min(speak[1], ss + dur), t0, ss)
        if label:
            self.texts.append(text(t0, t0 + dur, label, 420, 110, "0xFFD23F", "Bangers", 8))
        return t0

    def supercut(self, header):
        """Five characters, one line, each cut tighter than the last."""
        t0 = self.t
        for i, (name, clip, ss, dur, a, b) in enumerate((
                ("GAVIN", GAVIN, 0.9, 2.1, 0, 3.0), ("DYLAN", DYLAN, 0.0, 1.95, 0, 2.0),
                ("TIM", TIM, 0.0, 1.8, 0, 1.8), ("TYRELL", TYRELL, 4.1, 2.2, 4, 6.3),
                ("TYRELL'S DAD", DAD, 3.0, 3.3, 3, 6.3))):
            z = (1.0, 1.15, 1.3, 1.5, 1.8)[i]
            self.add(clip, ss, dur, speak=(a, b), counted=(i == 0), label=name, zoom=z, cx=.5, cy=.14)
        self.texts.append(text(t0, self.t, header, 250, 60))

    def finish(self, name, hook, music=None, hook_y=280, hook_len=2.4, bar=True, **kw):
        n = self.items
        texts = [text(0, hook_len, hook[0], hook_y, 112, "0xFFD23F")]
        if hook[1]:
            texts.append(text(0, hook_len, hook[1], hook_y + 135, 74))
        for it in self.texts:
            if isinstance(it, tuple):
                texts.append(text(it[1], it[2], f"{it[3]}/{n}", 130, 66, x=60))
            else:
                texts.append(it)
        if music is None:
            music = os.path.join(OUT, f"_thuds_{name}.wav")
            make_thuds(music, self.cuts[1:], self.t)
            kw.setdefault("music_gain", 0.7)
        return build(name, self.shots, texts, music=music, bar=bar, **kw)


def outro(r):
    t0 = r.add(TRIO, 0.0, 2.4, speak=(0, 2.4), counted=False)
    r.texts.append(text(t0, r.t, "FOLLOW FOR PART 2", 300, 96, "0xFFD23F"))
    r.texts.append(text(t0, r.t, "@SKUFFEDFRAMES", 430, 64))


def v1():
    r = Reel()
    r.add(DIE, 0, 6.3)
    r.add(COP, 0, 7.1)
    r.add(CLIFF, 0, 8.7, speak=(0, 8.7))
    r.add(FLOAT, 0, 6.5)
    r.supercut("EVERY SKUFFED CHARACTER, EVER")
    r.add(GREASE, 0, 5.3)
    r.add(HALL, 0, 4.2)
    outro(r)
    return r.finish("compilation_v1_try_not_to_laugh", ("TRY NOT TO LAUGH", "3D EDITION"))


def v2():
    r = Reel()
    r.supercut("WHY DO THEY ALL SAY THIS")
    r.add(FLOAT, 0, 6.5)
    r.add(DIE, 0, 6.3)
    r.add(BED, 0.3, 5.0)
    r.add(COP, 0, 7.1)
    r.add(CLIFF, 0, 2.4, speak=(0, 2.4))
    r.add(TIM, 8.7, 3.9, speak=(8.7, 12.6))
    r.add(GREASE, 0, 5.3)
    outro(r)
    return r.finish("compilation_v2_fyp_at_3am", ("YOUR FYP AT 3AM", "BUT IT'S ALL 3D"), hook_y=1365)


def v3():
    r = Reel()
    r.add(DIE, 1.5, 2.8)
    r.add(COP, 0, 4.1)
    r.add(FLOAT, 2.0, 3.0)
    r.add(STUNT, 5.0, 2.4, speed=2, zoom=1.5, cy=.42, audio=False)
    r.add(CLIFF, 0, 2.2, speak=(0, 2.2))
    r.add(TIM, 10.2, 2.2, audio=False)
    r.add(STADIUM, 6.0, 2.4, speed=2, zoom=1.4, cy=.35, audio=False)
    r.add(GREASE, 0, 3.4)
    r.add(BED, 4.0, 2.4)
    r.add(SKATE, 4.0, 2.4, speed=2, zoom=1.2, cy=.5, audio=False)
    r.add(DAD, 3.9, 2.4, speak=(3.9, 6.3), zoom=1.4, cy=.14)
    r.add(DIE, 4.0, 2.3)
    music = os.path.join(OUT, "_beat_v3.wav")
    make_beat(music, bpm=160, total=r.t, drop=0.0, root=46.2, seed=7)
    return r.finish("compilation_v3_unhinged_30s", ("30 SECONDS OF", "UNHINGED 3D ANIMATION"),
                    music=music, music_gain=0.3)


if __name__ == "__main__":
    todo = {"v1": v1, "v2": v2, "v3": v3}
    for n in (sys.argv[1:] or todo):
        print(todo[n]())

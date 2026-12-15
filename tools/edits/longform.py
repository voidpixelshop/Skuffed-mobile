"""Long-form 16:9 cut: every clip in chapters, vertical video over a blurred fill."""
import os

from beat import make_beat
from characters import BED, CLIFF, COP, DAD, DIE, DYLAN, FIX, GAVIN, STUNT, TIM, TRIO, TYRELL, WORDS
from compilations import FLOAT, GREASE, HALL, OFFICE, SKATE, STADIUM
from engine import OUT, build, shot, text, total, words_to_caps

shots, texts, chapters, quiet = [], [], [], []


def t():
    return total(shots)


def chapter(title):
    chapters.append((t(), title))


def add(clip, ss, dur, title, speak=False, **kw):
    t0 = t()
    kw.setdefault("audio", True)
    shots.append(shot(clip, ss, dur, flash=True, **kw))
    texts.append(text(t0, t0 + dur, chapters[-1][1], 110, 64, "0xFFD23F", x=70))
    texts.append(text(t0, t0 + dur, title, 200, 44, x=70))
    if speak:
        sp = kw.get("speed", 1)
        w = [x for x in WORDS[clip] if ss <= x[0] < ss + dur * sp]
        texts.extend(words_to_caps(w, t0 - ss, 900, 60, 4, fix=FIX, until=t0 + dur))
    if not kw["audio"]:
        quiet.append((t0, t0 + dur))


def main():
    chapter("COLD OPEN")
    add(DIE, 0, 6.3, "But did you die?")
    add(STADIUM, 0, 3.2, "", audio=False)
    texts.append(text(6.3, 9.5, "SKUFFED FRAMES", 380, 150, "0xFFD23F", "Bangers", 10))
    texts.append(text(6.3, 9.5, "THE 3D COMPILATION  VOL. 1", 560, 70))
    chapter("SKETCHES")
    add(COP, 0, 7.1, "What not to say when you get pulled over")
    add(FLOAT, 0, 6.5, "Looks like he's floating")
    add(CLIFF, 0, 11.2, "Rain on the cliff", speak=True)
    chapter("MEET THE CAST")
    add(GAVIN, 0.9, 26.4, "Gavin: chair and window", speak=True)
    add(DYLAN, 0, 22.6, "Dylan: rainy day", speak=True)
    add(TIM, 0, 26.2, "Tim: the knight", speak=True)
    add(TYRELL, 4.1, 22.2, "Tyrell: new track", speak=True)
    add(DAD, 3.0, 11.6, "Tyrell's dad: new hit single", speak=True)
    chapter("DANCE BREAK")
    add(BED, 0, 10.0, "Bedroom dance")
    add(HALL, 0, 8.0, "Hallway dance")
    add(OFFICE, 0, 10.0, "Office dance")
    add(TRIO, 2.4, 10.6, "Trio dance")
    chapter("STUNTS")
    add(STUNT, 2.0, 12.0, "Rig Tools stunt finale", speed=1.5, audio=False)
    add(STADIUM, 0, 13.0, "Stadium action scene", speed=1.5, audio=False)
    add(SKATE, 0, 8.0, "Skate + rifle combo", speed=2, audio=False)
    chapter("THE GAME")
    add(GREASE, 0, 25.0, "Grease Shack Rush")
    chapter("SEE YA")
    add(TRIO, 0, 2.4, "", speak=True)
    texts.append(text(t() - 2.4, t(), "SUBSCRIBE  @SKUFFEDFRAMES", 420, 90, "0xFFD23F"))
    music = os.path.join(OUT, "_beat_long.wav")
    make_beat(music, bpm=140, total=t(), drop=0.0, root=49.0, seed=11)
    out = build("longform_compilation_vol1_16x9", shots, texts, music=music, music_gain=0.45, only=quiet,
                wide=True, bar=True)
    with open(os.path.join(OUT, "longform_chapters.txt"), "w") as f:
        for ts, title in chapters:
            f.write(f"{int(ts // 60)}:{int(ts % 60):02d} {title.title()}\n")
    print(out, f"{t():.1f}s")


if __name__ == "__main__":
    main()

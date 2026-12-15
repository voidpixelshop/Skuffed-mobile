"""Character edits: a spoken hook, a name slam on the drop, then cuts on the beat."""
import json
import os
import sys

from beat import make_beat
from engine import OUT, build, shot, text, total, words_to_caps

WORDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "words.json")))
FIX = {"Terrell.": "Tyrell.", "scuffed": "Skuffed", "Scuff": "Skuffed", "scuff": "Skuff"}
PATTERN = (2, 1, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2)  # shot lengths in beats

GAVIN, DYLAN, TIM = "1_gavin_chair_and_window_v4", "1_dylan_rainy_day_take_1", "1_tim_the_knight_take_1"
TYRELL, DAD = "1_tyrell_new_track_take_1", "1_tyrells_dad_new_hit_single_take_1"
TRIO, BED, DIE, COP = "1_trio_dance_v3", "1_bedroom_dance_v1", "1_but_did_you_die_v1", "2_pulled_over_v1"
FACE, STUNT, CLIFF = "4_face_capture_gavin", "2_rig_tools_stunt_finale_v7", "1_rain_cliff_v1"
REX, BURGER, CARD = "yt_rex_kwon_do", "yt_burger_truck", "yt_pick_a_card"

# name: colour, bpm, bass root (Hz), hook (clip, start, length, first word, last word),
# name-card shot, then the pool: (clip, start, zoom, centre x, centre y, speed)
# A hook with first word == last word gets no captions (the clip has its own burned in).
# The yt_ clips are zoomed 1.6x with centre y .33, which crops their captions and title away.
CAST = {
    "gavin": dict(
        label="GAVIN", color="0x35E0C8", bpm=150, root=49.0, hook=(GAVIN, 0.9, 2.2, 0, 7),
        card=(GAVIN, 7.0, 1.5, 0.45, 0.18),
        pool=[(TRIO, 3.0, 1.25, .5, .25, 1), (GAVIN, 7.6, 1.7, .45, .18, 1), (FACE, 2.0, 1.0, .5, .5, 1),
              (TRIO, 6.5, 1.0, .5, .3, 1), (GAVIN, 9.3, 1.9, .5, .12, 1), (STUNT, 5.0, 1.6, .5, .42, 1),
              (TRIO, 9.0, 1.5, .5, .2, 2), (GAVIN, 18.0, 1.2, .5, .3, .5), (FACE, 5.5, 1.15, .5, .4, 1),
              (TRIO, 11.5, 1.0, .5, .3, 1), (STUNT, 8.5, 1.6, .5, .42, 1), (GAVIN, 25.6, 1.3, .5, .25, 1)]),
    "dylan": dict(
        label="DYLAN", color="0xFFD23F", bpm=140, root=55.0, hook=(DYLAN, 0.0, 2.1, 0, 7),
        card=(DYLAN, 5.0, 1.6, 0.5, 0.15),
        pool=[(DIE, 3.0, 1.3, .5, .4, 1), (DYLAN, 3.2, 1.5, .5, .25, 1), (COP, 4.3, 1.3, .5, .45, 1),
              (DYLAN, 13.5, 1.0, .5, .3, 1), (CLIFF, 4.4, 1.6, .95, .95, 1), (DIE, 3.6, 1.4, .5, .2, 1),
              (DYLAN, 9.3, 1.8, .5, .12, 1), (COP, 5.4, 1.3, .5, .4, .5), (TRIO, 6.0, 2.0, .05, .3, 1),
              (DYLAN, 18.0, 1.2, .5, .3, 1), (DIE, 3.2, 1.7, .5, .15, 1), (DYLAN, 21.0, 1.3, .5, .25, 1)]),
    "tim": dict(
        label="TIM", color="0xFF5A4E", bpm=160, root=46.2, hook=(TIM, 0.0, 1.9, 0, 6),
        card=(TIM, 3.4, 1.6, 0.5, 0.12),
        pool=[(TIM, 4.6, 1.3, .5, .15, 1), (TIM, 9.0, 1.9, .5, .1, 1), (TIM, 10.6, 1.0, .5, .3, 1),
              (TIM, 11.4, 1.0, .5, .4, .5), (TIM, 6.2, 1.6, .5, .12, 1), (TIM, 11.0, 1.4, .5, .5, 1),
              (TIM, 12.0, 1.0, .5, .3, 2), (TIM, 13.4, 1.5, .5, .15, 1), (TIM, 16.5, 1.0, .5, .3, 1),
              (TIM, 19.5, 1.5, .5, .2, 1), (TIM, 23.2, 1.7, .5, .15, 1), (TIM, 24.6, 1.2, .5, .25, 1)]),
    "tyrell": dict(
        label="TYRELL", color="0xB388FF", bpm=145, root=51.9, hook=(TYRELL, 4.1, 3.9, 0, 11),
        card=(TYRELL, 9.0, 1.7, 0.5, 0.12),
        pool=[(BED, 2.0, 1.0, .5, .3, 1), (COP, 1.2, 1.9, .5, .2, 1), (BED, 5.0, 1.4, .5, .15, 1),
              (TYRELL, 11.0, 1.6, .5, .15, 1), (BED, 8.0, 1.0, .5, .3, 2), (TRIO, 6.0, 2.0, .95, .3, 1),
              (TYRELL, 16.0, 1.0, .5, .3, 1), (BED, 11.0, 1.3, .5, .2, 1), (COP, 2.5, 2.0, .5, .2, 1),
              (TYRELL, 20.0, 1.3, .5, .25, 1), (BED, 12.5, 1.0, .5, .3, 1), (TYRELL, 24.0, 1.4, .5, .2, 1)]),
    "tyrells_dad": dict(
        label="TYRELL'S DAD", color="0xFF9F1C", bpm=130, root=41.2, hook=(DAD, 3.0, 3.3, 0, 9),
        card=(DAD, 7.6, 1.6, 0.5, 0.12),
        pool=[(DAD, 0.4, 1.0, .5, .3, 1), (DAD, 1.6, 1.7, .5, .55, 1), (DAD, 6.6, 1.5, .5, .12, 1),
              (DAD, 8.2, 2.0, .5, .6, 1), (DAD, 9.6, 1.2, .5, .25, 1), (DAD, 11.0, 1.8, .5, .1, 1),
              (DAD, 12.0, 1.0, .5, .3, .5), (DAD, 13.3, 1.4, .5, .15, 1), (DAD, 15.0, 1.0, .5, .3, 1),
              (DAD, 16.4, 1.9, .5, .55, 1), (DAD, 17.4, 1.3, .5, .2, 1), (DAD, 14.2, 1.6, .5, .15, 1)]),
    "rico": dict(
        label="RICO", color="0xFF3D7F", bpm=150, root=43.7, hook=(BURGER, 48.4, 2.3, 0, 0),
        card=(REX, 72.2, 1.6, 0.5, 0.33),
        pool=[(REX, 43.0, 1.6, .75, .33, 1), (BURGER, 2.2, 1.6, .5, .33, 1), (CARD, 6.6, 1.6, .5, .33, 1),
              (REX, 60.3, 1.6, .7, .33, 1), (BURGER, 46.2, 1.7, .5, .33, 1), (REX, 82.2, 1.6, .5, .33, 1),
              (CARD, 8.0, 1.6, .5, .33, 1), (REX, 68.5, 1.6, .5, .33, 1), (BURGER, 12.2, 1.6, .5, .33, 1),
              (REX, 90.5, 1.6, .5, .33, .5), (BURGER, 38.6, 1.7, .5, .33, 1), (REX, 88.2, 1.6, .5, .33, 1)]),
}


def make(name):
    c = CAST[name]
    hclip, hss, hdur, w0, w1 = c["hook"]
    beat = 60 / c["bpm"]
    shots = [shot(hclip, hss, hdur, zoom=1.0, z1=1.18, cx=.5, cy=.2, audio=True)]
    cc, cs, cz, ccx, ccy = c["card"]
    shots.append(shot(cc, cs, 2 * beat, zoom=cz, z1=cz * 1.25, cx=ccx, cy=ccy, speed=0.5, flash=True, glitch=True))
    for i, (clip, ss, z, cx, cy, sp) in enumerate(c["pool"]):
        n = PATTERN[i % len(PATTERN)]
        shots.append(shot(clip, ss, n * beat, zoom=z, z1=z * (1.12 if n > 1 else 1.05), cx=cx, cy=cy,
                          speed=sp, flash=(n > 1)))
    last = c["pool"][-1]
    shots.append(shot(last[0], last[1] + PATTERN[-1] * beat, 4 * beat, zoom=last[2], z1=last[2] * 1.3,
                      cx=last[3], cy=last[4], speed=0.5, flash=True))
    dur = total(shots)
    music = os.path.join(OUT, f"_beat_{name}.wav")
    make_beat(music, bpm=c["bpm"], total=dur, drop=hdur, root=c["root"], seed=len(name))
    texts = [text(0, hdur, "POV: YOU WALKED IN ON", 230, 64), text(0, hdur, c["label"], 310, 96, c["color"])]
    if w1 > w0:
        texts += words_to_caps(WORDS[hclip][w0:w1], -hss, 1180, 104, 3, fix=FIX, until=hdur)
    size = 330 if len(c["label"]) < 8 else 170
    texts.append(text(hdur, hdur + 2 * beat, c["label"], 800, size, c["color"], "Bangers", 12))
    texts.append(text(hdur + 2 * beat, dur - 4 * beat, c["label"], 190, 84, c["color"], "Bangers", 6))
    texts.append(text(dur - 4 * beat, dur, "@SKUFFEDFRAMES", 1380, 70))
    return build(f"edit_{name}", shots, texts, music=music, music_gain=0.85, duck=[(0, hdur - 0.15)],
                 extra_vf=["vignette=PI/7"])


if __name__ == "__main__":
    for n in (sys.argv[1:] or CAST):
        print(make(n))

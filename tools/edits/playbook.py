"""What the Skuffed Frames analytics say works, as numbers the edit scripts follow.

From YouTube Studio, 17 Sep - 15 Dec 2026 (top 60 videos, 123k views):
- 99.6% of views are Shorts and 92% come from the Shorts feed; long-form had 546 views.
- 10-16 s Shorts average 2,986 views, about 2.5x any other length, and are watched 106% (replays).
- 60 s+ sketches get 10x the shares per view, but half the reach of the 10-16 s cuts.
- The channel's best subscriber converter (12 subs, 7 shares) is the cast itself doing a trend:
  "Shoulder dance with my characters".
- Retention: long sketches lose 25-35% of viewers in the first 10% of the video, then hold;
  the 13 s top Short holds until 70% and then loses a third over its last 4 s.
"""
import json
import subprocess

# The owner's standard (16 Dec 2026 review): what passes and what was dropped. See PLAYBOOK.md.
STANDARD = {
    "approved": ["1_paycheck_v1", "1_spn_serious_show_v1", "l34_compilation_8_sketches"],
    "make": ["scene_remake", "numbered_compilation"],
    "dropped_formats": ["recut_of_posted_sketch", "character_beat_edit", "sketch_highlight", "longform_compilation"],
    "title_card": "caps title at the top, optional one-line relatable subtitle, captions at the bottom",
}

SHORT_MIN, SHORT_MAX = 8.0, 15.0     # sweet spot for reach
FULL_SKETCH_MAX = 120.0              # full sketches are the "share" piece, keep them under 2 min
HOOK_TEXT_LEN = 1.5                  # on-screen hook, seconds; the first line of dialogue is the real hook
FIRST_WORD_BY = 0.6                  # a cut should start speaking (or moving) by this time
TAIL_AFTER_PUNCH = 0.5               # end this soon after the punchline so it loops, no end card
MAX_COMPILATION = 35.0               # compilations past this lost reach on this channel


def title(who, what, ref=None):
    """Title shape the analytics favour: a name people search, what happens, the format tag.

    'Rex Kwon Do: break the wrist, walk away (Napoleon Dynamite in 3D) #Shorts'
    """
    tag = f"({ref} in 3D)" if ref else "(3D animated)"
    return f"{who}: {what} {tag} #Shorts"


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def check(path, kind="short"):
    """Warnings for a rendered video against the playbook; an empty list means it passes."""
    d, warn = probe(path), []
    if kind == "short" and not SHORT_MIN <= d <= SHORT_MAX:
        warn.append(f"{d:.1f}s: single-joke Shorts do best at {SHORT_MIN:.0f}-{SHORT_MAX:.0f}s")
    if kind == "compilation" and d > MAX_COMPILATION:
        warn.append(f"{d:.1f}s: compilations over {MAX_COMPILATION:.0f}s lost reach")
    if kind == "sketch" and d > FULL_SKETCH_MAX:
        warn.append(f"{d:.1f}s: full sketches past {FULL_SKETCH_MAX:.0f}s lose most viewers before the end")
    return warn

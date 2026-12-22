# Skuffed video edits

Scripts that cut the Skuffed Latest clips into character edits, funny compilations
and a long-form 16:9 video. They need `ffmpeg`, Python 3 and `numpy`; nothing is
re-rendered in Blender.

| File | What it makes |
| --- | --- |
| `characters.py` | One beat-synced edit per character: spoken hook, name slam on the drop, cuts on the beat |
| `compilations.py` | Three compilations under a minute (`v1`, `v2`, `v3`) with a counter and progress bar |
| `longform.py` | The 16:9 chapter cut, vertical clips over a blurred fill, plus `longform_chapters.txt` |
| `versus.py` | 3D vs original split screen (needs the original clip as a file) |
| `beat.py` | The backing beats, synthesized from scratch so they are free to post |
| `engine.py` | Shared ffmpeg plumbing: shots, captions, music mix |
| `words.json` | Word timings for the spoken clips, used for captions |

## Run it

Put the source clips in `clips/` (same file names as on the Skuffed Latest pages) and
`Anton.ttf` and `Bangers.ttf` (Google Fonts, OFL) in `fonts/`, then:

```bash
python3 characters.py            # or: python3 characters.py gavin tim
python3 compilations.py          # or: python3 compilations.py v1
python3 longform.py              # SKUFFED_FULL=1 keeps it at 1080p
python3 versus.py original.mp4 ours.mp4 out.mp4 "WHICH ONE'S BETTER?"
```

Videos land in `out/`. `SKUFFED_CLIPS`, `SKUFFED_FONTS` and `SKUFFED_OUT` point the
scripts at other folders.

## Adding a clip or a character

- A new clip with speech needs its word timings in `words.json` for captions.
- Clips with a "Frame 123" counter in the corner go in `FRAME_COUNTER` in `engine.py`.
- A character is one entry in `CAST` in `characters.py`: the hook line, a name-card shot
  and a pool of twelve moments (clip, start, zoom, centre x, centre y, speed).

## Skuffed Latest 3 and 4

`latest34.py` cuts the sketches that came from the YouTube uploads (the `yt_*` clips: Rex Kwon Do,
Pick a card, Bleeped commercial, Worst detective, Burger truck, Slow friend, Media day).
These already have captions and a title burned in, so dialogue shots stay at full frame.

    python3 latest34.py                  # everything
    python3 latest34.py rex detective    # one or more of: detective rex slow burger compilation rico longform

## Playbook

`PLAYBOOK.md` sums up what the channel analytics say works; `playbook.py` holds the same rules as
numbers. `python3 latest34.py jokes` cuts one-joke Shorts (8–15 s, no end card) and checks each one
against the playbook.

## Review deck

`review/index.html` is the swipe page ("Skuffed review" artifact). Every finished video goes in it as a
small preview (H.264, up to 720 px wide; phones freeze on HEVC, `v/<id>.mp4` + `.jpg`) listed in `queue.json`. Swipes are saved to the
page's database as `verdicts/<id>` = `{verdict: approve | reject | remake, note, at}`; reviewed videos
drop out of the deck. Approved videos get scheduled with `schedule.py`; remakes come back into the
deck with a new id, or the same id and a higher `"rev"` number in `queue.json`. Read the live page and queue
before replacing them: more than one session updates this deck.

## Subscribe end card (not wired into the Shorts yet)

`endcard/subscribe_card.py` builds a 4.5 s Blender end card (bronze, platinum, onyx, diamond play
button that hops on three footstep thuds, then SUBSCRIBE slams in). `endcard/card_sound.py`
makes its sound, `endcard/make_card.sh` joins frames and sound, and `endcard/append_card.sh` puts it
after a Short. Needs Blender, or `pip install bpy` (5.3, Python 3.13).

## Posting desk

`posts/index.html` is the "Skuffed posts" page. Videos approved in Skuffed review are added to its
database as `posts/<id>` (title, description, tags, TikTok caption, time in US Central, AI label,
platforms, status). The owner edits, ticks and presses Schedule, which sets `status: submitted`.
Claude checks only when asked, schedules each submitted post through vidIQ, and writes back
`status: scheduled` (or `failed` with a note) and the video link. `held` with a note and no time parks a
video under "Set aside", off the calendar. `posts/seed.py` drafted the first batch. `posts/seed3.py`
is the latest example.

Before adding drafts or scheduling anything, run
`python3 desk_sync.py QUEUE.json VERDICTS.jsonl POSTS.jsonl OPS.json` on fresh exports. It reads YouTube's
public feed and lists what is already live but not marked posted, what was approved but never reached the
desk, and which remakes are owed, so nothing is uploaded twice.

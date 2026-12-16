# Skuffed Frames playbook

## The official standard (set by the channel owner, 16 Dec 2026)

From the swipe review of 27 finished videos, these 3 were approved and are the bar every new video is held to:

| Video | What makes it the standard |
|---|---|
| Completely Correct Paycheck (7 s) | A fresh 3D remake of a movie-scene meme with the cast. Caps title card at the top plus one small relatable line ("me every 2 weeks"). Captions at the bottom. Cuts between two faces and a close-up prop (the pay statement). |
| A Serious Show (47 s) | A fresh 3D remake of a Supernatural scene. Caps title card at the top, captions at the bottom, played straight. |
| Compilation 4: 8 sketches under a minute (56 s) | Eight different sketches as a numbered countdown (1/8 ... 8/8), yellow two-line hook, progress bar, "follow for part 2" outro. |

**Make:** new scene remakes in that look, and numbered compilations that mix different sketches.

**Don't make (all 24 were dropped):** single-joke clips cut from sketches already on the channel,
beat-synced character edits, the older compilations, sketch highlights and long-form compilations.

The owner's call overrides the analytics below where they disagree: the analytics favoured 10–16 s
re-cuts, but freshness of the scene comes first. Length is secondary (7 s to 56 s all passed).

Title shape for remakes: `Name | Skuffed 3D Skits [3D animated version of Source] #Shorts`.

---

# What the analytics say

Source: YouTube Studio through vidIQ, 17 Sep – 15 Dec 2026, top 60 videos (123k of 143k views).
`playbook.py` holds the same rules as numbers, and `playbook.check()` flags a render that breaks them.

## What works

| Signal | Number |
|---|---|
| Views that are Shorts | 99.6% (long-form: 546 views in 90 days) |
| Views from the Shorts feed | 92% (search 4%, channel page 2%) |
| 10–16 s Shorts | 2,986 views on average, watched 106% (replays) |
| 0–10 s | 2,054 views, but the fewest subs per view |
| 16–60 s | about 1,230 views, watched 54–61% |
| 60 s+ full sketches | 1,586 views, but **10x the shares per view** (the coworker sketch: 23 shares) |
| Best subscriber converter | "Shoulder dance with my characters": 12 subs, 7 shares, the cast doing a trend |
| Subscribers per 1,000 views | 0.7 overall — the channel's weakest number |

Retention curves:
- Mike on a plane (13 s, top Short): holds until 70%, then loses a third over the last 4 s. End on the punchline.
- The coworker (118 s) and the guard (180 s): lose 25–35% in the first 10%, then hold. Open on the funniest line, not the setup.

## What to make, in order (superseded by the standard above)

1. **One joke, one Short, 8–15 s.** Start on the first line, end within half a second of the punchline,
   no end card, so it loops. (`latest34.py jokes`)
2. **The cast doing a trend.** It is the format that turns viewers into subscribers. Name the characters on screen.
3. **The full sketch, under 2 minutes**, as the "share" piece. One per sketch, posted after its joke cuts.
4. **Compilations under 35 s**, or not at all. Longer ones lost reach.
5. **Long-form: pause** until Shorts send viewers to the channel page. One per month at most.

## Titles

`Who: what happens (Reference in 3D) #Shorts` — for example
`Rex Kwon Do: break the wrist, walk away (Napoleon Dynamite in 3D) #Shorts`.
Names people search (Rex Kwon Do, IShowSpeed, Shaggy) are what bring the 4% search traffic. `playbook.title()` builds this.

## Not measured yet

Swipe-away rate per Short needs the vidIQ browser extension signed in to YouTube Studio.
It is the best test of which openings work; pull it once a month and compare.

## When to post (US Central)

From vidIQ on 16 Dec 2026: subscriber activity by hour, views by day, and the upload times of the last 50 videos.

- **Post every day.** With no uploads from 5 Nov to 7 Dec, views fell from about 3,000 a day to about 25.
- **Two a day at most, at least 4 hours apart.** Of five Shorts posted 15 minutes apart on 15 Dec, two got 2 and 12 views.
- **About an hour before the day's subscriber peak.** Activity peaks every afternoon around 3–5 pm,
  highest on Saturday (3–6 pm) and Tuesday (3–9 pm). Put the strongest video of the week on Saturday at 3 pm.
- Upload hour and weekday on their own barely changed results (medians 1,100–1,500 views in every slot),
  so a missed slot matters less than a missed day.

`python3 schedule.py` prints the two best slots for each weekday; `schedule.plan()` lays a list of videos onto them.

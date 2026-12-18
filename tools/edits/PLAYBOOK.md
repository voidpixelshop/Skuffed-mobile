# Skuffed Frames playbook

## The banger formula (research of 18 Dec 2026)

Our ceiling so far is about 1K views a video, with 4 exceptions: Mike with a gun on a plane (16.8K), Shaggy's
shoulder dance (10.5K), Speed waking you up (8.2K) and the cast's shoulder dance (6.9K). All four were trends or
memes with faces people already know. vidIQ outlier research (YouTube Shorts, TikTok and Instagram Reels, last
30-90 days) shows what takes 3D animation to 100K-40M:

| Format | Proof (views, times the creator's usual) | How we do it |
|---|---|---|
| **Relatable POV, 3D** | "Me trying to look cool getting off the bus" 1.4M (891x, 383 followers); T-Rex vs chicken "me playing with my sibling" 3.2M (725x); "if someone waves at the person behind you" 40M (811x); "POV: sitting by a stranger on a plane" 5.6M (538x) | One everyday moment everyone has lived, written as on-screen text in the first frame, acted by the cast with one exaggerated physical payoff. 7-20 s, loops. |
| **3D next to the original** | "NOT Zack D. Films vs original" 63K (15x); Speed and Kai Cenat recreation 59K (12x) | Split screen: the viral clip on top, our 3D remake below, matched beat for beat. The skill is the hook. |
| **Trending audio acted out** | "Bro's barber is a wizard" 110K (6.4x); cat ordering a hamburger 2.2M | A sound that is trending this week, lip-synced and acted by the cast. Post it on TikTok with the sound added in the app. |
| **Ranked compilations** | "Top 3 animation clips, the last one is too funny" 2.9M (11x) | "Top 3 ___" with a countdown; the best one last. Built from our own approved videos. |
| **Skit remakes (what we make now)** | ~1K each | Keep 1-2 a week, but only scenes whose premise is relatable, retitled as a POV ("me every 2 weeks"), not by the source's name. |

**The common thread:** a relatable line on screen at 0.0 s, a sound people know, one clear payoff, and a loop.
Paycheck already does this ("me every 2 weeks"), which is likely why it stood out.

### Rules for every video
1. **Hook at 0.0 s:** on-screen text that names a situation the viewer has been in ("POV:", "me when", "how it feels
   when"). No title cards, no logo, no slow push-in on an empty room.
2. **Payoff by 70%:** the retention curve of our top Short drops after 70% of its length; end within 0.5 s of the punchline.
3. **One location, one joke, 7-20 s** for the relatable and trend formats; skits up to 60 s.
4. **Known faces win:** the cast plus a recognisable character (streamer, cartoon, meme face) beats the cast alone.
5. **Loop it:** the last frame should cut cleanly back into the first.
6. **No glitches:** every video goes through `finish.py` (master + quality check); anything that fails is not posted.
7. **Lighting:** `blender/skuffed_look.py`. A rim light on every character, depth of field on the speaker,
   AgX colour, bloom; Eevee for every shot, Cycles for the 1-3 close-ups (GTX 1070 Ti).
8. **Titles:** the hook first, brand after: `POV: you sit next to Mike on a plane ✈️ #shorts`. The source goes in the
   description, not the title.
9. **AI:** anything made with AI (voices, music, faces, motion) gets the AI label on both platforms.

## The owner's standard (16 Dec 2026)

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

## First slate of banger concepts (pick, then render in Blender with skuffed_look.py)

| # | Hook text at 0.0 s | Who / where | Payoff | Length | Format |
|---|---|---|---|---|---|
| 1 | POV: the guy next to you on the plane | Mike, plane cabin | He reclines into you, then unwraps a whole rotisserie chicken | 12 s | Relatable POV, sequel to our 16.8K hit |
| 2 | Me trying to look cool walking past my crush | Gavin, school hallway | Slips on the wet-floor sign, slides out of frame, slides back in posing | 8 s loop | Relatable POV |
| 3 | When mom says "we have food at home" | Tyrell + Tyrell's dad, kitchen | Dad proudly serves one hot dog cut into 12 slices | 10 s | Relatable POV |
| 4 | When the teacher says "pick a partner" | Tim, classroom | Everyone pairs in 0.5 s; Tim pairs with the class skeleton | 10 s | Relatable POV |
| 5 | Me hearing my own voice in a recording | Tyrell, studio | Slow horror zoom, he throws the headphones | 7 s loop | Relatable POV + known sound |
| 6 | "I'll be quick" at the gym | Dylan, Rico, gym | Cut to night, Dylan still on his phone on the bench | 9 s | Relatable POV |
| 7 | 3D vs original: Mike with a gun on a plane | split screen | Our remake matched beat for beat | 14 s | 3D next to the original |
| 8 | Top 3 Skuffed moments, the last one is too funny | compilation | Mike on a plane last | 30 s | Ranked compilation |

## The buffer (set 18 Dec 2026): 3 weeks of posts while the bangers are made

23 approved videos cover one post a day, every day, from Dec 17 to Jan 8. Nothing new has to be finished
for the channel to keep posting until then.

| Dates | What posts | State |
|---|---|---|
| Dec 17-19 | Meeting Her Parents, Paycheck, A Serious Show | Scheduled on YouTube |
| Dec 20-24 | Eat A Horse, Security Never Smiles, Dog Bag, Compilation 4, Marjorie | Sent; vidIQ uploads 3 a day (free plan) |
| Dec 25 - Jan 8 | 15 skit remakes, one a day, strongest on Saturdays | Drafts in Skuffed posts: check, tick, Schedule |
| **Jan 9 onward** | **The first bangers** (banger formula, Skuffed look, `finish.py`) | To make now |

### Production plan for the buffer weeks
- **Week 1 (Dec 18-24):** pick 3-4 concepts from the slate; build each set once and light it with
  `skuffed_look.light_rig`; animate blocking; test-render every shot at preview quality.
- **Week 2 (Dec 25-31):** final animation and polish (hands, eyes, contact with the floor, no clipping);
  final renders (Eevee, Cycles only for close-ups); sound design with real effects.
- **Week 3 (Jan 1-8):** edit, `finish.py` on each, swipe in Skuffed review, schedule from Jan 9.
  Put the first banger on Saturday Jan 9 at 3 pm CT, the best slot of the week.
- After the first 3 bangers post, pull their analytics (retention curve and swiped-away rate) before
  making the next batch.

Remakes swiped "up" in review (Standing Up School, My Tongue Wiggles) are not in the buffer: they wait
for their fixes.

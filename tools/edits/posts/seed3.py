"""Desk drafts for videos approved in Skuffed review from 17 to 20 Dec 2026 that never reached Skuffed posts."""
import json
END = "\n\nAnimated in 3D by Skuffed Frames. {credit}\nNew 3D skit every day: subscribe so you don't miss one.\n\n#3danimation #skit #funny #shorts"
BASE = ["skuffed frames", "skuffed 3d skits", "3d animation", "animated skit", "funny animation", "funny shorts"]
NOTE = "AI label pre-set to Yes like your others; switch it if this one used no AI."
P = [  # id, name, dur, when (CT), title, hook, credit, tags, AI label, preview file?
 ("bts_one_handed_smash_v1", "Behind the scenes: One Handed Smash", 13, "2026-12-23T07:00",
  "How I turned my own acting into a 3D skit | Skuffed 3D Skits #Shorts",
  "My two takes on top, the 3D version underneath. 🎮", "Behind the scenes of One Handed Smash.",
  ["behind the scenes", "motion tracking", "how its made", "3d animation process", "one handed smash"], None, True),
 ("1_the_sister_v2", "She Was On Vacation", 27, "2027-01-09T15:00",
  "\"What about your sister?\" She was on vacation 💀 | Skuffed 3D Skits #Shorts",
  "He should not have brought up her sister. 💀", "3D animated version of a scene from The Break-Up, sound from the original.",
  ["the break up", "what about your sister", "family fight", "movie scene remake"], True, False),
 ("1_deepest_fear_v2", "My Deepest Fear", 13, "2027-01-10T08:00",
  "My deepest fear 😨 wait for the flashback | Skuffed 3D Skits #Shorts",
  "Part 1 of 3. What's yours? 😨", "3D animated version of an improv comedy show, sound from the original.",
  ["deepest fear", "improv comedy", "crowd work", "stand up comedy"], True, True),
 ("1_i_fear_nothing_v1", "I Fear Nothing", 20, "2027-01-11T14:00",
  "I fear nothing 😤 (we had no budget) | Skuffed 3D Skits #Shorts",
  "Part 2 of 3. No apes. No budget. 🦍", "3D animated version of an improv comedy show, sound from the original.",
  ["i fear nothing", "improv comedy", "no budget", "monkey suit", "stand up comedy"], True, True),
 ("1_animal_number_three_v1", "Animal Number Three", 15, "2027-01-12T15:00",
  "Animal number three is under the cloth 🕷️ | Skuffed 3D Skits #Shorts",
  "Part 3 of 3. Eww eww eww. 🕷️", "3D animated version of an improv comedy show, sound from the original.",
  ["giant spider", "arachnophobia", "improv comedy", "spider reaction"], True, True),
 ("repost_coworker_v1", "The Coworker With A Questionable Name", 24, "2027-01-13T15:00",
  "The coworker with a questionable name 💀 | Skuffed 3D Skits #Shorts",
  "Would you say it out loud? 💀", "3D animated version of a workplace sketch, sound from the original.",
  ["questionable name", "coworker", "office sketch", "workplace comedy", "work memes"], True, True),
 ("1_say_that_again_v1", "Say That Again", 58, "2027-01-14T13:00",
  "\"You can say that again\" but he actually does 🍺 | Skuffed 3D Skits #Shorts",
  "He said it again. And again. 🍺", "3D animated version of a scene from They Came Together, sound from the original.",
  ["you can say that again", "they came together", "bartender", "bar scene", "movie scene remake"], True, False),
 ("repost_pause_button_v1", "POV: You Found The Pause Button", 24, "2027-01-15T14:00",
  "POV: you found the pause button ⏸️ | Skuffed 3D Skits #Shorts",
  "What would you do first? ⏸️", "3D animated version of a scene from Click (2006), sound from the original.",
  ["pause button", "click movie", "adam sandler", "pov", "work memes"], True, True),
 ("1_brundon_v1", "It's Brundon", 115, "2027-01-16T15:00",
  "It's Brundon. 🔦 | Night at the Museum in 3D | Skuffed 3D Skits #Shorts",
  "Not Brandon. Brundon. 🔦", "3D animated version of a scene from Night at the Museum, sound from the original.",
  ["its brundon", "night at the museum", "museum guard", "movie scene remake"], True, False),
 ("1_the_ugly_section_v1", "The Ugly Section", 209, "2027-01-17T08:00",
  "They sat us in the ugly section | Curb Your Enthusiasm in 3D | Skuffed 3D Skits #Shorts",
  "Now I have proof. 🍽️", "3D animated version of a scene from Curb Your Enthusiasm, sound from the original.",
  ["the ugly section", "curb your enthusiasm", "larry david", "restaurant", "tv scene remake"], True, False),
 ("1_do_you_have_powers_v1", "Do You Have Powers?", 10, "2027-01-18T14:00",
  "My nose bled at lunch: \"do you have powers?\" 🩸 | Skuffed 3D Skits #Shorts",
  "No. No I do not. 🩸", "3D animated version of a TV show meme, sound from the original.",
  ["do you have powers", "nosebleed", "lunch table", "tv show meme"], True, False),
]
ops = []
for i, (vid, name, dur, when, title, hook, credit, tags, ai, preview) in enumerate(P):
    assert len(title) <= 100, title
    ops.append({"op": "set", "path": f"posts/{vid}", "data": {
        "name": name, "file": f"v/{vid}.mp4" if preview else "", "poster": "" if vid == "1_do_you_have_powers_v1" else f"v/{vid}.jpg",
        "dur": dur, "order": 40 + i, "when": when, "tz": "America/Chicago",
        "yt": {"title": title, "desc": hook + END.format(credit=credit), "tags": tags + BASE}, "tt": {"caption": ""},
        "ai": ai, "platforms": {"youtube": True, "tiktok": False}, "selected": False, "status": "draft",
        "statusNote": NOTE if ai else "Choose the AI label for this one before posting.", "link": ""}})
if __name__ == "__main__":
    json.dump(ops, open("seed3.json", "w"), ensure_ascii=False)
    print(json.dumps(ops, ensure_ascii=False))

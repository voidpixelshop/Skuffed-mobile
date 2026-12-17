import json
END = "\n\nAnimated in Blender by Skuffed Frames. {credit}\nSubscribe for a new 3D skit every day."
BASE = ["skuffed frames", "skuffed 3d skits", "3d animation", "blender animation", "animated skit", "funny animation", "funny shorts"]
P = [
 ("1_best_guys_v1", "Meeting Her Parents", 33, "2026-12-17T13:00",
  "Meeting Her Parents: the worst possible answer | Skuffed 3D Skits #Shorts",
  "He had one question to get right. 😬 Would you have said it?", "3D animated version of a movie scene meme, sound from the original.",
  ["meeting her parents", "meeting the parents", "awkward dinner", "movie scene meme", "worst answer"],
  "He had ONE question to get right 😬 #meetingtheparents #awkward #3danimation #skit #fyp"),
 ("1_paycheck_v1", "Completely Correct Paycheck", 7, "2026-12-18T14:00",
  "There's something wrong with my check | Completely Correct Paycheck #Shorts",
  "Me every 2 weeks. 💸 Net pay $1,284.62 and somehow it's never enough.", "3D animated version of a movie scene meme, sound from the original.",
  ["paycheck meme", "payday", "something wrong with my check", "relatable memes", "work memes"],
  "Me every 2 weeks 💸 #paycheck #payday #relatable #3danimation #fyp"),
 ("1_spn_serious_show_v1", "A Serious Show", 47, "2026-12-19T15:00",
  "A Serious Show | Supernatural remade in 3D | Skuffed 3D Skits #Shorts",
  "It's a serious show. 😐 We remade a scene from Supernatural in 3D.", "3D animated version of Supernatural, sound from the original.",
  ["supernatural", "spn", "supernatural funny", "tv show parody"],
  "It's a serious show 😐 #supernatural #spn #3danimation #fyp"),
 ("1_eat_a_horse_v1", "So Hungry I Could Eat A Horse", 7, "2026-12-20T08:00",
  "So hungry I could eat a horse 🐴 | Skuffed 3D Skits #Shorts",
  "Never say it out loud. 🐴", "3D animated version of a short horse meme, sound from the original.",
  ["eat a horse", "so hungry i could eat a horse", "horse meme", "hungry meme"],
  "Never say it out loud 🐴 #horse #hungry #meme #3danimation #fyp"),
 ("1_security_never_smiles_v1", "Security Never Smiles", 46, "2026-12-21T14:00",
  "Security never smiles... until the autotune mic | Skuffed 3D Skits #Shorts",
  "Two guards, one autotune mic. 🎤 Security never smiles.", "3D animated version of a stand-up crowd work clip, sound from the original.",
  ["security never smiles", "stand up comedy", "crowd work", "autotune", "security guard"],
  "Two guards, one autotune mic 🎤 #standup #crowdwork #security #3danimation #fyp"),
 ("1_dog_bag_v1", "Give Me The Dog Bag", 83, "2026-12-22T15:00",
  "Give me the dog bag | two suitors, a fake cop, one bag | Skuffed 3D Skits #Shorts",
  "Two suitors, a fake cop and one bag. 👜 Who's walking out with it?", "3D animated version of a comedy skit, sound from the original.",
  ["give me the dog bag", "comedy skit", "fake cop", "skit"],
  "Two suitors, a fake cop, one bag 👜 #skit #comedy #3danimation #fyp"),
 ("l34_compilation_8_sketches", "Compilation 4: 8 sketches", 56, "2026-12-23T15:00",
  "8 sketches in under a minute: which one got you? | Skuffed 3D Skits #Shorts",
  "Pick a card, the store ad that got past the censors, the worst detective, Rex Kwon Do, that one slow friend, the burger truck and more. Which one got you? 👇",
  "Sound from the original clips; full credits are on each original Short.",
  ["sketch comedy", "compilation", "rex kwon do", "napoleon dynamite", "key and peele", "worst detective", "try not to laugh"],
  "8 sketches in under a minute. Which one got you? #3danimation #sketchcomedy #funny #fyp"),
 ("1_marjorie_v2", "My Friend Is An Evil Genius", 139, "2026-12-24T13:00",
  "My friend is an evil genius: the Marjorie plan | Skuffed 3D Skits #Shorts",
  "He had a plan for Marjorie. It's genius. It's evil. 🧠", "3D animated version of a comedy skit, sound from the original.",
  ["evil genius", "marjorie", "comedy skit", "friend plan"],
  "He had a plan for Marjorie 🧠 #evilgenius #skit #comedy #3danimation #fyp"),
]
docs = []
for i, (vid, name, dur, when, title, hook, credit, tags, tt) in enumerate(P):
    docs.append({"op": "set", "path": f"posts/{vid}", "data": {
        "name": name, "file": f"v/{vid}.mp4", "poster": f"v/{vid}.jpg", "dur": dur, "order": i, "when": when, "tz": "America/Chicago",
        "yt": {"title": title, "desc": hook + END.format(credit=credit) + "\n\n#3danimation #skit #funny #shorts", "tags": tags + BASE},
        "tt": {"caption": tt}, "ai": None, "platforms": {"youtube": True, "tiktok": False},
        "selected": False, "status": "draft", "statusNote": "", "link": ""}})
docs.append({"op": "set", "path": "config/main", "data": {"tiktokConnected": False, "youtubeConnected": True, "channel": "@skuffedframes"}})
json.dump(docs, open("seed.json", "w"), indent=1)
for d in docs[:-1]:
    t = d["data"]["yt"]["title"]; print(len(t), t, len(", ".join(d["data"]["yt"]["tags"])))

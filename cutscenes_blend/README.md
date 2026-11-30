# Cutscene starter files (Map 1)

One `.blend` per cutscene panel. They are rough starting points for you to edit.

| File | Line | On screen |
|---|---|---|
| intro_01 | "Vale Dynamics HQ. 2:14 AM..." (caption) | Night exterior of the HQ tower, camera tilts up |
| intro_02 | MAYA: "Rook, lockdown just hit every floor..." | Maya sitting at her desk, talking, red lockdown light |
| intro_03 | ROOK: "They clocked out hours ago." | Over Rook's shoulder at the CCTV wall |
| intro_04 | MAYA: "Get to the Security Hub..." (voice only) | Close-up of the bloodied employee badge |
| intro_05 | "MAP 1: THE CORPORATE OFFICE" | Title text |
| outro_01 | "PROJECT LAZARUS. PHASE 3..." (caption) | Push in on the terminal screen |
| outro_02 | VALE: "Death is only a gap in productivity..." | Vale's video log, angry gesture, REC overlay |
| outro_03 | MAYA: "This isn't a leak, Rook..." (voice only) | City skyline through an office window |
| outro_04 | ROOK: "Next stop, the garage." | Rook walking down the stairwell to B1 |

**What's in each file**
- The speaking character, from `art/characters/*.glb`, with a Mixamo clip baked onto the rig.
- Lip-sync keyframes on the `viseme_*` shape keys, timed to the line at 15 letters/s from 0.3 s, plus blinks.
- A simple set made of boxes, lights, and a camera with a slow move.
- Each file's own notes, in the Text Editor under **SHOT NOTES**.

**Getting a cutscene into the game**
1. Render the animation with Ctrl+F12. It writes `renders/<id>.mp4` next to the .blend, at 1280×720 and 24 fps.
2. Copy that file to `public/assets/cutscenes/<id>.mp4`.
3. The game then plays the video instead of the drawn panel.

The game still draws the speaker's name and caption over the bottom quarter, so keep faces in the top three quarters of the frame. If the video has its own audio, or there is a voice file at `public/assets/voice/<id>.mp3`, the panel waits for it to finish.

**Rebuilding from scratch**

This overwrites your edits, so copy any file you've changed first.

```
blender -b --factory-startup --python tools/blender/build_cutscenes.py -- cutscenes_blend [intro_02 ...]
```

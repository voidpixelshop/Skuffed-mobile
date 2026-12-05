# Elevator sequence draft: shot and game handoff

## Locked story decisions
- First preview ends after the cave reveal and Rook says “I'm fucking ready!” The following section is an on-rails first-person shooter.
- If Priya was rescued, she rides with Rook. At the left/right split they separate; when the camera turns back, she needs help. Without her the incoming zombies are closer.
- Rook: “Thank goodness for that SWAT pack.” Maya: “Rook, that was the last one. That elevator goes down to the lower levels. Be careful! There is no telling what is down there.” Rook: “I'm fucking ready!”
- A zombie appears as the elevator opens, is shot, and falls in a bloody impact. Rook enters through blood with wet footsteps. Glass-wall descent reveals the zombie-filled cave; camera moves from behind Rook into first-person and he fits the scatter attachment to the machine gun.
- First-person section: 12-zombie hallway; cave overlook and left/right choice; reverse view and Priya-dependent rescue/closer wave; health and a spare gun for Priya; survivor roadblock; three-source waves (left, right, above) including crawling entries; broken terminal and hard-drive extraction with wires and sparks.

## Asset inventory and constraints
- Garage uses free_car_sedan.glb, free_car_suv.glb, free_car_sports.glb and free_car_police.glb in four repeated variants. Existing editable door scenes are in cutscenes_blend/garage_cars. For each: headlights, brake/tail lights, turn signals; police adds independent red/blue lightbar. Existing sprite pipeline currently renders one garage angle; do not confuse the many unrelated Hybrid Engine vehicles with assets already used by this game.
- Rook and Priya source models are art/characters/Rook.glb and Priya.glb. Garage machinegun rig source and animation samples exist under cutscenes_blend/garage_sprite_*.blend. The M26 scatter source is art/props/scatter/m26-mass.glb (CC BY, source documented in public/assets/SOURCES.md).
- Existing Hybrid Engine audio includes gun_mg.mp3, gore.mp3 and hit_flesh.mp3. Audition before accepting; no actual squelch recording has been identified yet.
- Draft dialogue uses the previously selected Christopher voice for Rook and Ava for Maya. Keep generated timings beside voice files for later lip sync; a playblast is a draft, not final animation.
- Blender Eevee is a GPU renderer; a headless session is possible but is not a CPU render. Preserve the user’s CPU-only constraint with Cycles CPU for stills/playblast frames; ask before switching to GPU rendering. Animated light bakes require discrete states/frames; baked static lighting alone cannot follow a moving siren.
- The existing game is Phaser/Vite and has no first-person 3D renderer. A seamless interactive handoff requires a new WebGL rendering scene, state and asset loading, phone performance checks, and an explicit camera match. It is not achieved by playing a video then restarting at a different camera.

## Review checkpoints
1. Validate a low-resolution CPU preview and framing with Rook, door and zombie at key frames; check the two survivor states independently.
2. Verify gun-to-hand alignment, zombie impact and gore placement, audible voice/sound timing, cave reveal and final camera pose in a phone-playable MP4.
3. Build and test the first-person vertical slice, keeping the end pose/camera continuous; add the encounter waves and Priya branch before extending to the hard drive.
4. Test car light states at a few frames and angles before committing to full vehicle batches. Keep isolated output and avoid altering existing scenes.

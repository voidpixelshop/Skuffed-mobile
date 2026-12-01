# Where these assets came from (copied from hybrid_engine on Jonah's PC, 2026-11-29)

| Slot | Source file (hybrid_engine/assets/sounds) |
|---|---|
| pistol / scatter | gun_pistol / gun_shotgun |
| hit_1, hit_2 | hit_flesh, hit_flesh2 |
| die / brute_die | z_death / z_death_slow |
| hurt_1-3 | grunt_hurt_1-3 |
| footstep_1-4 | step_carpet_1-4 |
| groan_1-2 | z_groan, z_groan2 |
| pickup / weapon_pickup / powerup / keycard | points / shotgun_pump / magic_heal / kenney_rpg_metalclick |
| door / radio / page / hack_loop | door_open / radio_click / page_turn / tv_static_loop |
| win / revive / ui / reward | kenney_ui_confirmation_001 / magic_heal / ui_click / buy |
| ambience | (none - the neon hum was too much, removed 2026-11-29) |
| music_cutscene / music_calm / music_combat / music_boss | Jonah's tracks from Downloads: CUTSCENE MUSIC.mov / NOCOMBAT.mp4 / COMBAT.mp4 / BOSSFIGHT.mov (audio only, 128k mp3 via lamejs) |
| music_win | arcade_win |

Licences: see hybrid_engine/assets/docs/credits.txt (Kenney CC0, Pixabay Content License, Skuffed's own music).
NOTE: credits.txt says some of the earliest zombie-mode sounds (z_*, gun_*, grunt_*) are "still being traced to their makers".
Check those before an app-store release with ads.

sprites/player.png: Jonah's Avaturn avatar (characters/me.glb), Mixamo "rifle aiming idle" frame 10, tommygun model,
rendered with tools/blender/pose_avaturn_rifle.py -> centre_on_head.py -> render_topdown.py (Blender 5.2, EEVEE, 512 px).

## 2026-11-29 update: short zombie sounds + walk cycle
The original groans (14-18 s), hit_flesh (18 s) and z_death (8 s) kept playing after a zombie died. They are now cut into short takes
(fade in 0.02 s / out 0.25 s): groan_1-3 = z_groan 0-2.8 / 3.7-6.0 / 7.9-10.7 s, groan_4-5 = z_groan2 0-2.5 / 5-7.5 s,
die_1-3 = z_death 1.23-2.55 / 0.34-0.96 / 5.63-7.23 s, hit_1 = hit_flesh 0-0.7 s, brute_die = z_death_slow 0-2.4 s.
sprites/player_walk_01-08.png: shooter/walking.glb on me.glb with the tommygun, leg swing x1.9 (thighs) / x1.3 (shins) so steps
show from above; tools/blender/render_walk_frames.py, ortho 1.497, which matches player.png's scale (render_topdown.py picks its own zoom; its printed 2.469 was not the real one).

## Zombies, Priya, pickups, surfaces (2026-11-29)
All from hybrid_engine/assets (no downloads).
sprites/zombie/<type>_<look>_<walk|die>_NN.png: tools/blender/render_zombie_frames.py at ortho 2.4, 384 px.
  walker_1 = characters/zombies/normal.glb, walker_2 = crawler.glb (both animations/zombie/walk.glb, 8 frames),
  runner_1 = goofy.glb + zombie/run.glb (6), brute_1 = police.glb + zombie/walk.glb (8, drawn 1.3x);
  every look dies with zombie/death.glb (6 frames, `hold` so it falls away from where it stood).
sprites/priya_idle_01-04 = characters/blue.glb + idles/nervously_look_around.glb, priya_walk_01-08 = locomotion/running.glb,
  ortho 1.497 (player scale).
pickups/scatter.png = weapons/shotgun.glb side view, tools/blender/render_prop.py.
textures/*.jpg = hd/*_color.jpg scaled to 512: floor_main carpet (greyed), floor_north metal_plate, floor_east kitchen_tiles,
  floor_west garage_floor, wall plaster_painted, desk wood_floor, table laminate, counter marble, pillar concrete_wall.

## Faces, 8-way strafe, armed follower (2026-11-30)
portraits/rook|maya|vale|priya.png = Jonah's new Avaturn models (Downloads/Rook.glb, Maya.glb, MrVale.glb, Priya.glb),
  front head-and-shoulders, tools/blender/render_portrait.py (256 px). Shown in the talking-face box (radio barks + cutscene captions).
sprites/player_move_<fwd|fwd_r|right|back_r|back|back_l|left|fwd_l>_01-08.png = me.glb + tommygun on the Mixamo
  "Rifle 8-Way Locomotion Pack" (Downloads zip) 'walk *' clips, converted with hybrid_engine/tools/convert_animations.py
  (raw pack FBX retarget bent the body), render_walk_frames.py ortho 1.497; STRIDE=0 sideways / 0.5 diagonals / 1 fwd+back.
sprites/priya_idle_01-04, priya_walk_01-08 re-rendered from Priya.glb (same clips as before);
  priya_armed_idle_01-02 (shooter/rifle_aiming_idle) and priya_armed_<dir>_01-06 (same 8 walk clips) with the tommygun.
pickups/sidearm.png = weapons/tommygun.glb side view (render_prop.py).

## New zombies (2026-11-30)
sprites/zombie/<walker_1-6|runner_1-3|brute_1-3>_<walk|die>_NN.png = Jonah's Avaturn zombies (Downloads/zombiegrowlface.glb, 2, 3, 4),
  mixed head / outfit / growl-face per look (list in tools/blender/render_zombie_set.sh), blood + opaque eyes + head tipped back,
  tools/blender/render_zombie_variant.py, ortho 2.4, 384 px. Body clips as before: hybrid_engine zombie/walk.glb (8), run.glb (6), death.glb (6, hold).

## Rook player model + turned follower (2026-11-30)
sprites/player.png, player_walk_01-08, player_move_<dir>_01-08 re-rendered from Jonah's Rook.glb (was me.glb) with the same clips
  and tommygun: tools/blender/render_player_set.sh.
sprites/zombie/boss_1_walk_01-06 / die_01-06 = Priya.glb as a zombie (render_zombie_variant.py, face zombiegrowlface3, zombie/run + death).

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

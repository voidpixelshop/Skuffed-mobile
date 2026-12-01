#!/bin/sh
# Renders every player sprite for one Avaturn character (standing aim, forward walk, 8-way strafe set).
#   sh tools/blender/render_player_set.sh <character.glb> <folder with the converted Rifle 8-Way walk_*.glb clips>
# Clips: Mixamo "Rifle 8-Way Locomotion Pack" walk *.fbx converted with hybrid_engine/tools/convert_animations.py
# (the raw pack FBX bends the body). Run from the project folder.
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
C="$1"; L="$2"; H=../hybrid_engine/assets; O=public/assets/sprites; R="tools/blender/render_walk_frames.py"
run() { "$B" -b --factory-startup --python $R -- "$C" "$1" $H/weapons/tommygun.glb $O $2 1.497 $3 >/dev/null 2>&1 && echo "[player] $3 ok" || echo "[player] $3 FAILED"; }
run $H/animations/shooter/rifle_aiming_idle.glb 1 player_stand_ && cp $O/player_stand_01.png $O/player.png && rm $O/player_stand_01.png
run $H/animations/shooter/walking.glb 8 player_walk_
for p in fwd:walk_forward:1 fwd_r:walk_forward_right:0.5 right:walk_right:0 back_r:walk_backward_right:0.5 \
         back:walk_backward:1 back_l:walk_backward_left:0.5 left:walk_left:0 fwd_l:walk_forward_left:0.5; do
  d=${p%%:*}; rest=${p#*:}; clip=${rest%%:*}; s=${rest#*:}
  STRIDE=$s run "$L/$clip.glb" 8 player_move_${d}_
done

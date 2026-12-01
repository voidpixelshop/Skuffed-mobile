#!/bin/sh
# Renders every Map 1 zombie look from the 4 zombiegrowlface Avaturn models in art/zombies/
# (head model / outfit model / face-animation model / blood seed). Run from the project folder.
#   sh tools/blender/render_zombie_set.sh [look ...]     e.g. walker_3 brute_1 (default: all)
#   ONLY=die sh ...   re-renders just the death falls
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"
Z=art/zombies/zombiegrowlface; AN=../hybrid_engine/assets/animations/zombie; O=public/assets/sprites/zombie
LOOKS="walker_1:1:3:2:1 walker_2:2:4:1:2 walker_3:3:1:4:3 walker_4:4:2:3:4 walker_5:1:1:1:5 walker_6:3:3:3:6
runner_1:2:2:2:7 runner_2:4:1:2:8 runner_3:1:4:3:9 brute_1:4:4:4:10 brute_2:2:3:1:11 brute_3:3:2:2:12"
m() { [ "$1" = 1 ] && echo "$Z.glb" || echo "$Z$1.glb"; }
for L in $LOOKS; do
  IFS=: read id h o f s <<E
$L
E
  [ $# -gt 0 ] && ! echo " $* " | grep -q " $id " && continue
  case $id in runner*) clip=run.glb; n=6;; *) clip=walk.glb; n=8;; esac
  common="head=$(m $h) outfit=$(m $o) face=$(m $f) seed=$s"
  { [ "$ONLY" = die ] || "$B" -b --factory-startup --python tools/blender/render_zombie_variant.py -- $common clip=$AN/$clip out=$O/${id}_walk_ n=$n >/dev/null 2>&1; } &&
  "$B" -b --factory-startup --python tools/blender/render_zombie_variant.py -- $common clip=$AN/death.glb out=$O/${id}_die_ n=6 hold=1 facefrom=3 >/dev/null 2>&1 &&
  echo "[zset] $id ok" || echo "[zset] $id FAILED"
done

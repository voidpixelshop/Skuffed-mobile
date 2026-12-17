#!/bin/sh
# Join rendered end-card frames with its sound:  make_card.sh FRAMES_DIR SOUND.wav OUT.mp4
set -e
ffmpeg -nostdin -v error -y -framerate 30 -i "$1/f%04d.png" -i "$2" \
  -vf "scale=1080:1920:flags=lanczos,format=yuv420p" -c:v libx264 -crf 18 -preset slow \
  -c:a aac -b:a 192k -shortest -movflags +faststart "$3"
echo "$3"

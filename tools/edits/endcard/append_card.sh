#!/bin/sh
# Put the subscribe end card after a Short:  append_card.sh SHORT.mp4 CARD.mp4 OUT.mp4
# Both are scaled to 1080x1920 at 30 fps; the Short's last 0.15 s dips to black into the card.
set -e
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1")
ffmpeg -nostdin -v error -y -i "$1" -i "$2" -filter_complex "\
[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30,setsar=1,\
fade=t=out:st=$(echo "$D - 0.15" | bc):d=0.15[a];\
[1:v]scale=1080:1920,fps=30,setsar=1[b];\
[0:a]aresample=48000,aformat=channel_layouts=stereo[x];[1:a]aresample=48000,aformat=channel_layouts=stereo[y];\
[a][x][b][y]concat=n=2:v=1:a=1[v][au]" -map "[v]" -map "[au]" \
  -c:v libx264 -crf 20 -preset medium -c:a aac -b:a 192k -movflags +faststart "$3"
echo "$3"

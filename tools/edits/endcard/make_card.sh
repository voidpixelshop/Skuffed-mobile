#!/bin/sh
# Join rendered end-card frames with its sound and crisp 2D text:  make_card.sh FRAMES_DIR SOUND.wav FONTS_DIR OUT.mp4
# Text is drawn here, not in 3D, so it stays sharp from every camera angle: the tier name at the top of each
# shot, then SUBSCRIBE slamming in at 3.0 s (lands big, settles in 0.2 s, with a short shake) and @skuffedframes.
set -e
F="$3"
T0=0.97; T1=1.77; T2=2.57; S=2.97
tier() { echo "drawtext=fontfile=$F/Anton.ttf:text=$1:fontsize=74:fontcolor=white@0.92:borderw=5:bordercolor=black@0.7:x=(w-text_w)/2:y=230:enable='between(t,$2,$3)'"; }
SUB="drawtext=fontfile=$F/Bangers.ttf:text=SUBSCRIBE:fontcolor=0xFFD23F:borderw=12:bordercolor=black:fontsize='if(lt(t,$S),10,170+150*max(0,1-(t-$S)*5))':x='(w-text_w)/2+if(lt(t-$S,0.12),10*sin(t*90),0)':y='1380-text_h/2':enable='gte(t,$S)'"
HANDLE="drawtext=fontfile=$F/Anton.ttf:text=@skuffedframes:fontsize=64:fontcolor=white:borderw=5:bordercolor=black:x=(w-text_w)/2:y=1530:enable='gte(t,$S+0.15)'"
ffmpeg -nostdin -v error -y -framerate 30 -i "$1/f%04d.png" -i "$2" \
  -vf "scale=1080:1920:flags=lanczos,$(tier BRONZE 0.2 $T0),$(tier PLATINUM $T0 $T1),$(tier ONYX $T1 $T2),$(tier DIAMOND $T2 4.5),$SUB,$HANDLE,format=yuv420p" \
  -c:v libx264 -crf 16 -preset slow -maxrate 16M -bufsize 32M -c:a aac -b:a 256k -shortest -movflags +faststart "$4"
echo "$4"

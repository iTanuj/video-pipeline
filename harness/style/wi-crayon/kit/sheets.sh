#!/bin/sh
# Rebuild the kit's sheets for the user: catalog.jpg (every expression, a mid-pose of every move, Stub's moods),
# catalog_world.jpg (every setting variant and every prop) and moves_preview.mp4 (each move once, labelled).
#   sh harness/style/wi-crayon/kit/sheets.sh          (LIB = the Lemo-Opuscar clone, default ~/lemo-opuscar)
# Read-only use of the library (its still/video renderer, three.js, playwright); nothing is written into it.
set -e
KIT=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
[ -f "$LIB/core/render/still.mjs" ] || { echo "set LIB to the Lemo-Opuscar folder"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
names() { python3 -c "import json,sys; c=json.load(open('$KIT/catalog.json')); d=c$1; print('\n'.join(k for k in d if k!='_'))"; }
mkdir -p "$TMP/raw" "$TMP/c"
i=0; for n in $(names "['expressions']"); do echo "expr:$n e$(printf %02d $i)"; i=$((i+1)); done > "$TMP/jobs"
i=0; for n in $(names "['moves']"); do echo "move:$n m$(printf %02d $i)"; i=$((i+1)); done >> "$TMP/jobs"
i=0; for n in $(names "['sidekick']['moods']"); do echo "mood:$n s$(printf %02d $i)"; i=$((i+1)); done >> "$TMP/jobs"
i=0; for s in $(names "['settings']"); do [ "$s" = paper ] && continue; for v in $(names "['settings']['$s']['variants']"); do echo "set:$s:$v w$(printf %02d $i)"; i=$((i+1)); done; done >> "$TMP/jobs"
i=0; for n in $(names "['props']"); do echo "prop:$n p$(printf %02d $i)"; i=$((i+1)); done >> "$TMP/jobs"
export LIB KIT TMP
xargs -P 4 -L 1 sh -c 'cd "$LIB" && node core/render/still.mjs "$KIT" 0 --size 1080x1920 --q "mode=sheet&item=$0" --out "$TMP/raw" --prefix "$1_" >/dev/null' < "$TMP/jobs"
# crop to cells: square cells for faces, moves, moods and props; whole frames for the settings
for f in "$TMP"/raw/*_0.jpg; do b=$(basename "$f" _0.jpg)
  case $b in
    w*) ffmpeg -v error -y -i "$f" -vf "scale=270:480" -q:v 3 "$TMP/c/$b.jpg" ;;
    m*) ffmpeg -v error -y -i "$f" -vf "crop=1080:1080:0:150,scale=270:270" -q:v 3 "$TMP/c/$b.jpg" ;;
    *)  ffmpeg -v error -y -i "$f" -vf "crop=1080:1080:0:170,scale=270:270" -q:v 3 "$TMP/c/$b.jpg" ;;
  esac
done
grid() {   # $1 prefix, $2 columns, $3 cell w, $4 cell h, $5 out: pads the last row with blank paper
  n=$(ls "$TMP"/c/$1*.jpg | wc -l | tr -d ' '); rows=$(( (n + $2 - 1) / $2 )); k=0
  for f in "$TMP"/c/$1*.jpg; do cp "$f" "$TMP/g_$(printf %03d $k).jpg"; k=$((k+1)); done
  while [ $k -lt $(( rows * $2 )) ]; do ffmpeg -v error -y -f lavfi -i "color=c=0xf4efe3:s=$3x$4" -frames:v 1 "$TMP/g_$(printf %03d $k).jpg"; k=$((k+1)); done
  ffmpeg -v error -y -framerate 1 -i "$TMP/g_%03d.jpg" -vf "tile=$2x$rows" -frames:v 1 -q:v 3 "$5"; rm -f "$TMP"/g_*.jpg
}
grid e 7 270 270 "$TMP/ge.jpg"; grid m 5 270 270 "$TMP/gm.jpg"; grid s 6 270 270 "$TMP/gs.jpg"
# catalog.jpg: expressions (7 wide), then moves (5 wide) and Stub's moods (6 wide), each block padded to the same width
W=1890
ffmpeg -v error -y -i "$TMP/ge.jpg" -i "$TMP/gm.jpg" -i "$TMP/gs.jpg" -filter_complex \
 "[0]pad=$W:ih:(ow-iw)/2:0:0xf4efe3[a];[1]pad=$W:ih+20:(ow-iw)/2:20:0xf4efe3[b];[2]pad=$W:ih+20:(ow-iw)/2:20:0xf4efe3[c];[a][b][c]vstack=3" -q:v 3 "$KIT/catalog.jpg"
grid w 10 270 480 "$TMP/gw.jpg"; grid p 10 270 270 "$TMP/gp.jpg"
ffmpeg -v error -y -i "$TMP/gw.jpg" -i "$TMP/gp.jpg" -filter_complex "[1]pad=iw:ih+20:0:20:0xf4efe3[b];[0][b]vstack=2" -q:v 3 "$KIT/catalog_world.jpg"
# moves_preview.mp4: 12 drawings a second, shown at 30 fps
(cd "$LIB" && node core/render/video.mjs "$KIT" --fps 12 --workers 4 --size 1080x1920 --q "mode=moves" --out "$TMP/mv12.mp4" >/dev/null)
ffmpeg -v error -y -i "$TMP/mv12.mp4" -vf "fps=30,format=yuv420p" -c:v libx264 -crf 18 -preset medium -movflags +faststart "$KIT/moves_preview.mp4"
echo "done: $KIT/catalog.jpg $KIT/catalog_world.jpg $KIT/moves_preview.mp4"

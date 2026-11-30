#!/bin/sh
# lt-money thumbnails: sh harness/style/lt-money/thumb/build.sh <props.json> [...]   (from any directory)
#   each <x>.json → <x>.png (1280x720, checked < 2 MB) + <x>_320.png (320x180 preview, lanczos)
#   SHEET=<out.png> also writes a sheet: all given thumbnails at full size in one row, their 320x180 previews 1:1 under them.
# Brand checks run inside the page (one orange element, badge zone, timestamp zone, no em/en dashes, <= 4 headline words);
# any error stops the build with a message. Needs node + the lemo-opuscar library ($LIB, default ~/lemo-opuscar) + ffmpeg.
set -e
D="$(cd "$(dirname "$0")" && pwd)"; LIB="${LIB:-$HOME/lemo-opuscar}"; B="$D/../../lever-theory"
[ $# -gt 0 ] || { echo "usage: sh build.sh <props.json> [...]" >&2; exit 2; }
cp "$B/logos.js" "$B/fonts/Archivo.ttf" "$D/"
ABS=""; for f in "$@"; do ABS="$ABS $(cd "$(dirname "$f")" && pwd)/$(basename "$f")"; done
(cd "$LIB" && LIB="$LIB" node "$D/render.mjs" $ABS)
PNGS=""
for f in $ABS; do
  p="${f%.json}.png"; s="${f%.json}_320.png"; PNGS="$PNGS $p"
  ffmpeg -v error -y -i "$p" -vf scale=320:180:flags=lanczos "$s"
  n=$(wc -c < "$p"); [ "$n" -lt 2000000 ] || { echo "$p is $n bytes (>= 2 MB)" >&2; exit 1; }
  echo "ok $(basename "$p") ${n} B + $(basename "$s")"
done
if [ -n "$SHEET" ]; then
  set -- $PNGS; N=$#; IN=""; F=""; i=0
  for p in $PNGS; do IN="$IN -i $p -i ${p%.png}_320.png"; done
  for p in $PNGS; do
    F="$F[$((2*i))]pad=1312:752:16:16:0x2A2D33[f$i];[$((2*i+1))]pad=1312:212:16:16:0x2A2D33[s$i];"; i=$((i+1))
  done
  FR=""; SR=""; i=0; while [ $i -lt $N ]; do FR="$FR[f$i]"; SR="$SR[s$i]"; i=$((i+1)); done
  if [ "$N" -gt 1 ]; then F="$F${FR}hstack=inputs=$N[fr];${SR}hstack=inputs=$N[sr];[fr][sr]vstack[o]"; else F="$F[f0][s0]vstack[o]"; fi
  ffmpeg -v error -y $IN -filter_complex "$F" -map "[o]" "$SHEET"
  echo "sheet $SHEET"
fi

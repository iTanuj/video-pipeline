#!/bin/sh
# One command: render the two wi-crayon style frames (styleframe.jpg, cover.jpg), the contact sheet and the 360 px phone-feed check into harness/style/wi-crayon/.
#   sh harness/style/wi-crayon/frame/build.sh        (LIB = the Lemo-Opuscar clone, default ~/lemo-opuscar)
# Uses the library's renderer (core/render/still.mjs), three.js and playwright from its node_modules; nothing is written into the library.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$(cd "$HERE/.." && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
[ -f "$LIB/core/render/still.mjs" ] || { echo "set LIB to the Lemo-Opuscar folder"; exit 1; }
TMP=$(mktemp -d)
cd "$LIB"
node core/render/still.mjs "$HERE" 1.0 --size 1080x1920 --q shot=style --out "$TMP" --prefix style_
node core/render/still.mjs "$HERE" 0 --size 1080x1920 --q shot=cover --out "$TMP" --prefix cover_
ffmpeg -v error -y -i "$TMP/style_1.0.jpg" -q:v 3 "$OUT/styleframe.jpg"
ffmpeg -v error -y -i "$TMP/cover_0.jpg" -q:v 3 "$OUT/cover.jpg"
# contact sheet: both side by side, 1080 px tall
ffmpeg -v error -y -i "$OUT/styleframe.jpg" -i "$OUT/cover.jpg" -filter_complex "[0]scale=-2:1080[a];[1]scale=-2:1080[b];[a][b]hstack=inputs=2" -q:v 3 "$OUT/contact.jpg"
# phone-feed check: both stills at 360 px wide, side by side (the size the gills must read at)
ffmpeg -v error -y -i "$OUT/styleframe.jpg" -i "$OUT/cover.jpg" -filter_complex "[0]scale=360:-1[a];[1]scale=360:-1[b];[a][b]hstack=inputs=2" -q:v 3 "$OUT/check_360.jpg"
rm -rf "$TMP"
echo "done: $OUT/styleframe.jpg $OUT/cover.jpg $OUT/contact.jpg $OUT/check_360.jpg"

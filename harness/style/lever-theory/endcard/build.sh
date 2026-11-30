#!/bin/sh
# Rebuild the end card: sh harness/style/lever-theory/endcard/build.sh  (GROUND=paper|scams|money|engineering)
# endcard.png (lossless still) + endcard.mp4 (5 s seamless loop, 30 fps, silent, library video.mjs)
set -e
D="$(cd "$(dirname "$0")" && pwd)"; LIB="${LIB:-$HOME/lemo-opuscar}"; G="${GROUND:-paper}"
cp "$D/../logos.js" "$D/../fonts/Archivo.ttf" "$D/"
cd "$LIB"
LIB="$LIB" node "$D/../tools/png.mjs" "$D" 0 "$D/endcard.png" --q "ground=$G"
node core/render/video.mjs "$D" --fps 30 --workers 2 --q "ground=$G" --out "$D/endcard.mp4"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of compact "$D/endcard.mp4"

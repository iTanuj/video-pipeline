#!/bin/sh
# Render the wi-midcentury proof stills: sh harness/style/wi-midcentury/frame/build.sh  (from any directory)
# Needs the Lemo-Opuscar library (read only) for its still renderer: LIB defaults to ~/lemo-opuscar.
set -e
D="$(cd "$(dirname "$0")" && pwd)"; S="$(dirname "$D")"; LIB="${LIB:-$HOME/lemo-opuscar}"
sh "$D/tools/fonts.sh"
T="$D/out"; mkdir -p "$T"
cd "$LIB"
node core/render/still.mjs "$D" 1.0 --size 1080x1920 --q shot=styleframe --prefix styleframe_ --out "$T"
node core/render/still.mjs "$D" 1.0 --size 1080x1920 --q shot=cover --prefix cover_ --out "$T"
cp "$T/styleframe_1.0.jpg" "$S/styleframe.jpg"; cp "$T/cover_1.0.jpg" "$S/cover.jpg"
ffmpeg -v error -y -i "$S/styleframe.jpg" -i "$S/cover.jpg" -filter_complex "[0]scale=-2:1080[a];[1]scale=-2:1080[b];[a][b]hstack" -q:v 3 "$S/contact.jpg"
rm -rf "$T"
echo "$S/styleframe.jpg $S/cover.jpg $S/contact.jpg"

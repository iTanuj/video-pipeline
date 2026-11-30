#!/bin/sh
# One command: render styleframe.jpg + cover.jpg with the real style code, then contact.jpg (both side by side, 1080 px tall).
# Needs: node, ffmpeg, and Lemo-Opuscar's node_modules (three r170 + playwright-core with its headless shell) at $LIB (default ~/lemo-opuscar).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; OUT="$HERE/.."
LIB="${LIB:-$HOME/lemo-opuscar}" node "$HERE/render.mjs" "$OUT" style cover
ffmpeg -v error -y -i "$OUT/styleframe.jpg" -i "$OUT/cover.jpg" \
  -filter_complex "[0]scale=-2:1080[a];[1]scale=-2:1080[b];[a][b]hstack=inputs=2" -q:v 3 "$OUT/contact.jpg"
echo "$OUT/contact.jpg"

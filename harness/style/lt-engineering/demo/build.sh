#!/bin/sh
# Rebuild the lt-engineering motion demo: sh harness/style/lt-engineering/demo/build.sh  (runs from any directory)
# 1. copies the reusable parts + brand files next to the page, 2. renders 12 s at 24 fps with the library's video.mjs (H.264, silent).
set -e
D="$(cd "$(dirname "$0")" && pwd)"; S="$(dirname "$D")"; LIB="${LIB:-$HOME/lemo-opuscar}"
mkdir -p "$D/parts"; cp "$S"/parts/*.js "$D/parts/"
cp "$S/frame/Archivo.ttf" "$S/frame/logos.js" "$S/frame/badge.js" "$D/"
cd "$LIB" && node core/render/video.mjs "$D" --fps 24 --workers ${WORKERS:-4} --out "$D/demo.mp4"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact "$D/demo.mp4"

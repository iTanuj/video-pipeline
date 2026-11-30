#!/bin/sh
# Rebuild the logo sting (3.95 s): sh harness/style/lever-theory/sting/build.sh  (GROUND=paper|scams|money|engineering|night)
# Silent render (30 fps, library video.mjs) → sting_silent.mp4. Procedural sound (sfx.py) mastered to −16 LUFS integrated,
# true peak ≤ −1 dBTP (two-pass loudnorm, linear) and muxed (picture copied) → sting.mp4. Then a 3-frame strip.
set -e
D="$(cd "$(dirname "$0")" && pwd)"; LIB="${LIB:-$HOME/lemo-opuscar}"; G="${GROUND:-paper}"
cp "$D/../logos.js" "$D/../fonts/Archivo.ttf" "$D/"
cd "$LIB"
node core/render/video.mjs "$D" --fps 30 --workers 2 --q "ground=$G" --out "$D/sting_silent.mp4"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
LIB="$LIB" .venv/bin/python "$D/sfx.py" "$TMP/mix.wav" >/dev/null
J=$(ffmpeg -hide_banner -nostats -i "$TMP/mix.wav" -af loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
v() { echo "$J" | sed -n "s/.*\"$1\" : \"\(.*\)\".*/\1/p"; }
ffmpeg -v error -y -i "$TMP/mix.wav" -af "loudnorm=I=-16:TP=-1.5:LRA=11:measured_I=$(v input_i):measured_TP=$(v input_tp):measured_LRA=$(v input_lra):measured_thresh=$(v input_thresh):offset=$(v target_offset):linear=true,aresample=48000" "$TMP/master.wav"
# loudnorm (linear) on a short sting lands ~0.5 LU low: trim with a plain gain to −16 (peak has ~3 dB of room; checked below)
I=$(ffmpeg -hide_banner -nostats -i "$TMP/master.wav" -af ebur128 -f null - 2>&1 | sed -n 's/^ *I: *\(-[0-9.]*\) LUFS/\1/p' | tail -1)
ffmpeg -v error -y -i "$TMP/master.wav" -af "volume=$(echo "-16 - ($I)" | bc -l)dB" "$TMP/master2.wav" && mv "$TMP/master2.wav" "$TMP/master.wav"
ffmpeg -v error -y -i "$D/sting_silent.mp4" -i "$TMP/master.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -shortest "$D/sting.mp4"
ffmpeg -hide_banner -nostats -i "$D/sting.mp4" -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I|Peak):" | tail -2
for t in 0.30 1.80 3.80; do ffmpeg -v error -y -ss $t -i "$D/sting_silent.mp4" -frames:v 1 -vf scale=640:-1 "$TMP/f_$t.png"; done
ffmpeg -v error -y -i "$TMP/f_0.30.png" -i "$TMP/f_1.80.png" -i "$TMP/f_3.80.png" -filter_complex hstack=3 "$D/strip.png"
for f in sting_silent sting; do ffprobe -v error -show_entries format=duration:stream=codec_name,width,height -of compact "$D/$f.mp4"; done

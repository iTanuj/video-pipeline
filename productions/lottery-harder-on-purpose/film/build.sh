#!/bin/sh
# One-command rebuild of the film: sh productions/lottery-harder-on-purpose/film/build.sh [proxy]
#   (no argument) final 1920x1080 24 fps H.264 + AAC 48 kHz, mastered to -14 LUFS / <= -1 dBTP -> out/film.mp4, poster, contact sheet, captions
#   proxy         960x540 picture + mix -> out/proxy.mp4 (for review), plus the contact sheet
# Needs the lemo-opuscar library (LIB, default ~/lemo-opuscar) with its core deps, ffmpeg 7+.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}; export LIB
STYLE="$HERE/../../../harness/style"
MODE=${1:-final}
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the lemo-opuscar library"; exit 1; }
FREE=$(df -g / | tail -1 | awk '{print $4}')
[ "$FREE" -ge 8 ] || { echo "only ${FREE} GB free (< 8 GB): stopping before the render"; exit 1; }

# 1. the style's reusable parts + brand files next to the page (never edited here)
mkdir -p "$HERE/parts" "$HERE/out"
cp "$STYLE"/lt-money/parts/*.js "$HERE/parts/"
cp "$STYLE/lt-money/frame/Archivo.ttf" "$STYLE/lever-theory/logos.js" "$HERE/"

cd "$LIB"
# 2. sound events (DUR + EV) -> out/events.json
node core/render/events.mjs "$HERE" --out "$HERE/out/events.json"
# 3. captions (full narration, from words.json)
"$LIB/.venv/bin/python" "$HERE/audio/captions.py"
# 4. the mix (voice untouched + ducked music + procedural foley)
"$LIB/.venv/bin/python" "$HERE/audio/mix.py"

if [ "$MODE" = proxy ]; then
  node core/render/video.mjs "$HERE" --fps 24 --workers ${WORKERS:-6} --size 960x540 --out "$HERE/out/proxy_video.mp4"
  sh core/render/mux.sh "$HERE/out/proxy_video.mp4" "$HERE/out/mix.wav" "$HERE/out/proxy.mp4" 24 0
  rm -f "$HERE/out/proxy_video.mp4"
  SRC="$HERE/out/proxy.mp4"
else
  node core/render/video.mjs "$HERE" --fps 24 --workers ${WORKERS:-6} --out "$HERE/out/video.mp4"
  LEMO_COLOR=bt709 sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/out/film_mux.mp4" 24 0
  # AAC 48 kHz stereo (mux.sh encodes AAC; force 48 kHz explicitly, picture copied)
  ffmpeg -v error -y -i "$HERE/out/film_mux.mp4" -map 0:v -map 0:a -c:v copy -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$HERE/out/film.mp4"
  rm -f "$HERE/out/video.mp4" "$HERE/out/film_mux.mp4"
  SRC="$HERE/out/film.mp4"
  # poster: the L36 frame ($1.5 billion, the sign at its peak)
  ffmpeg -v error -y -ss 202.6 -i "$SRC" -frames:v 1 -q:v 2 "$HERE/out/poster.jpg"
fi
# 5. contact sheet: one frame every 5 s
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
ffmpeg -v error -i "$SRC" -vf "fps=1/5,scale=480:-2" -q:v 3 "$T/f_%03d.jpg"
"$LIB/.venv/bin/python" core/render/sheet.py "$HERE/out/contact_sheet.jpg" "$T"/f_*.jpg --cols 8 --w 360
# 6. loudness + true peak of the delivered file
ffmpeg -hide_banner -nostats -i "$SRC" -af ebur128=peak=true -f null - 2>&1 | grep -E "^ +(I|LRA|Peak):" | tail -3
rm -f "$HERE/out/stem_music.wav" "$HERE/out/stem_voice.wav"
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate,sample_rate -of compact "$SRC"

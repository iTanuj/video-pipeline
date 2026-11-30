#!/bin/sh
# Render a Short from a kit scene list: one command, deterministic, 1080x1920 at 30 fps (12 crayon drawings a second).
#   sh harness/style/wi-crayon/kit/render.sh <scenes.json> <out.mp4> [--audio voice.wav]
#   sh harness/style/wi-crayon/kit/render.sh --check [scenes.json]   (validate + the label stability test, render nothing)
# Writes <out.mp4>, plus <out dir>/callouts.json (the film contract) and <out dir>/cover.jpg (the thumbnail).
# It runs validate.py first and refuses to render a list with any ERROR.
# With --audio the voice is muxed by the library's mux.sh (-14 LUFS, true peak under -1 dB); the picture is never cut to the audio.
# LIB = the Lemo-Opuscar clone (default ~/lemo-opuscar), used read-only for its renderer, three.js and playwright.
set -e
KIT=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
SC=""; OUT=""; AUDIO=""; CHECK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --audio) AUDIO="$2"; shift 2 ;;
    --check) CHECK=1; shift ;;
    -*) echo "unknown option $1"; exit 2 ;;
    *) if [ -z "$SC" ]; then SC="$1"; elif [ -z "$OUT" ]; then OUT="$1"; else echo "too many arguments"; exit 2; fi; shift ;;
  esac
done
[ -n "$SC" ] || SC="$KIT/demo/scenes.json"
if [ "$CHECK" = 1 ]; then   # the two checks a scene list must pass; no picture is rendered
  [ -f "$SC" ] || { echo "no scene list at $SC"; exit 2; }
  [ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the Lemo-Opuscar folder"; exit 1; }
  python3 "$KIT/validate.py" "$SC" || { echo "render.sh --check: fix the scene list first"; exit 1; }
  (cd "$LIB" && node "$KIT/tests/label_stability.mjs" "$SC") || { echo "render.sh --check: the callout labels are not stable"; exit 1; }
  echo "check ok: $SC"
  exit 0
fi
[ -n "$SC" ] && [ -n "$OUT" ] || { echo "usage: sh $0 <scenes.json> <out.mp4> [--audio voice.wav] | sh $0 --check [scenes.json]"; exit 2; }
[ -f "$SC" ] || { echo "no scene list at $SC"; exit 2; }
[ -z "$AUDIO" ] || [ -f "$AUDIO" ] || { echo "no audio at $AUDIO"; exit 2; }
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the Lemo-Opuscar folder"; exit 1; }
OUTDIR=$(cd "$(dirname "$OUT")" 2>/dev/null && pwd || { mkdir -p "$(dirname "$OUT")" && cd "$(dirname "$OUT")" && pwd; })
OUT="$OUTDIR/$(basename "$OUT")"
python3 "$KIT/validate.py" "$SC" --callouts "$OUTDIR/callouts.json" || { echo "render.sh: fix the scene list first (nothing rendered)"; exit 1; }
RUN="$KIT/.run/$$"; mkdir -p "$RUN"; TMP=$(mktemp -d)
trap 'rm -rf "$RUN" "$TMP"' EXIT INT TERM
cp "$SC" "$RUN/scenes.json"
Q="scenes=.run/$$/scenes.json"
(cd "$LIB" && node core/render/video.mjs "$KIT" --fps 12 --workers "${WORKERS:-4}" --size 1080x1920 --q "$Q" --out "$TMP/v12.mp4")
(cd "$LIB" && node core/render/still.mjs "$KIT" 0 --size 1080x1920 --q "$Q&cover=1" --out "$TMP" --prefix cover_ >/dev/null)
ffmpeg -v error -y -i "$TMP/cover_0.jpg" -q:v 2 "$OUTDIR/cover.jpg"
if [ -n "$AUDIO" ]; then
  ffmpeg -v error -y -i "$TMP/v12.mp4" -vf "fps=30,format=yuv420p" -c:v libx264 -crf 16 -preset medium "$TMP/v30.mp4"
  sh "$LIB/core/render/mux.sh" "$TMP/v30.mp4" "$AUDIO" "$OUT" 30 0
else
  ffmpeg -v error -y -i "$TMP/v12.mp4" -vf "fps=30,format=yuv420p" -c:v libx264 -crf 16 -preset medium -movflags +faststart "$OUT"
fi
echo "done: $OUT  $OUTDIR/cover.jpg  $OUTDIR/callouts.json"

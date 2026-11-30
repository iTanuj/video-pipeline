#!/bin/bash
# Set up this Mac to build videos from this repo. Idempotent: run it again after a pull.
# Apple Silicon macOS only. Never writes to ~/.zshrc and never prints a key.
#
# Usage: sh scripts/setup.sh [--skip-brew] [--skip-models] [--skip-audio]
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
LIB=${LIB:-$HOME/lemo-opuscar}
LEMO_URL=https://github.com/lemomo-ai/lemo-opuscar.git
PIN=439b98a
SKIP_BREW=0 SKIP_MODELS=0 SKIP_AUDIO=0

for arg in "$@"; do
  case "$arg" in
    --skip-brew) SKIP_BREW=1 ;;
    --skip-models) SKIP_MODELS=1 ;;
    --skip-audio) SKIP_AUDIO=1 ;;
    -h|--help) sed -n '2,5p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg (see --help)" >&2; exit 2 ;;
  esac
done

step() { echo; echo "== $*"; }
die() { echo "ERROR: $*" >&2; exit 1; }

cd "$ROOT" || die "cannot enter $ROOT"

step "checking this machine"
[ "$(uname -s)" = "Darwin" ] || die "this setup is for macOS only (found $(uname -s))."
[ "$(uname -m)" = "arm64" ] || die "this setup is for Apple Silicon (found $(uname -m)). Kokoro's mlx voice needs it."
echo "macOS on arm64: ok"
# espeak-ng (the voice) fails on very long paths; stop before installing anything.
[ "${#ROOT}" -le 80 ] || die "this folder's path is ${#ROOT} characters; the voice engine needs 80 or fewer. Move the clone to a shorter folder, such as ~/video-pipeline."
if [ "$SKIP_BREW" = "0" ]; then
  command -v brew >/dev/null 2>&1 || die "Homebrew is not installed. Install it from https://brew.sh, then run this again."
  echo "Homebrew: $(command -v brew)"
else
  echo "Homebrew: skipped (--skip-brew)"
fi

if [ "$SKIP_BREW" = "0" ]; then
  step "installing the command line tools (only the missing ones)"
  for formula in python@3.12 node ffmpeg rubberband yt-dlp; do
    if brew list --versions "$formula" >/dev/null 2>&1; then
      echo "  $formula: already installed"
    else
      echo "  $formula: installing"
      brew install "$formula" || die "brew install $formula failed; read its output and fix it."
    fi
  done
fi

PY312=""
if command -v python3.12 >/dev/null 2>&1; then
  PY312=$(command -v python3.12)
elif [ -x "$(brew --prefix 2>/dev/null)/bin/python3.12" ] 2>/dev/null; then
  PY312="$(brew --prefix)/bin/python3.12"
elif [ -x "$(brew --prefix python@3.12 2>/dev/null)/bin/python3.12" ] 2>/dev/null; then
  PY312="$(brew --prefix python@3.12)/bin/python3.12"
fi
[ -n "$PY312" ] || die "python3.12 not found. Run 'brew install python@3.12' (or drop --skip-brew)."

step "python virtualenv"
if [ ! -x "$ROOT/.venv/bin/python" ]; then
  echo "  creating $ROOT/.venv with $PY312"
  "$PY312" -m venv "$ROOT/.venv" || die "python -m venv failed."
else
  echo "  $ROOT/.venv already exists"
fi
echo "  installing the python packages (pip install -e .[web,kokoro,dev])"
"$ROOT/.venv/bin/python" -m pip install --quiet --upgrade pip || die "pip upgrade failed."
"$ROOT/.venv/bin/python" -m pip install --quiet -e "$ROOT[web,kokoro,dev]" || die "pip install -e failed; read its output."
"$ROOT/.venv/bin/python" -c "import pydantic, httpx, numpy, soundfile, fastapi, kokoro_mlx, faster_whisper" \
  || die "the python packages did not import; re-run pip install -e '.[web,kokoro,dev]' and read the error."

step "node modules and the UI build"
for app in ui render; do
  if [ -d "$ROOT/$app/node_modules" ]; then
    echo "  $app: node_modules present"
  else
    echo "  $app: npm ci"
    ( cd "$ROOT/$app" && (npm ci || npm install) ) || die "npm install failed in $app."
  fi
done
if [ -f "$ROOT/ui/dist/index.html" ]; then
  echo "  ui/dist: already built"
else
  echo "  ui: npm run build"
  ( cd "$ROOT/ui" && npm run build ) || die "the UI build failed; run 'cd ui && npm run build' and read the error."
fi

step "the style library (lemo-opuscar, pinned to $PIN)"
if [ ! -d "$LIB/.git" ]; then
  echo "  cloning $LEMO_URL to $LIB"
  git clone "$LEMO_URL" "$LIB" || die "git clone failed; check the network and the URL."
  git -C "$LIB" checkout "$PIN" || die "checkout of $PIN failed in $LIB."
fi
pinned=0
if [ -d "$LIB/.git" ]; then
  pin_now=$(git -C "$LIB" rev-parse HEAD 2>/dev/null | cut -c1-7)
  case "$pin_now" in
    "$PIN")
      echo "  $LIB is at $PIN: ok"
      pinned=1
      ;;
    *)
      echo "  WARNING: $LIB is at ${pin_now:-unknown}, not the pinned $PIN."
      echo "           This script will not move it. The styles were verified at $PIN;"
      echo "           clone a second copy elsewhere and set LIB=/path/to/that/copy to use it."
      ;;
  esac
fi
if [ "$pinned" = "1" ]; then
  if [ -d "$LIB/node_modules/playwright-core" ]; then
    echo "  node_modules: present"
  else
    echo "  node_modules: npm ci"
    ( cd "$LIB" && (npm ci || npm install) ) || die "npm install failed in $LIB."
  fi
  # Always run the installer: it does nothing when the matching version is present, and an
  # older browser left by another project would otherwise be mistaken for the right one.
  echo "  headless browser: checking chromium-headless-shell (what core/render/page.mjs launches)"
  ( cd "$LIB" && node node_modules/playwright-core/cli.js install chromium-headless-shell ) \
    || die "the browser install failed; read its output."
fi

if [ "$SKIP_MODELS" = "0" ]; then
  step "downloading the local models (Kokoro voice, Whisper small.en)"
  "$ROOT/.venv/bin/python" - <<'PY' || die "loading a model failed; read the error."
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from studio.voice.align import _load_model
from studio.voice.kokoro import KokoroProvider

print("  Kokoro: loading once (downloads to the huggingface cache if missing)")
KokoroProvider()._engine()
print("  Whisper: loading small.en once (downloads if missing)")
_load_model()
print("  both models are cached")
PY
else
  step "models: skipped (--skip-models)"
fi

if [ "$SKIP_AUDIO" = "0" ]; then
  step "audio (music and sound effects, every file hash-verified)"
  "$ROOT/.venv/bin/python" "$ROOT/scripts/fetch_audio.py" || die "the audio download did not finish; read the list above."
else
  step "audio: skipped (--skip-audio)"
fi

step "studio doctor"
cd "$ROOT" || die "cannot enter $ROOT"
"$ROOT/.venv/bin/python" -m studio.cli doctor
status=$?
echo
if [ "$status" = "0" ]; then
  echo "ready. Next: sh scripts/smoke.sh"
else
  echo "not ready yet: fix the FAIL lines above, then run 'sh scripts/setup.sh' again."
fi
exit "$status"

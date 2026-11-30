#!/bin/sh
# Smoke test: build a real video, SRT and thumbnail with no model API calls and no network.
# Usage: sh scripts/smoke.sh [out_dir]     (default: a temp directory, printed at the end)
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/.." && pwd)
PY="$ROOT/.venv/bin/python"

if [ ! -x "$PY" ]; then
  echo "no python venv at $ROOT/.venv: run 'sh scripts/setup.sh' first" >&2
  exit 1
fi

exec "$PY" "$HERE/smoke.py" "$@"

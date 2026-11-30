#!/bin/bash
# Double-click this file in Finder to start Studio and open it in your browser.
# Keep the window open while you work; close it (or press Ctrl-C) to stop.

set -u
cd "$(dirname "$0")" || exit 1

if [ ! -x ".venv/bin/python" ]; then
  echo "Studio is not installed in this folder: .venv/bin/python is missing."
  echo "Open it once from a terminal with the setup steps, then double-click again."
  read -r -p "Press Return to close." _
  exit 1
fi

if [ ! -f "ui/dist/index.html" ]; then
  echo "Building the dashboard once. This takes a few minutes and needs Node."
  if ! ( cd ui && npm install && npm run build ); then
    echo "The dashboard did not build. Check that Node and npm are installed."
    read -r -p "Press Return to close." _
    exit 1
  fi
  echo "Dashboard built."
fi

# >>> load API keys from ~/.zshrc
# Finder starts this script without your shell profile, so the two keys the studio
# needs would be missing. Load only those exact `export NAME=value` lines; never
# source the file and never print a value.
load_export() {
  name="$1"
  if [ -n "$(printenv "$name" 2>/dev/null || true)" ]; then
    return 0
  fi
  [ -r "$HOME/.zshrc" ] || return 0
  line="$(grep -m 1 -E "^export ${name}=" "$HOME/.zshrc" 2>/dev/null || true)"
  [ -n "$line" ] || return 0
  eval "$line" >/dev/null 2>&1 || true
}
load_export YOUTUBE_API_KEY
load_export GOOGLE_AI_STUDIO_API_KEY
# <<< load API keys from ~/.zshrc

answer=""
read -r -p "Allow your phone to connect? (y/N) " answer || true
if [ "$answer" = "y" ] || [ "$answer" = "Y" ] || [ "$answer" = "yes" ]; then
  ARGS=(--port 8787 --lan)
else
  ARGS=(--port 8787)
fi

".venv/bin/python" -m studio.web "${ARGS[@]}" &
SERVER=$!

cleanup() {
  kill "$SERVER" 2>/dev/null
  wait "$SERVER" 2>/dev/null
  echo "Studio stopped. You can close this window."
  exit 0
}
trap cleanup INT TERM

sleep 2
if ! kill -0 "$SERVER" 2>/dev/null; then
  echo "Studio could not start. The message above says why."
  read -r -p "Press Return to close." _
  exit 1
fi

open "http://127.0.0.1:8787" >/dev/null 2>&1 || true
echo "Studio is running. Keep this window open. Close it to stop."
wait "$SERVER"

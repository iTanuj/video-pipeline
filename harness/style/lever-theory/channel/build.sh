#!/bin/sh
# Rebuild channel art: sh harness/style/lever-theory/channel/build.sh → profile_800.png, banner_2560x1440.png, banner_preview.png
set -e
D="$(cd "$(dirname "$0")" && pwd)"; LIB="${LIB:-$HOME/lemo-opuscar}"
cp "$D/../logos.js" "$D/../fonts/Archivo.ttf" "$D/"
cd "$LIB"
LIB="$LIB" node "$D/../tools/png.mjs" "$D" 0 "$D/profile_800.png" --size 800x800 --q kind=profile
LIB="$LIB" node "$D/../tools/png.mjs" "$D" 0 "$D/banner_2560x1440.png" --size 2560x1440 --q kind=banner
LIB="$LIB" node "$D/../tools/png.mjs" "$D" 0 "$D/banner_preview.png" --size 2560x1440 --q kind=preview

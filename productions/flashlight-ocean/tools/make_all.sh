#!/bin/sh
# Rebuild the timeline, the music stem (studio music), and publish the stem to the render. Run from the repo root.
set -e
.venv/bin/python productions/flashlight-ocean/tools/build_timeline.py
.venv/bin/studio music flashlight-ocean
cp productions/flashlight-ocean/06_audio/music_stem.wav render/public/music/stem.wav

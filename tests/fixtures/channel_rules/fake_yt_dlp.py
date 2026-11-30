#!/usr/bin/env python3
"""A fake yt-dlp for the tests: prints canned JSON, never touches the network.

The test writes this file to a temp `bin/` as `yt-dlp` (shebang = the test's
interpreter) and points `FAKE_YT_DLP_DATA` at a JSON backend shaped like:

    {"tabs": {"shorts": ["a"], "videos": [], "streams": []},
     "videos": {"a": {"title": "...", "view_count": 5, "upload_date": "20261101"}},
     "channel": {"id": "UC_test", "channel_follower_count": 8}}

Any unknown argument combination exits 2 so a mistaken call is loud.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    backend = json.loads(Path(os.environ["FAKE_YT_DLP_DATA"]).read_text(encoding="utf-8"))
    urls = [arg for arg in argv if arg.startswith("http")]

    if "--flat-playlist" in argv and "--playlist-items" in argv:
        print(json.dumps(backend.get("channel") or {}))
        return 0

    if "--flat-playlist" in argv:
        if not urls:
            return 2
        tab = urls[-1].rstrip("/").rsplit("/", 1)[-1]
        ids = (backend.get("tabs") or {}).get(tab) or []
        print(json.dumps({"entries": [{"id": vid} for vid in ids]}))
        return 0

    if "-j" in argv:
        if not urls:
            return 2
        vid = urls[-1].split("v=", 1)[-1]
        video = (backend.get("videos") or {}).get(vid)
        if video is None:
            print(f"ERROR: [youtube] {vid}: private", file=sys.stderr)
            return 1
        print(json.dumps({**video, "id": vid}))
        return 0

    print("fake yt-dlp: unexpected arguments", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

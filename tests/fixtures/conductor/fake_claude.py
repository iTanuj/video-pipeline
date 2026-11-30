#!/usr/bin/env python3
"""Stand-in for headless Claude Code in the conductor tests.

The conductor runs it with cwd=productions/<slug>/film, so the film lands where the
registry expects it (productions/<slug>/film/out/film.mp4) and the JSON on stdout
is the shape `claude -p --output-format json` prints.
"""

from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    film = Path("out") / "film.mp4"
    film.parent.mkdir(parents=True, exist_ok=True)
    film.write_bytes(b"fake film\n")
    print(json.dumps({"usage": {"input_tokens": 10, "output_tokens": 5}, "num_turns": 3}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

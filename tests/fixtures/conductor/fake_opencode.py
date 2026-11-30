#!/usr/bin/env python3
"""Stand-in for `opencode run` in the conductor tests.

Invoked as `fake_opencode run --auto --archived --title T -m MODEL PROMPT`.
The prompt carries the conductor's `<!-- conductor-writes: a;b -->` line, which
is the list of absolute paths this fake must create. Behaviour comes from
FAKE_OC_MODE:

  good                write every path (.json files get `{}`), exit 0
  bad                 write nothing, exit 0
  transport           transport error unless the model is the Hive backup
  fix_on_correction   write only when the prompt carries a "## Correction" section
  fix_on_reviewer     write only when the model is the tier-2 reviewer
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

WRITES_RE = re.compile(r"<!--\s*conductor-writes:\s*(.*?)\s*-->")


def _model(argv: list[str]) -> str:
    for index, arg in enumerate(argv):
        if arg == "-m" and index + 1 < len(argv):
            return argv[index + 1]
    return ""


def _writes(prompt: str) -> list[Path]:
    match = WRITES_RE.search(prompt)
    if not match:
        return []
    return [Path(item.strip()) for item in match.group(1).split(";") if item.strip()]


def main(argv: list[str]) -> int:
    prompt = argv[-1] if argv else ""
    model = _model(argv)
    mode = os.environ.get("FAKE_OC_MODE", "good")

    if mode == "transport" and "hiveai" not in model:
        print("Transport: socket connection was closed", file=sys.stderr)
        return 1

    write = True
    if mode == "bad":
        write = False
    elif mode == "fix_on_correction":
        write = "## Correction" in prompt
    elif mode == "fix_on_reviewer":
        reviewer = os.environ.get("FAKE_REVIEWER_ID", "")
        write = bool(reviewer) and model == reviewer

    if write:
        for path in _writes(prompt):
            path.parent.mkdir(parents=True, exist_ok=True)
            body = "{}\n" if path.suffix == ".json" else "fake output\n"
            path.write_text(body, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

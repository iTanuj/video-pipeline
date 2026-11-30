#!/usr/bin/env python3
"""Do the crayon beats still match the script and the measured voice?

`harness/style/<style>/kit/validate.py` checks a `scenes.json` against the kit's
catalog: names, tiling, comedy rules. This checks the other half, which the kit
cannot know: the captions are the written lines, the beats sit inside the time
the voice actually took, and the picture lasts as long as the audio.

Rules (a FAIL exits 1):
- caption: every beat's caption, word for word, is a contiguous part of a line in
  `03_script.json`. The beat's `line` id names that line; a beat without one may
  quote any line.
- timing: a beat's `t_start`/`t_end` lies inside its line's measured span in
  `06_audio/timing.json` (segment_times), within 0.25 s.
- coverage: the beats start at 0 and end within 0.5 s of the audio length.

Usage: check_scenes_sync.py <slug-or-production-dir> [--scenes PATH] [--timing PATH]
Exit: 0 SYNC_OK, 1 FAIL, 2 missing input.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
LINE_TOLERANCE = 0.25
COVER_TOLERANCE = 0.5

_WORD = re.compile(r"[a-z0-9']+")


def words(text: object) -> list[str]:
    """Comparison words: lowercase, punctuation dropped."""
    return _WORD.findall(str(text or "").lower())


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _float(value: object) -> float | None:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def caption_text(beat: dict[str, Any]) -> str:
    """A beat caption, whether the kit stores one string or two lines."""
    caption = beat.get("caption")
    if isinstance(caption, list):
        return " ".join(str(part) for part in caption)
    return "" if caption is None else str(caption)


def _contains(haystack: list[str], needle: list[str]) -> bool:
    """Whether `needle` is a contiguous slice of `haystack`."""
    if not needle:
        return True
    for start in range(len(haystack) - len(needle) + 1):
        if haystack[start : start + len(needle)] == needle:
            return True
    return False


def _line_texts(script: dict[str, Any]) -> dict[str, str]:
    texts: dict[str, str] = {}
    for line in script.get("lines") or []:
        if not isinstance(line, dict):
            continue
        line_id = str(line.get("id") or "").strip()
        text = str(line.get("text") or "").strip()
        if line_id and text:
            texts[line_id] = text
    return texts


def _audio_length(timing: dict[str, Any]) -> float | None:
    duration = _float(timing.get("duration"))
    if duration is not None and duration > 0:
        return duration
    ends = [
        _float(pair[1])
        for pair in (timing.get("segment_times") or {}).values()
        if isinstance(pair, list) and len(pair) == 2
    ]
    clean = [value for value in ends if value is not None]
    return max(clean) if clean else None


def _spans(timing: dict[str, Any]) -> dict[str, tuple[float, float]]:
    spans: dict[str, tuple[float, float]] = {}
    for line_id, pair in (timing.get("segment_times") or {}).items():
        if not isinstance(pair, list) or len(pair) != 2:
            continue
        start, end = _float(pair[0]), _float(pair[1])
        if start is not None and end is not None and end > start:
            spans[str(line_id)] = (start, end)
    return spans


def check(prod: Path, scenes_path: Path | None = None, timing_path: Path | None = None) -> list[str]:
    """Every way the beats disagree with the script or the voice; empty when synced."""
    prod = Path(prod)
    scenes_file = scenes_path or prod / "scenes" / "scenes.json"
    timing_file = timing_path or prod / "06_audio" / "timing.json"
    script = _read_json(prod / "03_script.json")
    scenes = _read_json(scenes_file)
    timing = _read_json(timing_file)

    texts = _line_texts(script)
    spans = _spans(timing if isinstance(timing, dict) else {})
    audio = _audio_length(timing if isinstance(timing, dict) else {})

    failures: list[str] = []
    beats = [beat for beat in (scenes.get("beats") or []) if isinstance(beat, dict)]
    if not beats:
        return ["no beats in the scene list"]

    for index, beat in enumerate(beats, start=1):
        line_id = str(beat.get("line") or "").strip() or None
        caption = caption_text(beat).strip()
        spoken = words(caption)
        if not caption:
            failures.append(f"SC{index:02d}: no caption")
            continue

        if line_id is not None and line_id not in texts:
            failures.append(f"SC{index:02d} {line_id}: no such line in 03_script.json")
        elif line_id is not None:
            if not _contains(words(texts[line_id]), spoken):
                failures.append(
                    f'SC{index:02d} {line_id}: caption "{caption}" is not part of the line'
                )
        elif not any(_contains(words(text), spoken) for text in texts.values()):
            failures.append(
                f'SC{index:02d}: caption "{caption}" is not part of any script line'
            )

        if line_id is not None and line_id in spans:
            start, end = spans[line_id]
            t_start, t_end = _float(beat.get("t_start")), _float(beat.get("t_end"))
            if t_start is None or t_end is None:
                failures.append(f"SC{index:02d} {line_id}: no t_start/t_end")
            elif t_start < start - LINE_TOLERANCE or t_end > end + LINE_TOLERANCE:
                failures.append(
                    f"SC{index:02d} {line_id}: {t_start:.2f}-{t_end:.2f} s is outside "
                    f"the line's {start:.2f}-{end:.2f} s"
                )

    first = min(beats, key=lambda beat: _float(beat.get("t_start")) or 0.0)
    first_start = _float(first.get("t_start"))
    if first_start is None or abs(first_start) > 0.001:
        failures.append(f"the opener beat starts at {first_start}, not 0")
    last_end = _float(max(beats, key=lambda beat: _float(beat.get("t_end")) or 0.0).get("t_end"))
    if audio is not None and (last_end is None or abs(last_end - audio) > COVER_TOLERANCE):
        failures.append(
            f"the beats end at {last_end}, the audio at {audio:.2f} s (tolerance {COVER_TOLERANCE})"
        )
    return failures


def _usage(stream: object = sys.stderr) -> None:
    print(
        "usage: check_scenes_sync.py <slug-or-production-dir> "
        "[--scenes PATH] [--timing PATH]",
        file=stream,
    )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if any(arg in ("-h", "--help") for arg in args):
        _usage(sys.stdout)
        return 0
    if not args or args[0].startswith("-"):
        _usage()
        return 2

    target = Path(args[0])
    prod = target if target.is_dir() else ROOT / "productions" / args[0]
    scenes = Path(args[args.index("--scenes") + 1]) if "--scenes" in args else None
    timing = Path(args[args.index("--timing") + 1]) if "--timing" in args else None
    for path in (prod / "03_script.json", scenes or prod / "scenes" / "scenes.json",
                 timing or prod / "06_audio" / "timing.json"):
        if not path.is_file():
            print(f"missing: {path}", file=sys.stderr)
            return 2

    failures = check(prod, scenes, timing)
    for failure in failures:
        print("FAIL", failure)
    if failures:
        return 1
    beats = len(_read_json(scenes or prod / "scenes" / "scenes.json").get("beats") or [])
    print(f"SYNC_OK {beats} beats")
    return 0


if __name__ == "__main__":
    sys.exit(main())

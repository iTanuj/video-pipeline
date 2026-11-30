"""Learn from a YouTube retention export: where viewers leave, line by line.

Pure functions only: a CSV string in, plain JSON-able numbers out. The API layer in
`studio/web/app.py` does the file handling, the ffprobe fallback and the writes.

A YouTube Studio "audience retention" CSV is not a clean table: it has a few preamble
rows, then a header such as `Video position | Audience retention`, then rows like
`0:42 | 54.3%`. Some exports give positions as percentages (`12%`) or as 0-1
fractions instead of times, so positions are normalised per column.
"""

from __future__ import annotations

import csv

POSITION_HINTS = ("position", "time", "moment", "elapsed")
RETENTION_HINTS = ("retention", "audience")
FIRST_FIVE_PERCENT = 0.05
TOP_DROPS = 5


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _clock_seconds(text: str) -> float | None:
    """`0:42`, `1:02:03` -> seconds; None when the text is not a clock reading."""
    parts = text.split(":")
    if len(parts) not in (2, 3) or not all(part.strip().isdigit() for part in parts):
        return None
    total = 0.0
    for part in parts:
        total = total * 60 + int(part)
    return total


def _position(cell: str) -> tuple[float, str] | None:
    """A position cell -> (value, `time` or `fraction`), or None when unreadable.

    `0:42` and `42` are seconds; `12%` and `0.423` are fractions of the video.
    """
    text = cell.strip().replace("\u00a0", " ")
    if not text:
        return None
    if text.endswith("%"):
        try:
            return float(text[:-1].strip()) / 100.0, "fraction"
        except ValueError:
            return None
    clock = _clock_seconds(text)
    if clock is not None:
        return clock, "time"
    try:
        number = float(text)
    except ValueError:
        return None
    if "." in text and 0.0 <= number <= 1.0:
        return number, "fraction"
    return number, "time"


def _percent(cell: str) -> float | None:
    """A retention cell -> percent 0-100 (`54.3%` -> 54.3, `0.543` -> 54.3)."""
    text = cell.strip().replace("\u00a0", " ")
    if not text:
        return None
    try:
        if text.endswith("%"):
            return float(text[:-1].strip())
        number = float(text)
    except ValueError:
        return None
    return number * 100.0 if abs(number) <= 1.0 else number


def _header_indexes(cells: list[str]) -> tuple[int, int] | None:
    lowered = [cell.strip().lower() for cell in cells]
    position = next(
        (index for index, cell in enumerate(lowered) if any(hint in cell for hint in POSITION_HINTS)),
        None,
    )
    retention = next(
        (index for index, cell in enumerate(lowered) if any(hint in cell for hint in RETENTION_HINTS)),
        None,
    )
    if position is None or retention is None or position == retention:
        return None
    return position, retention


def _rows(text: str) -> list[list[str]]:
    """CSV rows, whatever the export uses as a separator (comma, tab or semicolon)."""
    rows: list[list[str]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        delimiter = "\t" if "\t" in line else ";" if ";" in line else ","
        try:
            row = next(csv.reader([line], delimiter=delimiter))
        except (csv.Error, StopIteration):
            row = [line]
        if any(cell.strip() for cell in row):
            rows.append(row)
    return rows


def parse_retention_csv(text: str) -> tuple[list[tuple[float, float]], bool]:
    """`text` -> ([(position, retention_pct)], positions_are_fraction).

    Preamble rows before the header are skipped, as are rows without two numbers.
    Raises ValueError, with a plain message, when no usable table is found.
    """
    rows = _rows(text)
    start: int | None = None
    indexes: tuple[int, int] | None = None
    for number, row in enumerate(rows):
        indexes = _header_indexes(row)
        if indexes is not None:
            start = number + 1
            break
    if indexes is None or start is None:
        raise ValueError(
            "This file has no retention table: no header row with a position column "
            "(position, time, moment or elapsed) and a retention or audience column."
        )
    position_index, retention_index = indexes
    points: list[tuple[float, float]] = []
    kinds: set[str] = set()
    for row in rows[start:]:
        if len(row) <= max(position_index, retention_index):
            continue
        if _header_indexes(row) is not None:  # a repeated header mid-file
            continue
        position = _position(row[position_index])
        retention = _percent(row[retention_index])
        if position is None or retention is None:
            continue
        kinds.add(position[1])
        points.append((position[0], retention))
    if not points:
        raise ValueError("This file has the header but no rows of positions and retention numbers.")
    if len(kinds) > 1:
        raise ValueError("The position column mixes times and percentages; export the CSV again.")
    points.sort(key=lambda point: point[0])
    return points, kinds == {"fraction"}


def positions_are_fraction(points: list[tuple[float, float]]) -> bool:
    """True when every position is a 0-1 fraction rather than a time in seconds."""
    return bool(points) and all(0.0 <= position <= 1.0 for position, _ in points)


def retention_at(points: list[tuple[float, float]], second: float) -> float | None:
    """The retention percent at `second`, interpolated between the two nearest points."""
    if not points:
        return None
    if second <= points[0][0]:
        return points[0][1]
    if second >= points[-1][0]:
        return points[-1][1]
    for (left_t, left_v), (right_t, right_v) in zip(points, points[1:]):
        if left_t <= second <= right_t:
            span = right_t - left_t
            if span <= 0:
                return right_v
            share = (second - left_t) / span
            return left_v + (right_v - left_v) * share
    return points[-1][1]


def _round(value: float | None, digits: int = 1) -> float | None:
    return None if value is None else round(value, digits)


def _window(points, start: float, end: float) -> dict:
    first = retention_at(points, start)
    last = retention_at(points, end)
    drop = None if first is None or last is None else first - last
    return {"start_pct": _round(first), "end_pct": _round(last), "drop_pct": _round(drop)}


def align(
    points: list[tuple[float, float]],
    duration: float,
    lines: list[dict],
    chapters: list[dict],
    *,
    fraction: bool | None = None,
) -> dict:
    """Map a retention curve onto script lines and chapters.

    `points` are (position, percent) as `parse_retention_csv` returns them. Positions
    are multiplied by `duration` when they are fractions (auto-detected unless given).
    """
    duration = float(duration or 0)
    if fraction is None:
        fraction = positions_are_fraction(points)
    curve = [((position * duration if fraction else position), pct) for position, pct in points]
    if duration <= 0:
        duration = curve[-1][0] if curve else 0.0

    def row(source: dict, key: str) -> dict | None:
        start, end = source.get("start"), source.get("end")
        if not _is_number(start) or not _is_number(end):
            return None
        start = max(0.0, float(start))
        end = max(start, float(end))
        span = max(0.5, end - start)
        measured = _window(curve, start, end)
        drop = measured["drop_pct"] or 0.0
        return {
            key: str(source.get(key) or ""),
            "title": str(source.get("title") or ""),
            "text": str(source.get("text") or ""),
            "start": round(start, 2),
            "end": round(end, 2),
            **measured,
            "drop_per_s": _round(drop / span, 2),
        }

    line_rows = [row for row in (row(item, "id") for item in lines) if row is not None]
    chapter_rows = [row for row in (row(item, "chapter") for item in chapters) if row is not None]

    floor = duration * FIRST_FIVE_PERCENT
    candidates = [row for row in line_rows if row["start"] >= floor and (row["drop_per_s"] or 0) > 0]
    drops = sorted(candidates, key=lambda item: (-(item["drop_per_s"] or 0), item["start"]))[:TOP_DROPS]

    return {
        "duration": round(duration, 2),
        "points": [{"t": round(second, 2), "retention": _round(pct)} for second, pct in curve],
        "hook_hold": _round(retention_at(curve, 30.0)),
        "lines": line_rows,
        "chapters": chapter_rows,
        "drops": [
            {
                "line": item["id"],
                "text": item["text"],
                "start": item["start"],
                "end": item["end"],
                "drop_pct": item["drop_pct"],
                "drop_per_s": item["drop_per_s"],
            }
            for item in drops
        ],
    }


def _short(text: str, limit: int = 60) -> str:
    clean = " ".join(str(text or "").split())
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


def _seconds_text(value: float) -> str:
    return f"{value:.0f} s" if value >= 10 else f"{value:.1f} s"


def proposals(aligned: dict) -> list[str]:
    """One plain-language lesson per top drop. It never says why; the user decides."""
    found: list[str] = []
    for drop in aligned.get("drops") or []:
        length = max(0.5, float(drop["end"]) - float(drop["start"]))
        found.append(
            f"Viewers left fastest during {drop['line']} ('{_short(drop['text'])}'): "
            f"{float(drop['drop_pct'] or 0):.1f}% in {_seconds_text(length)}. "
            "Look at whether it announces structure, repeats the previous line, or loses the story."
        )
    return found


def timing_lines(timing: dict, script: dict | None = None) -> list[dict]:
    """`06_audio/timing.json` -> lines with id/text/start/end (the brief-less fallback)."""
    spans = timing.get("segment_times")
    if not isinstance(spans, dict):
        return []
    texts: dict[str, str] = {}
    for line in (script or {}).get("lines") or []:
        if isinstance(line, dict) and line.get("id"):
            texts[str(line["id"])] = str(line.get("text") or "")
    rows: list[dict] = []
    for line_id, span in spans.items():
        if not isinstance(span, (list, tuple)) or len(span) < 2:
            continue
        start, end = span[0], span[1]
        if not _is_number(start) or not _is_number(end):
            continue
        rows.append(
            {"id": str(line_id), "text": texts.get(str(line_id), ""), "start": float(start), "end": float(end)}
        )
    rows.sort(key=lambda item: item["start"])
    return rows


__all__ = [
    "FIRST_FIVE_PERCENT",
    "TOP_DROPS",
    "align",
    "parse_retention_csv",
    "positions_are_fraction",
    "proposals",
    "retention_at",
    "timing_lines",
]

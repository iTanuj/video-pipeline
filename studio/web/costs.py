"""Cost and usage aggregation for the Costs screen.

The two usage logs are append-only and grew different shapes over time:

- `.work/usage.jsonl`: worker rows `ts, job, model, tier, exit, seconds, tokens_*`
- `productions/<slug>/usage.jsonl`: router rows `ts, role, model_id, tier, ok, seconds`
  and Opus bookkeeping rows `at, job, model, tier: 3, status, tokens, wall_s, reason`

Every row is counted once, whatever its shape; a line that is not a JSON object is
skipped. Opus writes one row per phase of a run (`started`, `finished`, `done`): the
`started` row is the call, and the two closing rows are bookkeeping for it, so they are
not counted. The `done` row is still the run that `opus_runs` reports.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Iterator

USAGE_REL = Path(".work") / "usage.jsonl"
WORKER_PRODUCTION = "studio"
TIERS: tuple[str, ...] = ("0", "1", "2", "3", "?")
DEFAULT_DAYS = 30
MAX_DAYS = 365


def _parse_ts(value: object) -> dt.datetime | None:
    """An ISO timestamp with `Z` or an offset; naive values are read as UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)


def _tier(row: dict) -> str:
    value = row.get("tier")
    if isinstance(value, bool):
        return "?"
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "?"
    return str(number) if 0 <= number <= 3 else "?"


def _model(row: dict) -> str:
    for key in ("model", "model_id", "model_key"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "unknown"


def _tokens(row: dict) -> tuple[int, int]:
    """Input and output tokens, from `tokens_*` or a provider `usage` object."""
    usage = row.get("usage") if isinstance(row.get("usage"), dict) else {}
    pairs = (
        (row.get("tokens_in"), row.get("tokens_out")),
        (usage.get("input_tokens"), usage.get("output_tokens")),
        (usage.get("prompt_tokens"), usage.get("completion_tokens")),
    )
    for raw_in, raw_out in pairs:
        kept_in = raw_in if isinstance(raw_in, int) and not isinstance(raw_in, bool) else 0
        kept_out = raw_out if isinstance(raw_out, int) and not isinstance(raw_out, bool) else 0
        if kept_in or kept_out:
            return max(kept_in, 0), max(kept_out, 0)
    return 0, 0


def _failed(row: dict) -> bool:
    exit_code = row.get("exit")
    if isinstance(exit_code, int) and not isinstance(exit_code, bool) and exit_code != 0:
        return True
    return row.get("ok") is False


def _seconds(row: dict) -> float | None:
    value = row.get("wall_s", row.get("seconds"))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _read_rows(path: Path) -> list[dict]:
    """Every JSON object in a `.jsonl` file; a blank or bad line is skipped."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def _logs(root: Path) -> Iterator[tuple[str, Path]]:
    """The worker log, one log per production, then one per trashed video.

    A deleted video's spend still happened, so its `usage.jsonl` keeps counting under
    its own slug (`productions/_trash/<slug>__<stamp>/usage.jsonl`).
    """
    root = Path(root)
    yield WORKER_PRODUCTION, root / USAGE_REL
    base = root / "productions"
    if base.is_dir():
        for prod in sorted(base.iterdir()):
            if prod.is_dir() and not prod.name.startswith((".", "_")):
                yield prod.name, prod / "usage.jsonl"
        trash = base / "_trash"
        if trash.is_dir():
            for entry in sorted(trash.iterdir()):
                slug = entry.name.split("__", 1)[0]
                if entry.is_dir() and slug:
                    yield slug, entry / "usage.jsonl"


def _opus_runs(production: str, rows: list[dict]) -> list[dict]:
    """Completed tier-3 runs, each joined with the reason its `started` row recorded."""
    reasons: dict[str, str] = {}
    for row in rows:
        job = row.get("job")
        if row.get("status") == "started" and isinstance(job, str) and job not in reasons:
            reason = row.get("reason")
            reasons[job] = " ".join(str(reason).split()) if reason else ""
    runs: list[dict] = []
    for row in rows:
        if _tier(row) != "3" or row.get("status") != "done":
            continue
        job = str(row.get("job") or "opus run")
        tokens = row.get("tokens")
        runs.append(
            {
                "job": job,
                "production": production,
                "wall_s": _seconds(row),
                "tokens": tokens if isinstance(tokens, int) and not isinstance(tokens, bool) else None,
                "reason": reasons.get(job, ""),
            }
        )
    return runs


def _bookkeeping(row: dict) -> bool:
    """An Opus row that finishes a run whose `started` row is already counted.

    Opus writes `started`, `finished` and `done` rows per job. Counting all three makes
    one run look like three calls, so the two closing rows are skipped here; the run
    itself is reported once, by `_opus_runs`.
    """
    return _tier(row) == "3" and row.get("status") in ("finished", "done")


def clamp_days(days: int | None) -> int:
    if days is None:
        return DEFAULT_DAYS
    return max(1, min(int(days), MAX_DAYS))


def aggregate(root: Path, days: int = DEFAULT_DAYS, now: dt.datetime | None = None) -> dict:
    """Totals per tier, per model and per production over the last `days` days."""
    root = Path(root)
    days = clamp_days(days)
    now = now or dt.datetime.now(dt.UTC)
    start = now - dt.timedelta(days=days)

    calls_by_tier = {tier: 0 for tier in TIERS}
    by_model: dict[str, dict] = {}
    by_production: dict[str, dict] = {}
    opus_runs: list[dict] = []
    total = 0

    for production, path in _logs(root):
        rows = _read_rows(path)
        if not rows:
            continue
        opus_runs.extend(_opus_runs(production, rows))
        for row in rows:
            stamp = _parse_ts(row.get("ts") or row.get("at"))
            if stamp is None or stamp < start:
                continue
            if _bookkeeping(row):
                continue
            tier = _tier(row)
            model = _model(row)
            kept_in, kept_out = _tokens(row)
            total += 1
            calls_by_tier[tier] += 1
            model_row = by_model.setdefault(
                model, {"calls": 0, "failures": 0, "tokens_in": 0, "tokens_out": 0}
            )
            model_row["calls"] += 1
            model_row["failures"] += 1 if _failed(row) else 0
            model_row["tokens_in"] += kept_in
            model_row["tokens_out"] += kept_out
            prod_row = by_production.setdefault(production, {"calls": 0, "tier3": 0})
            prod_row["calls"] += 1
            prod_row["tier3"] += 1 if tier == "3" else 0

    measured = calls_by_tier["1"] + calls_by_tier["2"] + calls_by_tier["3"]
    return {
        "days": days,
        "window_start": start.replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "total_calls": total,
        "calls_by_tier": calls_by_tier,
        "tier1_share": round(calls_by_tier["1"] / measured, 3) if measured else 0.0,
        "opus_runs": sorted(opus_runs, key=lambda run: (run["production"], run["job"])),
        "by_model": dict(sorted(by_model.items())),
        "by_production": dict(sorted(by_production.items())),
    }


__all__ = [
    "DEFAULT_DAYS",
    "MAX_DAYS",
    "TIERS",
    "USAGE_REL",
    "WORKER_PRODUCTION",
    "aggregate",
    "clamp_days",
]

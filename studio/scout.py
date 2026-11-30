"""Deterministic niche-scan ranking for `studio scout` (harness gate 0).

The parsing and scoring below are a straight port of the v1 stage 0
(`stages/00_topic_select.py`) so both pipelines rank the same report identically.
On top of that this module adds harvest freshness, breakout video ids and a short
markdown digest.

    score = median_views x winnability
    winnability = clamp(1.5 - top_channel_share, 0.6, 1.5) x (1 + 0.25 * min(breakouts, 4))

Title patterns are the second axis: `family_rank` measures how long-form videos do by
title shape (do X to a thing, second person, last person / time travel, every X
explained), so a premise can be scored by the family it copies, not only its topic.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPORT_GLOB = "niche-scan-*.md"
HARVEST_GLOB = "harvest-*.jsonl"
DIGEST_DIR = Path("productions") / "_scout"
MAX_DIGEST_LINES = 45
MAX_TOPICS = 10
MAX_BREAKOUTS = 12
FRESH_DAYS = 7

# Title patterns, matched against the lower-cased title. A title can fit several
# families, so FAMILY_ORDER decides: first match wins (a time-travel "What If You
# Woke Up..." is last-person-time, not second-person).
TITLE_FAMILIES: dict[str, str] = {
    "do-x-to-thing": (
        r"\b(pour|spray|put|drop|throw|feed|inject|burn|freeze|microwave|boil|bury|seal|lock)\b"
        r".*\b(on|in|inside|into|with)\b"
    ),
    "second-person": r"\bwhat (if|happens if|would happen if) (you|your|everyone|we)\b",
    "last-person-time": r"(last (man|person|human)|woke up|wake up|go back|years ago|time travel)",
    "every-explained": r"\bevery\b.*(explained|kind|type)",
}
FAMILY_ORDER = ("last-person-time", "do-x-to-thing", "every-explained", "second-person")

# Extra search terms per topic family, so breakout titles map onto a topic row.
# Keys are matched as substrings against the normalised topic name.
TOPIC_KEYWORDS: dict[str, list[str]] = {
    "black hole": ["black hole", "ton 618", "singularity", "relativity", "event horizon", "photon"],
    "survival": ["survive", "survival", "you'd last", "how long you", "extreme", "stuck in a car"],
    "sleep": ["sleep", "slept", "dream", "insomnia"],
    "evolution": [
        "evolution",
        "evolved",
        "ancestor",
        "ancient humans",
        "animal",
        "orca",
        "spider",
        "cockroach",
        "ant ",
        "ants",
        "rabbit",
        "species",
    ],
    "space scale": [
        "planet",
        "planets",
        "scale",
        "simulation",
        "asteroid",
        "apophis",
        "ton 618",
        "zombie outbreak",
    ],
    "physics": ["physics", "quantum", "force", "paradox", "speed of light"],
    "human body": [
        "your body",
        "body",
        "two hearts",
        "teeth",
        "running",
        "iq",
        "nails",
        "knee",
        "farmer",
        "phosphate",
    ],
    "brain": ["brain", "perception", "memories", "memory", "autism", "conscious"],
    "micro world": ["cell", "cells", "micro", "bacteria", "virus"],
    "deep sea": ["deep sea", "ocean", "whale", "squid", "shark", "seal", "depth"],
}


# --- parsing helpers -------------------------------------------------------
def _parse_number(raw: str) -> float | None:
    """'1.6M' -> 1600000.0, '420k' -> 420000.0, '1,470' -> 1470.0, '31%' -> 0.31.

    Percentages come back as fractions because every percentage in the report is
    a share of something. Multiples ('680x') stay as plain numbers.
    """
    text = raw.strip().replace("**", "").replace(",", "")
    if not text:
        return None

    match = re.search(r"(-?\d+(?:\.\d+)?)\s*([kKmMbB%xX×]?)", text)
    if not match:
        return None

    value = float(match.group(1))
    unit = match.group(2).lower()
    if unit == "k":
        value *= 1_000
    elif unit == "m":
        value *= 1_000_000
    elif unit == "b":
        value *= 1_000_000_000
    elif unit == "%":
        value /= 100
    return value


def _tables(markdown: str) -> list[tuple[list[str], list[list[str]]]]:
    """Extract markdown tables as (lowercased headers, rows-of-cells)."""
    tables: list[tuple[list[str], list[list[str]]]] = []
    block: list[list[str]] = []

    def flush() -> None:
        nonlocal block
        if len(block) >= 2:
            headers = [cell.strip().lower() for cell in block[0]]
            rows = block[1:]
            tables.append((headers, rows))
        block = []

    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells if cell):
                continue  # separator row
            block.append(cells)
            continue
        flush()
    flush()
    return tables


def _topic_rows(markdown: str) -> list[dict]:
    """Rows from any table whose headers name a topic and a median."""
    found: list[dict] = []
    for headers, rows in _tables(markdown):
        topic_idx = next((i for i, h in enumerate(headers) if h.startswith("topic")), None)
        median_idx = next((i for i, h in enumerate(headers) if "median" in h), None)
        if topic_idx is None or median_idx is None:
            continue

        def col(*names: str) -> int | None:
            for name in names:
                for i, header in enumerate(headers):
                    if name in header:
                        return i
            return None

        videos_idx = col("videos")
        p90_idx = col("p90")
        share_idx = col("share")
        channels_idx = col("channels")

        for row in rows:
            if len(row) <= max(t for t in (topic_idx, median_idx) if t is not None):
                continue
            topic = row[topic_idx].strip()
            median = _parse_number(row[median_idx])
            if not topic or median is None:
                continue
            share_raw = row[share_idx] if share_idx is not None and share_idx < len(row) else ""
            found.append(
                {
                    "topic": topic,
                    "median_views": median,
                    "videos": int(_parse_number(row[videos_idx]) or 0) if videos_idx is not None else 0,
                    "channels": int(_parse_number(row[channels_idx]) or 0) if channels_idx is not None else 0,
                    "p90_views": _parse_number(row[p90_idx]) if p90_idx is not None else None,
                    "top_channel_share": _parse_number(share_raw),
                    "thin_sample": "thin sample" in share_raw.lower(),
                }
            )
    return found


def _breakout_rows(markdown: str) -> list[dict]:
    """Rows from any table of small-channel breakouts (subs / views / multiple)."""
    found: list[dict] = []
    for headers, rows in _tables(markdown):
        subs_idx = next((i for i, h in enumerate(headers) if h.startswith("subs")), None)
        views_idx = next((i for i, h in enumerate(headers) if "views" in h), None)
        mult_idx = next(
            (i for i, h in enumerate(headers) if "x subs" in h or "× subs" in h), None
        )
        if subs_idx is None or views_idx is None or mult_idx is None:
            continue

        # "video" (scan output) or "top recent video" (hand-written pass), never "video views".
        label_idx = next(
            (
                i
                for i, h in enumerate(headers)
                if h in ("video", "top recent video") or h.startswith("top recent")
            ),
            None,
        )
        channel_idx = next((i for i, h in enumerate(headers) if h.startswith("channel")), None)

        for row in rows:
            if len(row) <= max(subs_idx, views_idx, mult_idx):
                continue
            subs = _parse_number(row[subs_idx])
            views = _parse_number(row[views_idx])
            multiple = _parse_number(row[mult_idx])
            if subs is None or views is None:
                continue
            channel = row[channel_idx].strip() if channel_idx is not None and channel_idx < len(row) else ""
            label = row[label_idx].strip() if label_idx is not None and label_idx < len(row) else ""
            if channel:
                channel = channel.split("—")[0].strip()
            found.append(
                {
                    "subs": subs,
                    "views": views,
                    "multiple": multiple or (views / subs if subs else 0.0),
                    "channel": channel,
                    "video": label,
                    "title": label.split("—", 1)[1].strip() if "—" in label else label,
                }
            )
    return found


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def match_topic(title: str, topics: list[str]) -> str | None:
    """Assign one breakout title to the closest topic family, or None."""
    haystack = _normalise(title)
    best_topic: str | None = None
    best_score = 0

    for topic in topics:
        key = _normalise(topic)
        family = next((stem for stem in TOPIC_KEYWORDS if stem in key), None)
        terms = list(TOPIC_KEYWORDS.get(family, [])) if family else []
        terms.extend(part for part in re.split(r"[/&]", key) if len(part.strip()) > 2)

        score = 0
        for term in terms:
            term = _normalise(term)
            if term and term in haystack:
                score += len(term)
        if score > best_score:
            best_score = score
            best_topic = topic
    return best_topic


def family_of(title: str) -> str | None:
    """Title-pattern family of one title, or None when no pattern fits."""
    text = title.lower()
    for name in FAMILY_ORDER:
        if re.search(TITLE_FAMILIES[name], text):
            return name
    return None


# --- reporting -------------------------------------------------------------
def _date_in_name(path: Path) -> dt.date | None:
    match = re.search(r"(\d{4}-\d{2}-\d{2})", path.name)
    if not match:
        return None
    try:
        return dt.date.fromisoformat(match.group(1))
    except ValueError:
        return None


def newest_report(research_dir: Path) -> Path | None:
    """Newest `niche-scan-*.md`: filename date first, then mtime."""
    directory = Path(research_dir)
    if not directory.is_dir():
        return None
    reports = [path for path in directory.glob(REPORT_GLOB) if path.is_file()]
    if not reports:
        return None
    return max(
        reports,
        key=lambda path: (_date_in_name(path) or dt.date.min, path.stat().st_mtime, path.name),
    )


def newest_harvest(cache_dir: Path) -> Path | None:
    """Newest `harvest-YYYY-MM-DD-*.jsonl`: filename date first, then mtime."""
    directory = Path(cache_dir)
    if not directory.is_dir():
        return None
    harvests = [path for path in directory.glob(HARVEST_GLOB) if path.is_file()]
    if not harvests:
        return None
    return max(
        harvests,
        key=lambda path: (_date_in_name(path) or dt.date.min, path.stat().st_mtime, path.name),
    )


def harvest_age_days(cache_dir: Path, today: dt.date | None = None) -> float | None:
    """Age of the newest harvest in whole days, from the filename date (mtime fallback)."""
    harvest = newest_harvest(cache_dir)
    if harvest is None:
        return None
    day = today or dt.date.today()
    stamped = _date_in_name(harvest)
    if stamped is not None:
        return float((day - stamped).days)
    modified = dt.date.fromtimestamp(harvest.stat().st_mtime)
    return float((day - modified).days)


def freshness_warning(age_days: float | None, max_days: int = FRESH_DAYS) -> str | None:
    """One-line warning when the harvest is missing or older than `max_days`."""
    if age_days is None:
        return "no niche-scan harvest found; run `studio scout --run` to collect one"
    if age_days > max_days:
        return (
            f"newest niche-scan harvest is {age_days:.1f} days old "
            f"(limit {max_days}); run `studio scout --run` for fresh data"
        )
    return None


def rank(markdown: str) -> list[dict]:
    """Score every topic row: median views x winnability."""
    topics = _topic_rows(markdown)
    if not topics:
        return []

    names = [row["topic"] for row in topics]
    by_topic: dict[str, list[dict]] = {name: [] for name in names}
    for breakout in _breakout_rows(markdown):
        matched = match_topic(breakout["title"] or breakout["video"], names)
        if matched:
            by_topic[matched].append(breakout)

    ranked: list[dict] = []
    for row in topics:
        breakouts = sorted(by_topic[row["topic"]], key=lambda b: b["multiple"], reverse=True)
        share = row["top_channel_share"]
        # 1.5 at zero share, 0.6 when one channel owns everything.
        openness = 1.5 - (share if share is not None else 0.6)
        openness = max(0.6, min(1.5, openness))
        breakout_factor = 1.0 + 0.25 * min(len(breakouts), 4)
        winnability = round(openness * breakout_factor, 3)

        best = breakouts[0] if breakouts else None
        ranked.append(
            {
                **row,
                "breakout_count": len(breakouts),
                "best_breakout_multiple": best["multiple"] if best else None,
                "best_breakout_subs": best["subs"] if best else None,
                "best_breakout_title": best["title"] if best else None,
                "winnability": winnability,
                "score": row["median_views"] * winnability,
            }
        )

    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked


def _median(values: list[float]) -> float:
    """Middle value (mean of the two middles when the count is even)."""
    ordered = sorted(values)
    count = len(ordered)
    if not count:
        return 0.0
    middle = count // 2
    if count % 2:
        return float(ordered[middle])
    return (float(ordered[middle - 1]) + float(ordered[middle])) / 2


def family_rank(
    harvest_path: Path | None,
    evidence: list[dict],
    min_duration: int = 180,
    max_duration: int = 1500,
) -> list[dict]:
    """How long-form videos perform by title family, plus breakout counts.

    Rows are deduped by id and kept only when they have views and a duration inside
    the window: the channel is moving to 4-5 minute landscape videos, so Shorts and
    two-hour documentaries would only blur the lift. `lift` is the family median over
    the median of every kept row.
    """
    path = Path(harvest_path) if harvest_path is not None else None
    if path is None or not path.is_file():
        return []

    rows: list[dict] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            video_id = row.get("id")
            views = row.get("views")
            duration = row.get("duration")
            if not video_id or video_id in seen:
                continue
            if not isinstance(views, (int, float)) or views <= 0:
                continue
            if not isinstance(duration, (int, float)):
                continue
            if duration < min_duration or duration > max_duration:
                continue
            seen.add(str(video_id))
            rows.append(row)
    if not rows:
        return []

    baseline = _median([float(row["views"]) for row in rows])
    if baseline <= 0:
        return []

    by_family: dict[str, list[dict]] = {}
    for row in rows:
        family = family_of(str(row.get("title") or ""))
        if family is not None:
            by_family.setdefault(family, []).append(row)

    families: list[dict] = []
    for family, members in by_family.items():
        channel_counts: dict[str, int] = {}
        for member in members:
            channel = str(member.get("channel") or "")
            if channel:
                channel_counts[channel] = channel_counts.get(channel, 0) + 1
        median = _median([float(member["views"]) for member in members])
        families.append(
            {
                "family": family,
                "n": len(members),
                "median_views": median,
                "lift": round(median / baseline, 1),
                "channels": len(channel_counts),
                "top_channel_share": (
                    max(channel_counts.values()) / len(members) if channel_counts else 0.0
                ),
                "breakouts": sum(
                    1
                    for row in evidence
                    if family_of(str(row.get("title") or "")) == family
                ),
            }
        )

    families.sort(key=lambda item: (-item["breakouts"], -item["lift"]))
    return families


def human(value: float | None) -> str:
    if value is None:
        return "n/a"
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 1_000:
        return f"{value / 1_000:.0f}k"
    return f"{value:.0f}"


def explain(item: dict) -> str:
    parts = [f"{human(item['median_views'])} median views over {item['videos']} videos"]
    if item.get("p90_views"):
        parts.append(f"p90 {human(item['p90_views'])}")
    if item.get("top_channel_share") is not None:
        parts.append(f"top channel holds {item['top_channel_share']:.0%}")
    if item["breakout_count"]:
        detail = f"{item['breakout_count']} small-channel breakout"
        detail += "s" if item["breakout_count"] > 1 else ""
        if item.get("best_breakout_multiple"):
            detail += f", best {item['best_breakout_multiple']:.0f}x subs"
        parts.append(detail)
    else:
        parts.append("no small-channel breakout in this sample")
    if item.get("thin_sample"):
        parts.append("thin sample, treat with care")
    return "; ".join(parts)


# --- breakout evidence -----------------------------------------------------
def breakout_evidence(markdown: str, harvest_path: Path | None) -> list[dict]:
    """Breakout rows plus the YouTube id, matched on exact title + channel."""
    breakouts = _breakout_rows(markdown)
    if not breakouts:
        return []
    topics = [row["topic"] for row in _topic_rows(markdown)]

    wanted = {(_normalise(row["title"]), _normalise(row["channel"])) for row in breakouts}
    index: dict[tuple[str, str], str] = {}
    harvest = Path(harvest_path) if harvest_path is not None else None
    if harvest is not None and harvest.is_file():
        with harvest.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                key = (
                    _normalise(str(row.get("title") or "")),
                    _normalise(str(row.get("channel") or "")),
                )
                video_id = row.get("id")
                if key in wanted and video_id and key not in index:
                    index[key] = str(video_id)

    evidence: list[dict] = []
    for row in breakouts:
        key = (_normalise(row["title"]), _normalise(row["channel"]))
        evidence.append(
            {
                **row,
                "topic": match_topic(row["title"] or row["video"], topics),
                "family": family_of(row["title"] or row["video"]),
                "id": index.get(key),
            }
        )
    return evidence


# --- digest ----------------------------------------------------------------
def build_digest(
    ranked: list[dict],
    evidence: list[dict],
    warning: str | None,
    source_report: Path | str | None,
    today: dt.date | None,
    harvest_age_days: float | None = None,
    families: list[dict] | None = None,
) -> str:
    """Markdown digest, never more than 45 lines and never raw JSON."""
    day = today or dt.date.today()
    lines = [f"# Scout digest — {day.isoformat()}", ""]
    lines.append(f"Source: {source_report if source_report is not None else 'none'}")
    lines.append(
        "Harvest age: n/a"
        if harvest_age_days is None
        else f"Harvest age: {harvest_age_days:.1f} days"
    )
    if warning:
        lines.append(f"Warning: {warning}")

    lines.extend(["", "## Top topics", ""])
    lines.append("| # | topic | median views | top-channel share | breakouts |")
    lines.append("|---|---|---|---|---|")
    for position, item in enumerate(ranked[:MAX_TOPICS], start=1):
        share = item.get("top_channel_share")
        share_text = "n/a" if share is None else f"{share:.0%}"
        lines.append(
            f"| {position} | {item['topic']} | {human(item['median_views'])} | "
            f"{share_text} | {item['breakout_count']} |"
        )

    lines.extend(["", "## Title patterns (long-form only)", ""])
    if families:
        lines.append("| family | videos | median views | lift | breakouts |")
        lines.append("|---|---|---|---|---|")
        for item in families:
            lines.append(
                f"| {item['family']} | {item['n']} | {human(item['median_views'])} | "
                f"{item['lift']:.1f}x | {item['breakouts']} |"
            )
    else:
        lines.append("No long-form harvest rows; run `studio scout --run` to collect some.")

    rows = sorted(evidence, key=lambda row: row["multiple"], reverse=True)[:MAX_BREAKOUTS]
    lines.extend(["", f"## Breakouts (top {len(rows)} by subscriber multiple)", ""])
    for row in rows:
        video_id = row.get("id") or "n/a"
        topic = row.get("topic") or "unmatched"
        if topic == "unmatched" and row.get("family"):
            topic = row["family"]
        lines.append(
            f"- {video_id} | {row['channel']} ({human(row['subs'])}) | "
            f"{human(row['views'])} views | {row['multiple']:.0f}x subs | "
            f"{topic} | {row['title']}"
        )

    if len(lines) > MAX_DIGEST_LINES:  # safety net; breakout rows are last
        lines = lines[:MAX_DIGEST_LINES]
    return "\n".join(lines).rstrip() + "\n"


# --- scanning --------------------------------------------------------------
def run_scan(root: Path, python: str = sys.executable) -> int:
    """Run the ported scanner in `root`; returns its exit code."""
    root = Path(root)
    completed = subprocess.run(
        [
            python,
            str(root / "tools" / "niche-scan" / "niche_scan.py"),
            "--out",
            str(root / "research"),
            "--cache",
            str(root / ".cache" / "niche-scan"),
            "--quiet",
        ],
        cwd=root,
        check=False,
    )
    return completed.returncode


@dataclass(frozen=True)
class ScoutResult:
    source_report: Path | None
    digest_path: Path | None
    ranked: list[dict]
    evidence: list[dict]
    warning: str | None
    harvest_age_days: float | None
    message: str
    families: list[dict] = field(default_factory=list)


def display_path(path: Path, root: Path) -> str:
    """Project-relative path when inside `root`, else the path as given."""
    try:
        return str(Path(path).resolve().relative_to(Path(root).resolve()))
    except ValueError:
        return str(path)


def scout(root: Path, run: bool = False, today: dt.date | None = None) -> ScoutResult:
    """Rank the newest report under `root`, attach evidence and write the digest."""
    root = Path(root)
    day = today or dt.date.today()
    research_dir = root / "research"
    cache_dir = root / ".cache" / "niche-scan"

    if run:
        code = run_scan(root)
        if code != 0:
            raise RuntimeError(
                f"niche scan failed with exit code {code}; see its output above, "
                "then retry `studio scout --report-only`"
            )

    age = harvest_age_days(cache_dir, today=day)
    warning = freshness_warning(age)
    report = newest_report(research_dir)
    if report is None:
        return ScoutResult(
            source_report=None,
            digest_path=None,
            ranked=[],
            evidence=[],
            warning=warning,
            harvest_age_days=age,
            message=(
                f"no niche-scan report in {display_path(research_dir, root)}; "
                "run `studio scout --run` to collect one"
            ),
        )

    markdown = report.read_text(encoding="utf-8")
    ranked = rank(markdown)
    if not ranked:
        return ScoutResult(
            source_report=report,
            digest_path=None,
            ranked=[],
            evidence=[],
            warning=warning,
            harvest_age_days=age,
            message=(
                f"no rankable topic table in {report.name}; "
                "run `studio scout --run` to rebuild the report"
            ),
        )

    for item in ranked:
        item["rationale"] = explain(item)
    harvest = newest_harvest(cache_dir)
    evidence = breakout_evidence(markdown, harvest)
    families = family_rank(harvest, evidence)

    digest = build_digest(
        ranked,
        evidence,
        warning,
        display_path(report, root),
        day,
        age,
        families,
    )
    out_dir = root / DIGEST_DIR / day.isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)
    digest_path = out_dir / "00_digest.md"
    digest_path.write_text(digest, encoding="utf-8")

    return ScoutResult(
        source_report=report,
        digest_path=digest_path,
        ranked=ranked,
        evidence=evidence,
        warning=warning,
        harvest_age_days=age,
        message=f"digest written: {display_path(digest_path, root)}",
        families=families,
    )

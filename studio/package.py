"""YouTube packaging for a finished production (`studio package <slug>`).

Reads the timeline, script, concepts and sources of a production; writes
upload-ready packaging into `productions/<slug>/10_package/`. Nothing here
touches the network except the two routed model calls (generation, judging),
and nothing here uploads anything.

Tiers:
  0  SRT writing, niche-index statistics, feature extraction, ranking, music
     and ambience credits (`assets/music/catalog.json` + the SFX README)
  1  title/description/hashtag generation (role `packager`) and title judging
     (role `fact_checker`) through `studio.llm.complete`
"""

from __future__ import annotations

import difflib
import json
import math
import re
import shutil
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from . import formats, llm, media, paths

PACKAGE_DIR = "10_package"
CHAPTERS_MIN = 3
CHAPTER_MIN_SECONDS = 10.0

# --- niche index -------------------------------------------------------------
SHORTS_MAX_SECONDS = 180.0
MIN_TOKEN_COUNT = 5  # a token needs this many titles before it can earn overlap
MIN_TOKEN_LENGTH = 2
MAX_TOKEN_LENGTH = 30

STOPWORDS = frozenset(
    """
    a about above after again against all am an and any are aren't as at be
    because been before being below between both but by can can't cannot could
    couldn't did didn't do does doesn't doing don't down during each few for
    from further had hadn't has hasn't have haven't having he he'd he'll he's
    her here here's hers herself him himself his how how's i i'd i'll i'm i've
    if in into is isn't it it's its itself let's me more most mustn't my myself
    no nor not of off on once only or other ought our ours ourselves out over
    own same shan't she she'd she'll she's should shouldn't so some such than
    that that's the their theirs them themselves then there there's these they
    they'd they'll they're they've this those through to too under until up
    very was wasn't we we'd we'll we're we've were weren't what what's when
    when's where where's which while who who's whom why why's will with won't
    would wouldn't you you'd you'll you're you've your yours yourself
    yourselves the and for are but not you all can had her was one our out
    has have him his how its may new now old see two way who did get let say
    she too use
    """.split()
)

BANNED_FALLBACK = [
    "you won't believe",
    "you wont believe",
    "insane",
    "shocking",
    "gone wrong",
    "!!!",
    "must watch",
    "mind blowing",
    "mind-blowing",
    "cursed",
    "exposed",
    "nobody expected",
    "clickbait",
]

DEFAULT_WEIGHTS = {
    "judge": 0.45,
    "niche_overlap": 0.25,
    "front_loaded": 0.15,
    "short_title": 0.15,
    "banned_hit": -0.5,
    "duplicate_of_hook": -0.3,
}


# --- config ------------------------------------------------------------------


class PackageConfig(BaseModel):
    """`config/packaging.yaml`, validated."""

    model_config = ConfigDict(extra="forbid")

    weights: dict[str, float] = Field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    short_title_max_chars: int = 50
    max_title_chars: int = 60
    banned_phrases: list[str] = Field(default_factory=lambda: list(BANNED_FALLBACK))
    niche_scan_dir: str | None = None
    # Which spelling the channel writes in. The generator is told to follow it
    # and the description is checked against the script for drift.
    spelling: Literal["us", "uk"] = "us"

    def weight(self, name: str) -> float:
        return float(self.weights.get(name, DEFAULT_WEIGHTS[name]))


def load_config(path: Path | None = None) -> PackageConfig:
    config_path = Path(path) if path is not None else paths.CONFIG_DIR / "packaging.yaml"
    if not config_path.exists():
        return PackageConfig()
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    weights = {**DEFAULT_WEIGHTS, **(raw.get("weights") or {})}
    return PackageConfig(
        weights={key: float(value) for key, value in weights.items()},
        short_title_max_chars=int(raw.get("short_title_max_chars") or 50),
        max_title_chars=int(raw.get("max_title_chars") or 60),
        banned_phrases=[str(item) for item in (raw.get("banned_phrases") or BANNED_FALLBACK)],
        niche_scan_dir=raw.get("niche_scan_dir"),
        spelling=str(raw.get("spelling") or "us").lower(),
    )


# --- channel identity --------------------------------------------------------


class Channel(BaseModel):
    """`config/channel.yaml`: the one place the channel's name and line live."""

    model_config = ConfigDict(extra="ignore")

    name: str = "Lever Theory"
    handle: str = "@LeverTheory"
    tagline: str = "Find the hidden lever."
    format: str = "multi-niche long-form explainers"


def load_channel(path: Path | None = None) -> Channel:
    channel_path = Path(path) if path is not None else paths.CONFIG_DIR / "channel.yaml"
    if not channel_path.exists():
        return Channel()
    raw = yaml.safe_load(channel_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return Channel()
    known = {
        name: str(raw[name]).strip()
        for name in Channel.model_fields
        if str(raw.get(name) or "").strip()
    }
    return Channel(**known)


# --- the lane -----------------------------------------------------------------
#
# `config/channel.yaml` `lane:` block: the one channel the studio publishes to, its
# promise, and the two rules that follow from the 2026-11-28 audit
# (research/channel-audit/FINDINGS.md). The checks below only report; they never
# rewrite a title. `scripts/check_packaging.py` and `scripts/check_lane.py` are thin
# CLIs over them, and `studio make` / the web API import the same functions.

SECOND_PERSON_RE = re.compile(r"\byou(?:r|rs|re|ll|ve|d)?\b")
LANE_VOICE_SECOND_PERSON = "second-person"


class LongFormRule(BaseModel):
    """How a long video earns its place: it expands a Short that beat the median."""

    model_config = ConfigDict(extra="ignore")

    rule: str = "expand-a-winner"
    beat: str = "median"
    stats_file: str = "research/channel-audit/public/videos.json"
    stats_max_age_days: int = 7


class Lane(BaseModel):
    """The `lane:` block of `config/channel.yaml`."""

    model_config = ConfigDict(extra="ignore")

    id: str
    promise: str = ""
    primary_format: str = "short"
    premise_voice: str = LANE_VOICE_SECOND_PERSON
    long_form: LongFormRule = Field(default_factory=LongFormRule)
    reach_risk_terms: list[str] = Field(default_factory=list)
    film_styles: list[str] = Field(default_factory=list)


def load_lane(path: Path | None = None) -> Lane | None:
    """The lane, or None when `config/channel.yaml` has no `lane:` block.

    None means every lane check is skipped; the rest of the studio keeps working.
    """
    channel_path = Path(path) if path is not None else paths.CONFIG_DIR / "channel.yaml"
    if not channel_path.exists():
        return None
    raw = yaml.safe_load(channel_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return None
    block = raw.get("lane")
    if not isinstance(block, dict) or not str(block.get("id") or "").strip():
        return None
    return Lane(**block)


RuleStatus = Literal["PASS", "WARN", "FAIL", "SKIP", "OVERRIDDEN"]
SUBJECT_PROMPT = "Say what the video is about (1-3 words) first."


class RuleResult(BaseModel):
    rule: str
    status: RuleStatus
    message: str


def verdict(results: Iterable[RuleResult]) -> str:
    """One word for the whole run: FAIL, OVERRIDDEN, WARN, SKIP or PASS."""
    statuses = {row.status for row in results}
    for name in ("FAIL", "OVERRIDDEN", "WARN", "PASS"):
        if name in statuses:
            return name
    return "SKIP"


def split_terms(value: str | Iterable[str] | None) -> list[str]:
    """`"lottery, powerball"`, `["lottery"]` or None -> a clean list of terms."""
    if value is None:
        return []
    items = [value] if isinstance(value, str) else list(value)
    terms: list[str] = []
    for item in items:
        for part in str(item).split(","):
            cleaned = " ".join(part.split()).strip()
            if cleaned and cleaned not in terms:
                terms.append(cleaned)
    return terms


def _term_pattern(term: str) -> re.Pattern[str] | None:
    """Whole words, case-insensitive, plural `s`/`es` allowed on the last word."""
    words = _norm_tokens(term)
    if not words:
        return None
    escaped = [re.escape(word) for word in words]
    escaped[-1] = f"{escaped[-1]}(?:s|es)?"
    return re.compile(rf"\b{' '.join(escaped)}\b")


def matching_terms(terms: Iterable[str], text: str) -> list[str]:
    """The subject terms that appear in `text` (markup and punctuation ignored)."""
    haystack = _norm_text(text)
    if not haystack:
        return []
    found: list[str] = []
    for term in terms:
        pattern = _term_pattern(term)
        if pattern is not None and pattern.search(haystack):
            found.append(term)
    return found


def quote_list(items: Iterable[str]) -> str:
    rows = [f'"{item}"' for item in items]
    if len(rows) <= 1:
        return "".join(rows)
    return ", ".join(rows[:-1]) + " or " + rows[-1]


def production_style(root: Path, slug: str) -> str | None:
    """The style recorded in `conductor.json`, or None for a pre-conductor production."""
    path = Path(root) / "productions" / slug / "conductor.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    style = data.get("style") if isinstance(data, dict) else None
    return str(style) if style else None


FORMAT_ALIASES = {
    "landscape": "long",
    "portrait": "short",
    "long": "long",
    "short": "short",
}

# Where a production may record its own format, in priority order. A legacy
# production (the lottery) has no conductor.json, but its package does say
# "landscape", so it is a long video, not a Short.
FORMAT_FILES = ("conductor.json", f"{PACKAGE_DIR}/package.json", "04_timeline.json", "timeline.json")


def _json_dict(path: Path) -> dict[str, Any] | None:
    """One json object, or None when the file is missing, broken or not an object."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def normalise_format(value: Any) -> str | None:
    """`landscape` -> `long`, `portrait` -> `short`; anything else verbatim."""
    name = str(value or "").strip().lower()
    if not name:
        return None
    return FORMAT_ALIASES.get(name, name)


def production_format(root: Path, slug: str) -> str | None:
    """The format the production itself records, or None when it records none.

    `conductor.json` wins, then `10_package/package.json`, then the timeline.
    None means the caller has to fall back to the lane default.
    """
    prod = Path(root) / "productions" / slug
    for relative in FORMAT_FILES:
        data = _json_dict(prod / relative)
        if data is None:
            continue
        name = normalise_format(data.get("format"))
        if name:
            return name
    return None


def read_subject(root: Path, slug: str) -> list[str]:
    """`productions/<slug>/subject.json` -> `subject_terms` (empty when absent)."""
    path = Path(root) / "productions" / slug / "subject.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    return split_terms(data.get("subject_terms"))


def package_title(prod: Path) -> str | None:
    """`10_package/package.json`: the chosen title, else rank 1, else the first title."""
    try:
        data = json.loads((Path(prod) / PACKAGE_DIR / "package.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    chosen = data.get("chosen_title")
    if isinstance(chosen, str) and chosen.strip():
        return chosen.strip()
    rows = [row for row in (data.get("titles") or []) if isinstance(row, dict)]
    ranked = sorted(rows, key=lambda row: row.get("rank") or 99)
    for row in ranked:
        title = row.get("title")
        if isinstance(title, str) and title.strip():
            return title.strip()
    return None


THUMB_NON_TEXT_KEYS = frozenset(
    {"layout", "ground", "type", "style", "template", "color", "colour", "font", "id"}
)


def _string_values(value: Any, *, skip_keys: frozenset[str] = frozenset()) -> list[str]:
    """Every string inside a thumbnail json that a viewer could read, in file order.

    Keys in `skip_keys` (layout, ground, type, ...) describe the design, not the
    words on the picture, so they are dropped. Numbers are dropped too: an odds
    figure is drawn by the renderer, not typed as thumbnail text.
    """
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [
            text
            for key, item in value.items()
            if str(key).strip().lower() not in skip_keys
            for text in _string_values(item, skip_keys=skip_keys)
        ]
    if isinstance(value, list):
        return [text for item in value for text in _string_values(item, skip_keys=skip_keys)]
    return []


def thumbnail_json_files(prod: Path) -> list[Path]:
    folder = Path(prod) / PACKAGE_DIR / "thumbnails"
    if not folder.is_dir():
        return []
    return sorted(path for path in folder.glob("*.json") if path.is_file())


def thumbnail_variants(prod: Path) -> list[dict[str, Any]]:
    """One row per thumbnail json: `{file, text, subject_drawn}`.

    Each variant is separate on purpose: any of them could be the one posted, so a
    subject in one file never covers a blank one in another.
    """
    variants: list[dict[str, Any]] = []
    for path in thumbnail_json_files(prod):
        payload = _json_dict(path)
        if payload is None:
            continue
        words = _string_values(payload, skip_keys=THUMB_NON_TEXT_KEYS)
        drawn = payload.get("subject_drawn")
        variants.append(
            {
                "file": path.name,
                "text": " ".join(" ".join(words).split()),
                "subject_drawn": drawn.strip()
                if isinstance(drawn, str) and drawn.strip()
                else "",
            }
        )
    return variants


def thumbnail_text(prod: Path) -> str | None:
    """Every viewer-visible string in every thumbnail json, joined; None when empty."""
    texts = [row["text"] for row in thumbnail_variants(prod) if row["text"]]
    joined = " ".join(" ".join(texts).split())
    return joined or None


LANE_ABSENT = (
    "config/channel.yaml has no lane block, so this rule is skipped and nothing is blocked."
)


def _lane_absent(rules: Iterable[str]) -> list[RuleResult]:
    """Every lane rule SKIPs when the channel has no lane: today's behaviour, unchanged."""
    return [RuleResult(rule=rule, status="SKIP", message=LANE_ABSENT) for rule in rules]


def check_packaging(
    root: Path,
    slug: str,
    *,
    title: str | None = None,
    thumb_text: str | None = None,
    subject: str | Iterable[str] | None = None,
    fmt: str | None = None,
    lane: Lane | None = None,
) -> list[RuleResult]:
    """P1-P5 for one production's packaging. Reports; never rewrites."""
    root = Path(root)
    prod = root / "productions" / slug
    lane = lane if lane is not None else load_lane(root / "config" / "channel.yaml")
    if lane is None:
        return _lane_absent(("P1", "P2", "P3", "P4", "P5"))
    results: list[RuleResult] = []

    terms = split_terms(subject) or read_subject(root, slug)
    chosen_title = (title or "").strip() or package_title(prod) or ""
    displayed_thumb = (thumb_text or "").strip() or (thumbnail_text(prod) or "")
    recorded_format = production_format(root, slug)
    format_name = (fmt or recorded_format or (lane.primary_format if lane else "short")).strip()

    # P1: the title names the subject.
    if not terms:
        results.append(RuleResult(rule="P1", status="FAIL", message=SUBJECT_PROMPT))
    elif not chosen_title:
        results.append(
            RuleResult(
                rule="P1",
                status="FAIL",
                message=f"No title to check yet. The title must name the subject: {quote_list(terms)}.",
            )
        )
    else:
        hits = matching_terms(terms, chosen_title)
        if hits:
            results.append(
                RuleResult(
                    rule="P1",
                    status="PASS",
                    message=f'The title names the subject ({hits[0]}): "{chosen_title}".',
                )
            )
        else:
            results.append(
                RuleResult(
                    rule="P1",
                    status="FAIL",
                    message=(
                        f'The title "{chosen_title}" never says what the video is about. '
                        f"Put the subject in the title: {quote_list(terms)}."
                    ),
                )
            )

    # P2: every thumbnail variant (or its declared drawing) names the subject.
    # Each json is checked on its own: any variant could be the one posted, so a
    # subject in one file never covers a blank one in another.
    variants = thumbnail_variants(prod)
    if not terms:
        results.append(
            RuleResult(
                rule="P2",
                status="SKIP",
                message="No subject words to check the thumbnail text against.",
            )
        )
    else:
        checks: list[tuple[str, str, str]] = [
            (row["file"], row["text"], row["subject_drawn"]) for row in variants
        ]
        if (thumb_text or "").strip():
            checks.append(("--thumb-text", displayed_thumb, ""))
        if not checks:
            results.append(
                RuleResult(
                    rule="P2",
                    status="SKIP",
                    message="No thumbnail text has been written yet, so there is nothing to check.",
                )
            )
        elif not any(text or drawn for _, text, drawn in checks):
            results.append(
                RuleResult(
                    rule="P2",
                    status="SKIP",
                    message="The thumbnail json files carry no text, so there is nothing to check.",
                )
            )
        else:
            failed: list[tuple[str, str]] = []
            passed: list[tuple[str, str, str]] = []
            for name, text, drawn in checks:
                drawn_hits = matching_terms(terms, drawn)
                text_hits = matching_terms(terms, text)
                if drawn_hits:
                    passed.append((name, drawn_hits[0], "subject_drawn"))
                elif text_hits:
                    passed.append((name, text_hits[0], "text"))
                else:
                    failed.append((name, text))
            if failed:
                listed = "; ".join(f'{name} ("{text}")' for name, text in failed)
                results.append(
                    RuleResult(
                        rule="P2",
                        status="FAIL",
                        message=(
                            f"These thumbnails never say what the video is about: {listed}. "
                            f"Any variant could be the one posted, so each needs the subject "
                            f"({quote_list(terms)}) in its own text or its own subject_drawn."
                        ),
                    )
                )
            else:
                name, hit, via = passed[0]
                first = (
                    f'The thumbnail json declares subject_drawn "{hit}", so the picture '
                    "names the subject."
                    if via == "subject_drawn"
                    else f"The thumbnail text names the subject ({hit})."
                )
                if len(checks) == 1:
                    results.append(RuleResult(rule="P2", status="PASS", message=first))
                else:
                    results.append(
                        RuleResult(
                            rule="P2",
                            status="PASS",
                            message=(
                                f"{first} All {len(checks)} thumbnail variants name the "
                                f"subject, {name} included."
                            ),
                        )
                    )

    # P3: a Short title speaks to the viewer.
    second_person = bool(lane and lane.premise_voice == LANE_VOICE_SECOND_PERSON)
    guessed = not (fmt or "").strip() and recorded_format is None
    guess_note = (
        f" The format was a guess: {slug!r} records none, so the lane default "
        f"({format_name}) was used. Add conductor.json or a package.json format."
        if guessed and format_name == "short"
        else ""
    )
    if format_name != "short" or not second_person:
        results.append(
            RuleResult(
                rule="P3",
                status="SKIP",
                message=(
                    f"This rule only applies to Shorts on a second-person lane "
                    f"(this is a {format_name} video)."
                ),
            )
        )
    elif SECOND_PERSON_RE.search(_norm_text(chosen_title)):
        results.append(
            RuleResult(
                rule="P3",
                status="PASS",
                message=f"The Short title speaks to the viewer.{guess_note}",
            )
        )
    else:
        results.append(
            RuleResult(
                rule="P3",
                status="WARN",
                message=(
                    f'The Short title "{chosen_title}" does not address the viewer. '
                    'Put the viewer in it ("you", "your").'
                    f"{guess_note}"
                ),
            )
        )

    # P4: reach-risk words.
    risk_terms = lane.reach_risk_terms if lane else []
    risk_hits: list[tuple[str, str]] = []
    for where, text in (
        ("title", chosen_title),
        ("thumbnail text", displayed_thumb),
        ("subject words", ", ".join(terms)),
    ):
        for hit in matching_terms(risk_terms, text):
            if (hit, where) not in risk_hits:
                risk_hits.append((hit, where))
    if not risk_terms:
        results.append(
            RuleResult(rule="P4", status="SKIP", message="No reach-risk words are configured.")
        )
    elif risk_hits:
        listed = ", ".join(f'"{hit}" ({where})' for hit, where in risk_hits)
        results.append(
            RuleResult(
                rule="P4",
                status="WARN",
                message=f"YouTube may show this to fewer people because of {listed}.",
            )
        )
    else:
        results.append(
            RuleResult(rule="P4", status="PASS", message="No reach-risk words in the packaging.")
        )

    # P5: the production's style is one the lane allows.
    style = production_style(root, slug)
    if not lane or not lane.film_styles:
        results.append(
            RuleResult(rule="P5", status="SKIP", message="The lane allows any approved style.")
        )
    elif style is None:
        results.append(
            RuleResult(
                rule="P5",
                status="SKIP",
                message="This production has no recorded style, so the lane cannot check it.",
            )
        )
    elif style in lane.film_styles:
        results.append(
            RuleResult(rule="P5", status="PASS", message=f"The style {style!r} is in the lane.")
        )
    else:
        results.append(
            RuleResult(
                rule="P5",
                status="WARN",
                message=(
                    f"The style {style!r} is not a lane style "
                    f"({', '.join(lane.film_styles)}). One look per channel keeps the lane readable."
                ),
            )
        )
    return results


# --- channel statistics -------------------------------------------------------

STATS_PULL_HINT = "Run `studio channel-stats` to refresh the channel numbers."


def stats_path(root: Path, lane: Lane | None) -> Path:
    rel = lane.long_form.stats_file if lane else LongFormRule().stats_file
    return Path(root) / rel


def read_stats(path: Path) -> list[dict[str, Any]]:
    """`videos.json` as a list of rows; an empty list when it is missing or broken."""
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [row for row in payload if isinstance(row, dict)] if isinstance(payload, list) else []


def stats_age_days(path: Path) -> int | None:
    """Whole days since the stats file was written; None when the file is missing."""
    try:
        written = Path(path).stat().st_mtime
    except OSError:
        return None
    return max(0, int((time.time() - written) // 86400))


def stats_stale(path: Path, lane: Lane | None) -> bool:
    age = stats_age_days(path)
    limit = lane.long_form.stats_max_age_days if lane else LongFormRule().stats_max_age_days
    return age is None or age > limit


def shorts_from_rows(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """`[{id, title, views}]` for every Short with a view count, in file order."""
    shorts: list[dict[str, Any]] = []
    for row in rows:
        if str(row.get("tab") or "").strip().lower() != "short":
            continue
        views = row.get("view_count")
        if not isinstance(views, int):
            continue
        shorts.append(
            {
                "id": str(row.get("id") or ""),
                "title": str(row.get("title") or ""),
                "views": views,
            }
        )
    return shorts


def short_median(rows: Iterable[dict[str, Any]]) -> float | None:
    views = [row["views"] for row in shorts_from_rows(rows)]
    return float(statistics.median(views)) if views else None


def shorts_table(root: Path, lane: Lane | None = None) -> dict[str, Any]:
    """Everything the browser needs to offer a winner as the basis of a long video."""
    root = Path(root)
    lane = lane if lane is not None else load_lane(root / "config" / "channel.yaml")
    path = stats_path(root, lane)
    rows = read_stats(path)
    median = short_median(rows)
    age = stats_age_days(path)
    shorts = [
        {**row, "beats_median": median is not None and row["views"] > median}
        for row in shorts_from_rows(rows)
    ]
    return {
        "median": median,
        "file_age_days": age,
        "stale": stats_stale(path, lane),
        "shorts": shorts,
    }


def check_lane(
    root: Path,
    *,
    topic: str,
    subject: str | Iterable[str] | None = None,
    fmt: str = "short",
    from_short: str | None = None,
    override: str | None = None,
    lane: Lane | None = None,
) -> list[RuleResult]:
    """L1-L3 for one proposed video. Reports; never rewrites the topic."""
    root = Path(root)
    lane = lane if lane is not None else load_lane(root / "config" / "channel.yaml")
    if lane is None:
        return _lane_absent(("L1", "L2", "L3"))
    terms = split_terms(subject)
    topic = " ".join(str(topic or "").split())
    results: list[RuleResult] = []

    # L1: a long video must expand a Short that beat the median.
    if fmt != "long":
        results.append(
            RuleResult(rule="L1", status="SKIP", message="A Short needs no winning Short behind it.")
        )
    else:
        path = stats_path(root, lane)
        rows = read_stats(path)
        shorts = shorts_from_rows(rows)
        median = short_median(rows)
        age = stats_age_days(path)
        if not rows or median is None:
            results.append(
                RuleResult(
                    rule="L1",
                    status="FAIL",
                    message=(
                        f"The channel numbers are missing or have no Shorts in them. {STATS_PULL_HINT}"
                    ),
                )
            )
        elif stats_stale(path, lane):
            limit = lane.long_form.stats_max_age_days if lane else LongFormRule().stats_max_age_days
            results.append(
                RuleResult(
                    rule="L1",
                    status="FAIL",
                    message=(
                        f"The channel numbers are {age} days old (limit {limit}). "
                        f"A long video must expand a Short that still beats the median. {STATS_PULL_HINT}"
                    ),
                )
            )
        elif not (from_short or "").strip():
            results.append(
                RuleResult(
                    rule="L1",
                    status="FAIL",
                    message=(
                        f"A long video must expand a Short that beat the median of {median:g} views. "
                        "Name it with --from-short <video id>."
                    ),
                )
            )
        else:
            wanted = from_short.strip()
            match = next((row for row in shorts if row["id"] == wanted), None)
            if match is None:
                results.append(
                    RuleResult(
                        rule="L1",
                        status="FAIL",
                        message=(
                            f"No Short with id {wanted!r} in the channel numbers. "
                            f"Pick one of the Shorts above the median of {median:g} views."
                        ),
                    )
                )
            elif match["views"] <= median:
                results.append(
                    RuleResult(
                        rule="L1",
                        status="FAIL",
                        message=(
                            f'"{match["title"]}" has {match["views"]} views and the median is '
                            f"{median:g}. Pick a Short that beat the median."
                        ),
                    )
                )
            else:
                results.append(
                    RuleResult(
                        rule="L1",
                        status="PASS",
                        message=(
                            f'"{match["title"]}" has {match["views"]} views, above the median of '
                            f"{median:g}. The long video expands it."
                        ),
                    )
                )

    # L2: reach-risk words.
    risk_terms = lane.reach_risk_terms if lane else []
    used = matching_terms(risk_terms, " ".join([topic, ", ".join(terms)]))
    if not risk_terms:
        results.append(
            RuleResult(rule="L2", status="SKIP", message="No reach-risk words are configured.")
        )
    elif used:
        results.append(
            RuleResult(
                rule="L2",
                status="WARN",
                message=(
                    f"The topic uses {quote_list(used)}, which YouTube may show to fewer people. "
                    "Write it another way if you can."
                ),
            )
        )
    else:
        results.append(
            RuleResult(rule="L2", status="PASS", message="No reach-risk words in the topic.")
        )

    # L3: a Short speaks to the viewer.
    second_person = bool(lane and lane.premise_voice == LANE_VOICE_SECOND_PERSON)
    if fmt != "short" or not second_person:
        results.append(
            RuleResult(
                rule="L3",
                status="SKIP",
                message="Only Shorts on a second-person lane need to address the viewer.",
            )
        )
    elif SECOND_PERSON_RE.search(_norm_text(topic)):
        results.append(RuleResult(rule="L3", status="PASS", message="The topic speaks to the viewer."))
    else:
        results.append(
            RuleResult(
                rule="L3",
                status="WARN",
                message=(
                    f'The topic "{topic}" does not address the viewer. '
                    'Start it with the viewer ("What if you ...").'
                ),
            )
        )

    reason = " ".join(str(override or "").split())
    if override is not None and override.strip():
        if len(reason) < 10:
            results.append(
                RuleResult(
                    rule="OVERRIDE",
                    status="WARN",
                    message=(
                        f"The override reason {reason!r} is too short (10 characters minimum), "
                        "so it was ignored."
                    ),
                )
            )
        else:
            results = [
                RuleResult(
                    rule=row.rule,
                    status="OVERRIDDEN",
                    message=f"Overridden: {row.message} Reason: {reason}",
                )
                if row.status == "FAIL"
                else row
                for row in results
            ]
    return results


# --- text helpers ------------------------------------------------------------


DASHES = "\u2013\u2014"  # en dash, em dash: banned wherever the audience sees them
_DASH_RE = re.compile(f"[{DASHES}]")


def clean_dashes(text: str) -> str:
    """Replace en/em dashes with a comma, the punctuation rule in BRAND.md."""
    cleaned = re.sub(r"[ \t]*[\u2013\u2014][ \t]*", ", ", str(text))
    cleaned = re.sub(r",[ \t]*,+", ",", cleaned)
    cleaned = re.sub(r",[ \t]*([.!?;:])", r"\1", cleaned)
    return cleaned


def dash_errors(text: str, label: str = "text") -> list[str]:
    """Human-readable failures for a banned dash still present in `text`."""
    if _DASH_RE.search(str(text)):
        return [f"{label} still contains an en dash or em dash: {str(text)[:80]!r}"]
    return []


def _norm_tokens(text: str) -> list[str]:
    """Lowercase alphanumeric tokens, punctuation dropped."""
    return re.findall(r"[a-z0-9']+", str(text).lower())


def _norm_text(text: str) -> str:
    return " ".join(token.strip("'") for token in _norm_tokens(text))


def _content_tokens(text: str) -> list[str]:
    return [token for token in _norm_tokens(text) if token not in STOPWORDS]


def _title_tokens(text: str) -> list[str]:
    """Unigrams plus bigrams of the content words, for niche matching."""
    words = [word for word in _norm_tokens(text) if word not in STOPWORDS]
    tokens = list(words)
    tokens += [f"{first} {second}" for first, second in zip(words, words[1:])]
    return [token for token in tokens if MIN_TOKEN_LENGTH <= len(token) <= MAX_TOKEN_LENGTH]


# --- SRT ---------------------------------------------------------------------


@dataclass(frozen=True)
class Cue:
    index: int
    start: float
    end: float
    text: str


def format_timestamp(seconds: float) -> str:
    """Seconds -> `HH:MM:SS,mmm` (SRT wants a comma before the milliseconds)."""
    total_ms = int(round(max(0.0, float(seconds)) * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def build_cues(captions: Iterable[dict[str, Any]]) -> list[Cue]:
    """Ordered, overlap-clamped, zero-length-free cues from timeline captions."""
    raw: list[tuple[float, float, str]] = []
    for caption in captions or []:
        text = " ".join(str(caption.get("text") or "").split())
        if not text:
            continue
        try:
            start = max(0.0, float(caption.get("start", 0.0)))
            end = float(caption.get("end", start))
        except (TypeError, ValueError):
            continue
        raw.append((start, end, text))
    raw.sort(key=lambda item: (item[0], item[1]))

    cues: list[Cue] = []
    for position, (start, end, text) in enumerate(raw):
        if position + 1 < len(raw):
            end = min(end, raw[position + 1][0])  # a cue never overlaps the next
        if end <= start:
            continue  # zero-length after clamping
        cues.append(Cue(index=len(cues) + 1, start=start, end=end, text=text))
    return cues


def write_srt(captions: Iterable[dict[str, Any]], path: Path) -> list[Cue]:
    """Write standard SRT for `captions`. Returns the cues actually written."""
    cues = build_cues(captions)
    blocks = [
        f"{cue.index}\n{format_timestamp(cue.start)} --> {format_timestamp(cue.end)}\n{cue.text}"
        for cue in cues
    ]
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(blocks) + ("\n" if blocks else ""), encoding="utf-8")
    return cues


def build_srt_from_script(timeline: dict[str, Any], script: dict[str, Any]) -> list[str]:
    """QA check: the caption stream must transcribe the script exactly.

    Returns a list of human-readable mismatches. An empty list means the SRT
    text and the script text agree word for word. Never raises: a mismatch is
    reported by the caller, not treated as a crash.
    """
    caption_text = " ".join(str(c.get("text") or "") for c in (timeline.get("captions") or []))
    script_lines = [str(line.get("text") or "") for line in (script.get("lines") or [])]
    script_text = " ".join(script_lines)

    caption_tokens = _norm_tokens(caption_text)
    script_tokens = _norm_tokens(script_text)
    mismatches: list[str] = []

    if caption_tokens != script_tokens:
        position = 0
        limit = min(len(caption_tokens), len(script_tokens))
        while position < limit and caption_tokens[position] == script_tokens[position]:
            position += 1
        expected = " ".join(script_tokens[position : position + 6]) or "(end of script)"
        found = " ".join(caption_tokens[position : position + 6]) or "(end of captions)"
        mismatches.append(
            f"first difference at word {position + 1}: script has {expected!r}, "
            f"captions have {found!r}"
        )

    haystack = f" {_norm_text(caption_text)} "
    for line in script_lines:
        wanted = _norm_text(line)
        if not wanted:
            continue
        if f" {wanted} " not in haystack:
            mismatches.append(f"script line missing from captions: {line.strip()!r}")

    return mismatches


# --- niche index -------------------------------------------------------------


@dataclass(frozen=True)
class NicheRow:
    title: str
    views: int
    duration: float
    query: str = ""
    channel: str = ""


@dataclass(frozen=True)
class TokenStat:
    median_views: float
    count: int


@dataclass
class NicheIndex:
    rows: list[NicheRow] = field(default_factory=list)
    token_stats: dict[str, TokenStat] = field(default_factory=dict)
    source: str | None = None

    def top_titles(self, limit: int = 15) -> list[NicheRow]:
        return sorted(self.rows, key=lambda row: row.views, reverse=True)[:limit]

    def __bool__(self) -> bool:
        return bool(self.rows)


def _is_kept(title: str, duration: float) -> bool:
    """Shorts-ish (a real duration up to 180 s) or what-if-ish by title."""
    return "what if" in title.lower() or 0 < duration <= SHORTS_MAX_SECONDS


def load_niche(path: Path | str | None) -> NicheIndex:
    """Load a niche-scan harvest jsonl. A missing file yields an empty index."""
    if path is None:
        return NicheIndex()
    niche_path = Path(path)
    if not niche_path.exists():
        return NicheIndex()

    rows: list[NicheRow] = []
    views_by_token: dict[str, list[int]] = {}
    for raw_line in niche_path.read_text(encoding="utf-8", errors="replace").splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            record = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if not isinstance(record, dict):
            continue
        title = str(record.get("title") or "").strip()
        if not title:
            continue
        try:
            duration = float(record.get("duration") or 0.0)
            views = int(float(record.get("views") or 0))
        except (TypeError, ValueError):
            continue
        if not _is_kept(title, duration):
            continue
        rows.append(
            NicheRow(
                title=title,
                views=views,
                duration=duration,
                query=str(record.get("q") or ""),
                channel=str(record.get("channel") or ""),
            )
        )
        for token in set(_title_tokens(title)):
            views_by_token.setdefault(token, []).append(views)

    stats = {
        token: TokenStat(median_views=float(statistics.median(values)), count=len(values))
        for token, values in views_by_token.items()
    }
    return NicheIndex(rows=rows, token_stats=stats, source=str(niche_path))


def default_niche_path(config: PackageConfig, newest: bool = True) -> Path | None:
    """Newest `harvest-*.jsonl` under the configured niche-scan directory."""
    if not config.niche_scan_dir:
        return None
    directory = Path(config.niche_scan_dir).expanduser()
    if not directory.is_absolute():
        # Relative paths are relative to the repo, not to whatever directory the caller is in.
        directory = paths.ROOT / directory
    if not directory.is_dir():
        return None
    files = sorted(directory.glob("harvest-*.jsonl"))
    if not files:
        return None
    return files[-1] if newest else files[0]


@dataclass(frozen=True)
class TitleFeatures:
    title: str
    chars: int
    words: int
    front_loaded: bool
    starts_with_what_if: bool
    niche_overlap: float
    niche_overlap_raw: float
    matched_terms: list[str]
    banned_hits: list[str]
    duplicate_of_hook: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "chars": self.chars,
            "words": self.words,
            "front_loaded": self.front_loaded,
            "starts_with_what_if": self.starts_with_what_if,
            "niche_overlap": round(self.niche_overlap, 4),
            "niche_overlap_raw": round(self.niche_overlap_raw, 4),
            "matched_terms": list(self.matched_terms),
            "banned_hits": list(self.banned_hits),
            "duplicate_of_hook": self.duplicate_of_hook,
        }


def _banned_hits(title: str, banned_phrases: list[str]) -> list[str]:
    lowered = title.lower()
    return [phrase for phrase in banned_phrases if phrase and phrase.lower() in lowered]


def _key_terms(topic: str) -> list[str]:
    return [
        token
        for token in _content_tokens(topic)
        if token not in {"what", "if", "your", "you", "the"} and len(token) >= 3
    ]


def title_features(
    title: str,
    niche: NicheIndex | None,
    *,
    topic: str = "",
    hook: str = "",
    banned_phrases: list[str] | None = None,
    overlap_max: float | None = None,
) -> TitleFeatures:
    """Tier-0 features for one title.

    `niche_overlap` is the sum of log median views over matched tokens seen in
    at least `MIN_TOKEN_COUNT` niche titles. Pass `overlap_max` (the largest raw
    overlap in the candidate set) to normalise it to 0-1; without it the raw sum
    is returned in both fields.
    """
    text = " ".join(str(title).split())
    niche = niche or NicheIndex()
    matched: list[str] = []
    raw_overlap = 0.0
    for token in _title_tokens(text):
        stat = niche.token_stats.get(token)
        if stat is None or stat.count < MIN_TOKEN_COUNT:
            continue
        matched.append(token)
        raw_overlap += math.log1p(max(0.0, stat.median_views))

    if overlap_max is None:
        normalised = raw_overlap
    elif overlap_max <= 0:
        normalised = 0.0
    else:
        normalised = min(1.0, raw_overlap / overlap_max)

    lowered = text.lower()
    lead = lowered[:40]
    front_loaded = any(term in lead for term in _key_terms(topic))

    return TitleFeatures(
        title=text,
        chars=len(text),
        words=len(text.split()),
        front_loaded=front_loaded,
        starts_with_what_if=lowered.startswith("what if"),
        niche_overlap=normalised,
        niche_overlap_raw=raw_overlap,
        matched_terms=matched,
        banned_hits=_banned_hits(text, banned_phrases or BANNED_FALLBACK),
        duplicate_of_hook=bool(hook) and _norm_text(text) == _norm_text(hook),
    )


def candidate_features(
    titles: list[str],
    niche: NicheIndex | None,
    *,
    topic: str = "",
    hook: str = "",
    banned_phrases: list[str] | None = None,
) -> list[TitleFeatures]:
    """Features for a whole candidate set, with niche_overlap normalised 0-1."""
    raw = [
        title_features(
            title, niche, topic=topic, hook=hook, banned_phrases=banned_phrases
        )
        for title in titles
    ]
    overlap_max = max((features.niche_overlap_raw for features in raw), default=0.0)
    return [
        title_features(
            title, niche, topic=topic, hook=hook, banned_phrases=banned_phrases,
            overlap_max=overlap_max,
        )
        for title in titles
    ]


# --- scoring -----------------------------------------------------------------


def score_title(
    *,
    mean_judge: float,
    features: TitleFeatures,
    config: PackageConfig,
) -> float:
    """The ranking formula from the task, weights from config/packaging.yaml."""
    short = 1.0 if features.chars <= config.short_title_max_chars else 0.0
    return (
        config.weight("judge") * (mean_judge / 10.0)
        + config.weight("niche_overlap") * features.niche_overlap
        + config.weight("front_loaded") * (1.0 if features.front_loaded else 0.0)
        + config.weight("short_title") * short
        + config.weight("banned_hit") * len(features.banned_hits)
        + config.weight("duplicate_of_hook") * (1.0 if features.duplicate_of_hook else 0.0)
    )


# --- model contracts ---------------------------------------------------------


class TitleJudgement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    curiosity: int = Field(ge=1, le=10)
    clarity: int = Field(ge=1, le=10)
    accuracy: int = Field(ge=1, le=10)
    reason: str = Field(min_length=1)

    @property
    def mean(self) -> float:
        return (self.curiosity + self.clarity + self.accuracy) / 3.0


class JudgeReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titles: list[TitleJudgement] = Field(min_length=1)


PINNED_COMMENT_MAX_CHARS = 120


class PackageDraft(BaseModel):
    """The packager's JSON contract. Anything else fails validation."""

    model_config = ConfigDict(extra="forbid")

    titles: list[str] = Field(min_length=6, max_length=8)
    description: str = Field(min_length=1)
    hashtags: list[str] = Field(min_length=3, max_length=5)
    tags: list[str] = Field(min_length=10, max_length=15)
    pinned_comment: str = Field(min_length=10)

    @field_validator("titles")
    @classmethod
    def _titles_are_short(cls, value: list[str]) -> list[str]:
        cleaned = [" ".join(clean_dashes(title).split()) for title in value]
        for title in cleaned:
            if not title:
                raise ValueError("a title candidate is empty")
            if len(title) > 60:
                raise ValueError(f"title over 60 chars ({len(title)}): {title!r}")
        return cleaned

    @field_validator("description")
    @classmethod
    def _description_hook_fits(cls, value: str) -> str:
        value = clean_dashes(value)
        first = value.strip().splitlines()[0] if value.strip() else ""
        if not first:
            raise ValueError("description line 1 is the hook and cannot be empty")
        if len(first) > 100:
            raise ValueError(f"description hook is {len(first)} chars, max 100: {first!r}")
        return value.strip()

    @field_validator("tags")
    @classmethod
    def _tags_are_plain(cls, value: list[str]) -> list[str]:
        cleaned = [" ".join(clean_dashes(tag).replace("#", "").split()) for tag in value]
        cleaned = [tag for tag in cleaned if tag]
        if len(cleaned) != len(value):
            raise ValueError("a tag was empty after cleaning")
        return cleaned

    @field_validator("pinned_comment")
    @classmethod
    def _pinned_is_a_question(cls, value: str) -> str:
        cleaned = clean_dashes(value).strip()
        lowered = cleaned.lower()
        if "subscribe" in lowered:
            raise ValueError("pinned comment must not ask for a subscribe")
        if "?" not in cleaned:
            raise ValueError("pinned comment must be a question or an A/B poll")
        if len(cleaned) > PINNED_COMMENT_MAX_CHARS:
            raise ValueError(
                f"pinned comment is {len(cleaned)} chars, "
                f"max {PINNED_COMMENT_MAX_CHARS}: {cleaned!r}"
            )
        return cleaned

    @model_validator(mode="after")
    def _enforce_shorts(self, info: ValidationInfo) -> "PackageDraft":
        """Portrait: `#Shorts` present and inside the first three hashtags.

        Landscape: `#Shorts` is forbidden in hashtags, tags and the description,
        because it would make YouTube treat the upload as a Short.
        """
        seen: list[str] = []
        for raw in self.hashtags:
            tag = "#" + "".join(raw.strip().lstrip("#").split())
            if not tag.strip("#"):
                continue
            if tag.lower() not in {existing.lower() for existing in seen}:
                seen.append(tag)

        landscape = str((info.context or {}).get("format") or "").lower() == "landscape"
        if landscape:
            for field in [*seen, *self.tags, self.description]:
                if "shorts" in re.findall(r"[a-z]+", str(field).lower()):
                    raise ValueError(
                        "landscape long-form packaging must not mention #Shorts "
                        f"(found in {str(field)[:60]!r})"
                    )
            self.hashtags = seen[:5]
            return self

        position = next(
            (index for index, tag in enumerate(seen) if tag.lower() == "#shorts"), None
        )
        if position is None:
            seen.append("#Shorts")
            position = len(seen) - 1
        if position > 2:
            seen.insert(2, seen.pop(position))
        self.hashtags = seen[:5]
        return self

    @model_validator(mode="after")
    def _no_banned_dashes(self) -> "PackageDraft":
        """No en or em dash survives the cleaners (BRAND.md punctuation rule)."""
        groups = {
            "title": self.titles,
            "description": [self.description],
            "tag": self.tags,
            "pinned comment": [self.pinned_comment],
        }
        for label, values in groups.items():
            for value in values:
                errors = dash_errors(value, label)
                if errors:
                    raise ValueError("; ".join(errors))
        return self


# --- prompts -----------------------------------------------------------------


SYSTEM_PROMPT = (
    "You are the packager for a vertical YouTube Shorts channel called 'What If'. "
    "The channel states a hypothetical premise as if it were real: it never "
    "apologises for the premise and never calls it hypothetical, a thought "
    "experiment, or a simulation. You write metadata that the video itself pays "
    "off. You output one JSON object and nothing else."
)

def long_form_system_prompt(channel: Channel | None = None) -> str:
    """The landscape prompt, naming the channel from `config/channel.yaml`."""
    channel = channel or load_channel()
    return (
        f"You are the packager for a landscape long-form explainer channel called "
        f"'{channel.name}' ({channel.handle}). Its line is \"{channel.tagline}\" and its "
        f"format is {channel.format}: every episode finds the hidden lever behind "
        f"something. The channel states a hypothetical premise as if it were real: it "
        f"never apologises for the premise and never calls it hypothetical, a thought "
        f"experiment, or a simulation. You write metadata that the video itself pays "
        f"off. You output one JSON object and nothing else."
    )


def system_prompt(
    fmt: "formats.Format", channel: Channel | None = None
) -> str:
    return long_form_system_prompt(channel) if fmt.name == "landscape" else SYSTEM_PROMPT


def _concept_text(concepts: dict[str, Any]) -> str:
    selected = concepts.get("selected")
    if isinstance(selected, dict):
        parts = [str(selected.get("id") or ""), str(selected.get("description") or "")]
        return ": ".join(part for part in parts if part)
    if isinstance(selected, str):
        return selected
    return ""


def _script_text(script: dict[str, Any]) -> str:
    return "\n".join(
        f"{line.get('id', '')} {str(line.get('text') or '').strip()}"
        for line in (script.get("lines") or [])
    ).strip()


def _reference_titles(niche: NicheIndex | None) -> str:
    if not niche or not niche.rows:
        return "(no niche data available)"
    return "\n".join(
        f"- {row.title} ({row.views:,} views)" for row in niche.top_titles(15)
    )


def generation_messages(
    script: dict[str, Any],
    concepts: dict[str, Any],
    niche: NicheIndex | None,
    config: PackageConfig,
    *,
    fmt: "formats.Format" | None = None,
    minutes: float | None = None,
    channel: Channel | None = None,
) -> list[dict[str, str]]:
    fmt = fmt or formats.PORTRAIT
    landscape = fmt.name == "landscape"
    if landscape:
        channel = channel or load_channel()
        length = f"about {max(1, round(minutes))} minutes" if minutes else "several minutes"
        format_line = (
            f"This is a landscape long-form explainer ({length}) on a "
            f'"{channel.name}" channel, not a Short. Titles and the description may '
            "run longer than a Short's, but stay tight."
        )
        hashtag_rule = (
            '"hashtags": 3 to 5 hashtags, no leading "#Shorts": this upload is not a '
            "Short, so the word must not appear in the hashtags, the tags or the "
            'description. The first three are the ones shown above the title.'
        )
    else:
        format_line = ""
        hashtag_rule = (
            '"hashtags": 3 to 5 hashtags. The first three are the ones shown above '
            'the title; one of them must be "#Shorts".'
        )

    rules = f"""
Return one JSON object with exactly these keys:

"titles": 6 to 8 candidate titles, each at most 60 characters. Vary the style:
  one question, one "what if" framing, one stakes/outcome, one curiosity gap,
  one second-person POV, plus any others you like. No clickbait, no exclamation
  shouting, no emoji.
"description": 4 to 6 lines of plain text. Line 1 is the hook and must be at
  most 100 characters. Then 2 to 3 short lines of context that make the viewer
  want the answer. Do NOT add any disclaimer that the premise is hypothetical,
  fictional, a thought experiment or not advice: this channel plays it straight.
{hashtag_rule}
"tags": 10 to 15 plain keyword tags, no leading '#', for the upload tags field.
"pinned_comment": one specific question or A/B poll about what happens in THIS
  video that invites replies. Never "like and subscribe". At most
  {PINNED_COMMENT_MAX_CHARS} characters, and it must end with "?".

Never state anything stronger than the script. Keep the script's hedges
("most", "may", "almost", "some"): if the script says "most eyes down there are
built for blue", do NOT write "every eye down there is built for blue".
Universal words (every, all, never, always, none, no one, nothing, only) are
checked against the script line you are paraphrasing, and the draft is sent back
once when one of them is not in the script. Do not give animals feelings the
script does not give them (hate, angry, lonely, afraid).

Banned in titles: {", ".join(config.banned_phrases)}.
Write {"American" if config.spelling == "us" else "British"} English spelling
({spelling_examples(config.spelling)}) and keep it consistent with the script.
""".strip()

    prefix = f"{format_line}\n\n" if format_line else ""
    user = f"""Premise the video delivers:
{_concept_text(concepts) or "(no concept recorded)"}

{prefix}Script (this is exactly what the viewer hears):
{_script_text(script)}

Sibling titles in the same niche, highest views first. Use them as style
reference only. Do not copy, paraphrase closely, or reuse their wording:
{_reference_titles(niche)}

{rules}"""
    return [
        {"role": "system", "content": system_prompt(fmt, channel)},
        {"role": "user", "content": user},
    ]


def judging_messages(
    titles: list[str],
    script: dict[str, Any],
    concepts: dict[str, Any],
) -> list[dict[str, str]]:
    numbered = "\n".join(f"{index}. {title}" for index, title in enumerate(titles, start=1))
    user = f"""The video's premise:
{_concept_text(concepts) or "(no concept recorded)"}

The video's script:
{_script_text(script)}

Score every candidate title from 1 to 10 on each axis:
- curiosity: would a scrolling viewer stop and want the answer?
- clarity: does it say plainly what the video is about?
- accuracy: does the video actually pay this title off, without clickbait?
- accuracy (again, and heavily): a title that gives an animal a human feeling
  the script never states ("the deep hates you", "angry shrimp") is an
  overclaim. Score it 3 or lower on accuracy unless the script says it.

Judge only what you can see above. Return one JSON object:
{{"titles": [{{"title": "<exact title>", "curiosity": 1-10, "clarity": 1-10,
"accuracy": 1-10, "reason": "one line, at most 20 words"}}]}}

Score all {len(titles)} titles.

{numbered}"""
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]


# --- routed calls ------------------------------------------------------------


def _parse_json(text: str) -> Any:
    cleaned = str(text).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start >= 0 and end > start:
        return json.loads(cleaned[start : end + 1])
    raise ValueError("model output is not a JSON object")


def complete_validated(
    role: str,
    messages: list[dict],
    contract: type[BaseModel],
    *,
    production: str | None = None,
    transport: llm.Transport | None = None,
    routing: llm.Routing | None = None,
    context: dict[str, Any] | None = None,
) -> tuple[BaseModel, llm.LLMResult]:
    """One routed JSON call plus exactly one retry that shows the validation error."""
    conversation = list(messages)
    last_error = ""
    last_result: llm.LLMResult | None = None
    for attempt in range(2):
        result = llm.complete(
            role,
            conversation,
            production=production,
            json_mode=True,
            temperature=0.8 if attempt == 0 else 0.3,
            routing=routing,
            transport=transport,
        )
        last_result = result
        try:
            return contract.model_validate(_parse_json(result.text), context=context), result
        except (ValueError, ValidationError) as exc:
            last_error = str(exc)
            conversation = list(messages) + [
                {"role": "assistant", "content": result.text},
                {
                    "role": "user",
                    "content": (
                        "That response failed validation:\n"
                        f"{last_error}\n\n"
                        "Return the corrected JSON object only, same schema, no commentary."
                    ),
                },
            ]
    raise ValueError(
        f"role {role!r} returned invalid {contract.__name__} twice: {last_error}"
    )


def judge_routing(
    packager_model_key: str, routing: llm.Routing | None = None
) -> llm.Routing:
    """Routing whose `fact_checker` tries a model other than the packager's first.

    config/models.yaml lists the same two tier-1 models for both roles, so the
    judging order is reordered here: the point of a separate judge is that it is
    a different model, and tier discipline is untouched (same tier, same set).
    """
    routing = llm.load_routing() if routing is None else routing
    role = routing.roles["fact_checker"]
    ordered = [key for key in role.models if key != packager_model_key]
    ordered += [key for key in role.models if key == packager_model_key]
    if not ordered or ordered[0] == packager_model_key:
        raise ValueError(
            f"role 'fact_checker' has no model other than {packager_model_key!r}; "
            "title judging needs an independent model"
        )
    updated = role.model_copy(update={"models": ordered})
    return routing.model_copy(update={"roles": {**routing.roles, "fact_checker": updated}})


def generate_packaging(
    script: dict[str, Any],
    concepts: dict[str, Any],
    niche: NicheIndex | None,
    config: PackageConfig,
    *,
    production: str | None = None,
    transport: llm.Transport | None = None,
    fmt: "formats.Format" | None = None,
    minutes: float | None = None,
) -> tuple[PackageDraft, llm.LLMResult]:
    """Generate the package, and regenerate once if it overclaims.

    The retry is not free: it is one extra routed call, and only made when a
    universal claim in the draft is missing from the script line it paraphrases.
    """
    fmt = fmt or formats.PORTRAIT
    context = {"format": fmt.name}
    messages = generation_messages(script, concepts, niche, config, fmt=fmt, minutes=minutes)
    draft, result = complete_validated(
        "packager",
        messages,
        PackageDraft,
        production=production,
        transport=transport,
        context=context,
    )
    warnings = honesty_warnings(draft, script)  # type: ignore[arg-type]
    if not warnings:
        return draft, result  # type: ignore[return-value]

    corrected, corrected_result = complete_validated(
        "packager",
        messages
        + [
            {"role": "assistant", "content": result.text},
            {
                "role": "user",
                "content": (
                    "Your draft claims more than the script does:\n"
                    + "\n".join(f"- {item}" for item in warnings)
                    + "\n\nRewrite the same JSON object with every claim "
                    "softened to what the script actually says. Keep the script's "
                    "own hedges (most, may, almost) and change nothing else."
                ),
            },
        ],
        PackageDraft,
        production=production,
        transport=transport,
        context=context,
    )
    return corrected, corrected_result  # type: ignore[return-value]


def judge_titles(
    titles: list[str],
    script: dict[str, Any],
    concepts: dict[str, Any],
    *,
    packager_model_key: str,
    production: str | None = None,
    transport: llm.Transport | None = None,
    routing: llm.Routing | None = None,
) -> tuple[JudgeReport, llm.LLMResult]:
    report, result = complete_validated(
        "fact_checker",
        judging_messages(titles, script, concepts),
        JudgeReport,
        production=production,
        transport=transport,
        routing=judge_routing(packager_model_key, routing),
    )
    return report, result  # type: ignore[return-value]


# --- ranking -----------------------------------------------------------------


def rank_titles(
    draft: PackageDraft,
    report: JudgeReport,
    niche: NicheIndex | None,
    config: PackageConfig,
    *,
    topic: str = "",
    hook: str = "",
) -> list[dict[str, Any]]:
    """Score and rank every candidate. Index 0 is the best title."""
    by_title = {_norm_text(item.title): item for item in report.titles}
    features = candidate_features(
        list(draft.titles),
        niche,
        topic=topic,
        hook=hook,
        banned_phrases=config.banned_phrases,
    )
    rows: list[dict[str, Any]] = []
    for item in features:
        judgement = by_title.get(_norm_text(item.title))
        scores = {
            "curiosity": judgement.curiosity if judgement else 0,
            "clarity": judgement.clarity if judgement else 0,
            "accuracy": judgement.accuracy if judgement else 0,
        }
        mean = judgement.mean if judgement else 0.0
        rows.append(
            {
                "title": item.title,
                "features": item.as_dict(),
                "judge": {**scores, "mean": round(mean, 2), "reason": judgement.reason if judgement else ""},
                "score": round(
                    score_title(mean_judge=mean, features=item, config=config), 4
                ),
                "rank": 0,
                "top_3": False,
                "judged": judgement is not None,
            }
        )
    rows.sort(key=lambda row: (-row["score"], row["title"].lower()))
    for position, row in enumerate(rows, start=1):
        row["rank"] = position
        row["top_3"] = position <= 3
    return rows


# --- sources cited by the script ---------------------------------------------

MAX_LISTED_SOURCES = 5
MIN_LISTED_SOURCES = 3

# Publisher fragments that mark a primary source. A divulgation video that
# cites NOAA, MBARI, WHOI or a peer-reviewed paper is quoting the people who
# did the work; a Wikipedia page or a news rewrite is not.
PRIMARY_PUBLISHERS = (
    "noaa",
    "mbari",
    "monterey bay aquarium",
    "whoi",
    "woods hole",
    "nature",
    "science",
    "pnas",
    "peer reviewed",
    "peer-reviewed",
    "university",
    "journal",
    "proceedings",
    "royal society",
    "springer",
    "elsevier",
    "wiley",
    "cambridge",
    "oxford",
    "plos",
    "frontiers",
)

SECONDARY_PUBLISHERS = (
    "wikipedia",
    "live science",
    "livescience",
    "sciencealert",
    "science alert",
    "national geographic",
    "smithsonian magazine",
    "bbc",
    "cnn",
    "news",
    "blog",
)

_CLAIM_HEADING = re.compile(r"^\*\*(C\d+)\.\s*(.+?)\*\*", re.MULTILINE)
_CLAIM_SOURCES = re.compile(r"Sources:\s*([^.]+)\.", re.IGNORECASE)
_SOURCE_ID = re.compile(r"\bS(\d+)\b")


def claims_from_research(markdown: str) -> dict[str, list[str]]:
    """Map claim id -> source ids from `01_research.md`.

    Every claim is a `**C<n>. Title.** ...` paragraph closed by
    `Sources: S1.` / `Sources: S4, S12.` Reads both the prose entries and
    `sources.json`'s own `supports` list; whichever has data wins.
    """
    claims: dict[str, list[str]] = {}
    for match in _CLAIM_HEADING.finditer(markdown):
        claim_id = match.group(1)
        # The paragraph runs from this heading to the next one (or the end).
        start = match.end()
        following = _CLAIM_HEADING.search(markdown, start)
        body = markdown[start : following.start() if following else len(markdown)]
        listed = _CLAIM_SOURCES.search(body)
        if not listed:
            continue
        ids = [f"S{number}" for number in _SOURCE_ID.findall(listed.group(1))]
        if ids:
            claims[claim_id] = list(dict.fromkeys(ids))
    return claims


def claims_from_sources(sources: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Map claim id -> source ids from `sources.json`'s `supports` lists."""
    claims: dict[str, list[str]] = {}
    for source in sources:
        source_id = str(source.get("id") or "").strip()
        if not source_id:
            continue
        for claim in source.get("supports") or []:
            claims.setdefault(str(claim).strip(), []).append(source_id)
    return {claim: list(dict.fromkeys(ids)) for claim, ids in claims.items()}


def cited_sources(
    script: dict[str, Any],
    sources: list[dict[str, Any]],
    research_markdown: str | None = None,
) -> list[dict[str, Any]]:
    """The sources the script actually leans on, best first, at most five.

    Only claims named by a script line's `claim_ids` count, so the description
    stops listing every source the researcher ever opened. When the production
    carries no claim information at all (an older folder, a test fixture), the
    original list is returned unchanged: better to over-cite than to print
    "Sources: none" on a researched video.
    """
    by_id = {str(source.get("id") or "").strip(): source for source in sources}
    claims: dict[str, list[str]] = {}
    if research_markdown:
        claims.update(claims_from_research(research_markdown))
    for claim, ids in claims_from_sources(sources).items():
        claims.setdefault(claim, ids)

    wanted: list[str] = []
    for line in script.get("lines") or []:
        for claim in line.get("claim_ids") or []:
            for source_id in claims.get(str(claim).strip(), []):
                if source_id not in wanted:
                    wanted.append(source_id)

    cited = [by_id[source_id] for source_id in wanted if source_id in by_id]
    if not cited:
        return list(sources)

    # Two source records for one paper (a Nature letter and its NERC archive
    # copy) would eat two of the five slots, so keep the first per title. Titles
    # are compared fuzzily because one record often appends the journal and page
    # number and the other does not.
    seen: list[str] = []
    unique: list[dict[str, Any]] = []
    for source in sorted(cited, key=_source_rank):
        key = _norm_text(clean_source_title(str(source.get("title") or "")))
        if key and any(_titles_match(key, existing) for existing in seen):
            continue
        seen.append(key)
        unique.append(source)

    if len(unique) <= MAX_LISTED_SOURCES:
        return unique
    return unique[:MAX_LISTED_SOURCES]


def _titles_match(left: str, right: str, threshold: float = 0.72) -> bool:
    """True when two normalised source titles name the same work."""
    if not left or not right:
        return False
    if left == right:
        return True
    return difflib.SequenceMatcher(None, left, right).ratio() >= threshold


def _source_rank(source: dict[str, Any]) -> tuple[int, str]:
    """Primary publishers first, then everything else, then secondary sources."""
    publisher = str(source.get("publisher") or "").lower()
    title = str(source.get("title") or "").lower()
    haystack = f"{publisher} {title}"
    # Secondary is checked first: "Live Science" and "Science Alert" both
    # contain the word "science", which would otherwise pass as peer-reviewed.
    if any(marker in publisher for marker in SECONDARY_PUBLISHERS):
        rank = 2
    elif any(marker in haystack for marker in PRIMARY_PUBLISHERS):
        rank = 0
    else:
        rank = 1
    return (rank, publisher)


# Researcher notes that must never reach a public description.
_READING_NOTE = re.compile(
    r"\s*[—–-]+\s*(abstract read only|abstract only|full text read|full text|summary read only)\b.*$",
    re.IGNORECASE,
)
# Fetch proxies the researcher used to read a page; the public link is the page.
_PROXY_PREFIXES = ("https://r.jina.ai/", "http://r.jina.ai/")


def public_url(url: str) -> str:
    """The URL a viewer should open: proxy prefix removed, CORS mirror undone."""
    text = str(url or "").strip()
    for prefix in _PROXY_PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix):]
    return text.replace("://cors.archive.org/", "://archive.org/")


def clean_source_title(title: str, publisher: str = "") -> str:
    """Drop parenthetical asides, reading notes and a publisher name the title repeats."""
    text = str(title or "")
    # Nested asides such as "(Cook & Clotfelter, AER 83(3):634-643, 1993)" need two levels.
    for _ in range(2):
        text = re.sub(r"\s*\([^()]*(?:\([^()]*\)[^()]*)*\)", "", text)
    text = text.replace(")", "").strip()
    text = _READING_NOTE.sub("", text).strip()
    text = re.sub(r"\s*\[[^\]]*\]", "", text).strip()
    text = re.sub(r"\s+", " ", text)

    prefix = str(publisher or "").strip()
    if prefix:
        # "Nature: Are vent shrimps...?" -> "Are vent shrimps...?"
        pattern = re.compile(rf"^{re.escape(prefix)}\s*[:,—–-]\s*", re.IGNORECASE)
        text = pattern.sub("", text)
    return text.strip()


# --- consistency between script, description and on-screen text --------------
SPELLING_GROUPS: tuple[tuple[str, ...], ...] = (
    ("metre", "metres", "meter", "meters"),
    ("kilometre", "kilometres", "kilometer", "kilometers"),
    ("colour", "colours", "color", "colors"),
    ("centre", "centres", "center", "centers"),
    ("litre", "litres", "liter", "liters"),
)

US_SPELLINGS = frozenset(
    {"meter", "meters", "kilometer", "kilometers", "color", "colors", "center", "centers", "liter", "liters"}
)


def spelling_examples(spelling: str) -> str:
    """Concrete word pairs for the generator prompt, so the rule is unambiguous."""
    if spelling == "uk":
        return "metres, kilometres, colour, centre"
    return "meters, kilometers, color, center"


# Words that turn a universal claim into a hedge ("almost nothing" is honest).
HEDGE_WORDS = frozenset(
    "almost nearly hardly barely virtually practically roughly mostly some few "
    "little most part partly".split()
)

# Universal claims: stronger than the script often is, so they are checked.
ABSOLUTE_QUANTIFIERS = (
    "every",
    "all",
    "never",
    "always",
    "none",
    "no one",
    "nothing",
    "only",
)

# Feelings a script about animals often does not actually assign to them.
ANTHROPOMORPHIC_CLAIMS = (
    "hate",
    "hates",
    "hated",
    "angry",
    "furious",
    "revenge",
    "terrified",
    "afraid",
    "lonely",
    "happy",
    "sad",
    "wants",
)

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?…])\s+|\n+")


def _hedged(tokens: list[str], index: int) -> bool:
    """True when a hedge word sits in the two tokens before this one."""
    return any(
        tokens[index - back] in HEDGE_WORDS
        for back in (1, 2)
        if index - back >= 0
    )


def absolute_claims(text: str) -> list[str]:
    """Universal quantifiers in `text` that are not softened by a hedge word."""
    tokens = _norm_tokens(text)
    found: list[str] = []
    for index, token in enumerate(tokens):
        if token in ABSOLUTE_QUANTIFIERS and not _hedged(tokens, index):
            found.append(token)
    for index in range(len(tokens) - 1):
        if tokens[index] == "no" and tokens[index + 1] == "one" and not _hedged(tokens, index):
            found.append("no one")
    return sorted(set(found))


def _nearest_script_line(text: str, lines: list[str]) -> str:
    """The script line `text` paraphrases, judged by token similarity."""
    target = _norm_tokens(text)
    best, best_ratio = "", -1.0
    for line in lines:
        ratio = difflib.SequenceMatcher(None, target, _norm_tokens(line)).ratio()
        if ratio > best_ratio:
            best, best_ratio = line, ratio
    return best


def _missing_from(line: str, claims: list[str]) -> list[str]:
    """The claims that the script `line` does not contain."""
    tokens = _norm_tokens(line)
    phrase = " ".join(tokens)
    missing: list[str] = []
    for claim in claims:
        # Single words compare token by token so "all" cannot match "almost";
        # multi-word claims ("no one") compare against the joined phrase.
        found = claim in phrase if " " in claim else claim in tokens
        if not found:
            missing.append(claim)
    return missing


def quantifier_warnings(text: str, script: dict[str, Any], label: str = "description") -> list[str]:
    """Warn when `text` claims more than the script sentence it paraphrases.

    The script is the only thing the viewer hears, so a description that says
    "every eye" over a script that says "most eyes" is a promise the video does
    not keep. Only universal quantifiers are checked, each one softened by a
    hedge word in front of it ("almost nothing") is left alone.
    """
    lines = [str(line.get("text") or "").strip() for line in script.get("lines") or []]
    lines = [line for line in lines if line]
    if not lines:
        return []

    warnings: list[str] = []
    for sentence in _SENTENCE_SPLIT.split(str(text)):
        claims = absolute_claims(sentence)
        if not claims:
            continue
        nearest = _nearest_script_line(sentence, lines)
        for claim in _missing_from(nearest, claims):
            warnings.append(
                f"claim: {label} says {claim!r} but the script line it paraphrases "
                f"does not ({nearest!r})"
            )
    return warnings


def honesty_warnings(
    draft: PackageDraft, script: dict[str, Any], *, include_description: bool = True
) -> list[str]:
    """Every overclaim in the generated package, checked against the script."""
    warnings: list[str] = []
    if include_description:
        warnings += quantifier_warnings(draft.description, script)
    warnings += quantifier_warnings(draft.pinned_comment, script, "pinned comment")
    for title in draft.titles:
        warnings += quantifier_warnings(title, script, f"title {title!r}")
    return list(dict.fromkeys(warnings))


_DEPTH_NUMBER = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(m|metres\b|meters\b|km\b|kilometres\b|kilometers\b)",
    re.IGNORECASE,
)


def _spelling_variants(text: str) -> set[str]:
    found: set[str] = set()
    tokens = set(_norm_tokens(text))
    for group in SPELLING_GROUPS:
        if tokens & set(group):
            found.update(tokens & set(group))
    return found


def spelling_warnings(text: str, reference: str, spelling: str = "us") -> list[str]:
    """Warn when `text` uses a different spelling variant than `reference`.

    Both are compared to the configured house spelling too, so a description
    that says "metres" while the channel writes "meters" is caught even when
    the script is silent on the word.
    """
    warnings: list[str] = []
    text_variants = _spelling_variants(text)
    reference_variants = _spelling_variants(reference)

    for group in SPELLING_GROUPS:
        group_set = set(group)
        used = text_variants & group_set
        cited = reference_variants & group_set
        if used and cited and not (used & cited):
            warnings.append(
                f"spelling: description uses {'/'.join(sorted(used))} but the "
                f"script uses {'/'.join(sorted(cited))}"
            )

    if text_variants:
        us_used = text_variants & US_SPELLINGS
        uk_used = text_variants - US_SPELLINGS
        if spelling == "us" and uk_used and not us_used:
            warnings.append(
                f"spelling: description uses {'/'.join(sorted(uk_used))} but "
                "config/packaging.yaml says us"
            )
        if spelling == "uk" and us_used and not uk_used:
            warnings.append(
                f"spelling: description uses {'/'.join(sorted(us_used))} but "
                "config/packaging.yaml says uk"
            )
    return warnings


def _numbers_in(text: str) -> set[float]:
    """Depth-like numbers in metres or kilometres, normalised to metres."""
    numbers: set[float] = set()
    for raw, unit in _DEPTH_NUMBER.findall(str(text)):
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        if unit.lower().startswith("km") or unit.lower().startswith("kilomet"):
            value *= 1000.0
        numbers.add(round(value, 1))
    return numbers


def on_screen_text(timeline: dict[str, Any]) -> str:
    """Everything a viewer reads on screen: captions plus scene prop strings."""
    parts = [str(line.get("text") or "") for line in timeline.get("captions") or []]
    for scene in timeline.get("scenes") or []:
        props = scene.get("props") or {}
        parts.extend(_flatten_strings(props))
    return " ".join(parts)


def _flatten_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        found: list[str] = []
        for item in value.values():
            found.extend(_flatten_strings(item))
        return found
    if isinstance(value, (list, tuple)):
        found = []
        for item in value:
            found.extend(_flatten_strings(item))
        return found
    return []


def depth_warnings(description: str, script: dict[str, Any], timeline: dict[str, Any]) -> list[str]:
    """Warn when the description states a depth the script or screen contradicts.

    Best effort by design: only numbers immediately followed by m/metres/km are
    compared, so prose like "a thousand metres" is checked but "4,000 metres of
    cable" in a figure caption cannot silently drift. A description depth that
    appears nowhere else is the risky case, and that is what is reported.
    """
    stated = _numbers_in(description)
    if not stated:
        return []

    script_text = " ".join(str(line.get("text") or "") for line in script.get("lines") or [])
    known = _numbers_in(script_text) | _numbers_in(on_screen_text(timeline))
    if not known:
        return []

    warnings: list[str] = []
    for number in sorted(stated - known):
        warnings.append(
            f"depth: description says {number:g} m but the script and on-screen "
            f"text use {', '.join(f'{item:g} m' for item in sorted(known))}"
        )
    return warnings


def consistency_warnings(
    description: str,
    script: dict[str, Any],
    timeline: dict[str, Any],
    config: PackageConfig,
) -> list[str]:
    """Every steadiness check between the description and the video."""
    script_text = " ".join(str(line.get("text") or "") for line in script.get("lines") or [])
    warnings = spelling_warnings(description, script_text, config.spelling)
    warnings.extend(depth_warnings(description, script, timeline))
    warnings.extend(quantifier_warnings(description, script))
    return warnings


# --- music credits -----------------------------------------------------------

CREDIT_REQUIRED_PREFIX = "CC BY"

_QUOTED = re.compile(r'"([^"]+)"')
_SFX_LICENCE = re.compile(r"\b(CC BY(?: [0-9.]+)?|CC0(?: 1\.0)?)\b")
_SFX_AUTHOR = re.compile(r"\bby\s+([A-Z][^,;()]{1,60})")

NO_LLM_DESCRIPTION_NOTE = (
    "(--no-llm run: the description text needs the packager model; "
    "this file only carries the licence credits.)"
)


class CreditError(ValueError):
    """A music file would ship without the attribution its licence requires."""


def _catalog_key(value: str) -> str:
    """A music path in the form `catalog.json` uses for its `file` field."""
    text = str(value or "").strip().replace("\\", "/")
    text = re.sub(r"^(\./)+", "", text)
    return re.sub(r"^/?(assets/)?music/", "", text)


def load_music_catalog(directory: Path | None = None) -> dict[str, dict[str, Any]]:
    """`assets/music/catalog.json` keyed by `file`. A missing catalog is empty."""
    base = Path(directory) if directory is not None else paths.ASSETS_DIR / "music"
    path = base / "catalog.json"
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, list):
        return {}
    return {
        _catalog_key(str(entry.get("file") or "")): entry
        for entry in raw
        if isinstance(entry, dict) and entry.get("file")
    }


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, dict):
        return [found for item in value.values() for found in _strings(item)]
    if isinstance(value, (list, tuple)):
        return [found for item in value for found in _strings(item)]
    return []


def timeline_music_files(timeline: dict[str, Any]) -> list[str]:
    """Every file `music_plan.tracks` says the music stem was cut from."""
    plan = timeline.get("music_plan")
    if not isinstance(plan, dict):
        return []
    return list(dict.fromkeys(_strings(plan.get("tracks"))))


def timeline_bed_file(timeline: dict[str, Any]) -> str:
    """The ambience bed file (`bed.src`), relative to `render/public`."""
    bed = timeline.get("bed")
    return str(bed.get("src") or "").strip() if isinstance(bed, dict) else ""


def _sfx_readme_credit(name: str, readme: str) -> str | None:
    """The credit line for a bed file, read from `render/public/sfx/README.md`.

    The README lists a downloaded asset as ``- `file.ogg`: "Title" by Author,
    Site, **CC0 1.0** ...``. A generated file has no title or author and so
    yields nothing: there is nobody to credit.
    """
    wanted = Path(name).name
    if not wanted:
        return None
    for line in readme.splitlines():
        if wanted not in line:
            continue
        title = _QUOTED.search(line)
        author = _SFX_AUTHOR.search(line)
        licence = _SFX_LICENCE.search(line)
        if not (title and author and licence):
            continue
        name_of_licence = licence.group(1)
        suffix = " (no credit required; given anyway)" if name_of_licence.startswith("CC0") else ""
        return f'Ambience: "{title.group(1)}" by {author.group(1).strip()}, {name_of_licence}{suffix}.'
    return None


def music_credits(
    timeline: dict[str, Any],
    *,
    music_dir: Path | None = None,
    sfx_readme: Path | None = None,
) -> list[str]:
    """The credit lines the timeline's music and bed require, de-duplicated.

    Credits are Tier 0: they come from `assets/music/catalog.json` (each track's
    `credit_line`) and from the SFX README (the ambience bed). A track that is
    not catalogued cannot be checked for its licence, and a CC BY track with no
    credit line would ship illegally, so both raise instead of guessing.
    """
    catalog = load_music_catalog(music_dir)
    readme_path = (
        Path(sfx_readme)
        if sfx_readme is not None
        else paths.RENDER_DIR / "public" / "sfx" / "README.md"
    )
    readme = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

    lines: list[str] = []
    for track in timeline_music_files(timeline):
        entry = catalog.get(_catalog_key(track))
        if entry is None:
            raise CreditError(
                f"music track {track!r} is not in assets/music/catalog.json, so its "
                "licence and credit line are unknown; add the catalogue entry or "
                "drop the track before packaging"
            )
        licence = str(entry.get("licence") or "").strip()
        credit = str(entry.get("credit_line") or "").strip()
        if not credit:
            if licence.upper().startswith(CREDIT_REQUIRED_PREFIX):
                raise CreditError(
                    f"music track {track!r} is {licence} but its catalogue entry has "
                    "no credit_line; the description would ship without the "
                    "attribution that licence requires"
                )
            continue
        lines.append(credit)

    bed = timeline_bed_file(timeline)
    bed_credit = _sfx_readme_credit(bed, readme) if bed else None
    if bed_credit:
        lines.append(bed_credit)
    return list(dict.fromkeys(lines))


# --- chapters (landscape long-form) ------------------------------------------

_SCRIPT_LINE_ID = re.compile(r"L\d+")


def timeline_format(timeline: dict[str, Any]) -> "formats.Format":
    """Landscape when the frame is wider than tall, portrait otherwise."""
    try:
        width = int(timeline.get("width") or 0)
        height = int(timeline.get("height") or 0)
    except (TypeError, ValueError):
        return formats.PORTRAIT
    return formats.LANDSCAPE if width > height else formats.PORTRAIT


def format_chapter_time(seconds: float) -> str:
    """YouTube chapter stamp: `M:SS` (hours are not needed for these videos)."""
    total = max(0, int(seconds))
    return f"{total // 60}:{total % 60:02d}"


def chapter_errors(chapters: list[dict[str, Any]], duration: float | None = None) -> list[str]:
    """YouTube chapter rules, as human-readable failures (empty list = pass)."""
    errors: list[str] = []
    if len(chapters) < CHAPTERS_MIN:
        errors.append(
            f"only {len(chapters)} chapters; YouTube needs at least {CHAPTERS_MIN}"
        )
    if chapters and float(chapters[0]["start"]) != 0.0:
        errors.append("the first chapter must start at 0:00")
    end_of_video = (
        float(duration)
        if duration is not None
        else float(chapters[-1].get("end", chapters[-1]["start"])) if chapters else 0.0
    )
    previous: float | None = None
    for index, chapter in enumerate(chapters):
        errors.extend(dash_errors(str(chapter.get("title") or ""), "chapter title"))
        start = float(chapter["start"])
        if previous is not None and start <= previous:
            errors.append(
                f"chapter {chapter['title']!r} starts at {format_chapter_time(start)}, "
                f"not after {format_chapter_time(previous)}"
            )
        following = (
            float(chapters[index + 1]["start"])
            if index + 1 < len(chapters)
            else end_of_video
        )
        if following - start < CHAPTER_MIN_SECONDS:
            errors.append(
                f"chapter {chapter['title']!r} lasts {following - start:.1f}s, "
                f"under the {CHAPTER_MIN_SECONDS:.0f}s minimum"
            )
        previous = start
    return errors


def build_chapters(
    script: dict[str, Any],
    timing: dict[str, Any] | None,
    duration: float | None = None,
) -> list[dict[str, Any]]:
    """Tier 0 chapters: start of each chapter's first line, first forced to 0:00.

    Returns `[{"start": 0.0, "time": "0:00", "title": "..."}]`. Raises when the
    result would break YouTube's rules, so a bad script fails packaging loudly.
    """
    segment_times = (timing or {}).get("segment_times") or {}
    chapters: list[dict[str, Any]] = []
    for entry in (script.get("structure") or {}).get("chapters") or []:
        title = " ".join(str(entry.get("title") or "").split())
        ids = _SCRIPT_LINE_ID.findall(str(entry.get("lines") or ""))
        starts = [
            float(segment_times[line_id][0])
            for line_id in ids
            if line_id in segment_times
        ]
        ends = [
            float(segment_times[line_id][1])
            for line_id in ids
            if line_id in segment_times
        ]
        if not title or not starts:
            continue
        chapters.append({"start": min(starts), "end": max(ends), "title": title})
    if not chapters:
        return []
    chapters[0]["start"] = 0.0
    for chapter in chapters:
        chapter["time"] = format_chapter_time(chapter["start"])
    errors = chapter_errors(chapters, duration)
    if errors:
        raise ValueError("chapters break YouTube's rules: " + "; ".join(errors))
    return chapters


# --- output files ------------------------------------------------------------


def _sources_section(sources: list[dict[str, Any]]) -> str:
    """`Sources:` block: `- Publisher: Clean title · url`, at most five.

    The middle dot is the house separator: em and en dashes are banned in text
    the audience sees (BRAND.md).
    """
    lines = ["Sources:"]
    for source in sources[:MAX_LISTED_SOURCES]:
        publisher = clean_source_title(str(source.get("publisher") or "")).strip()
        title = clean_source_title(str(source.get("title") or ""), publisher)
        url = public_url(source.get("url") or "")
        if not title and not url:
            continue
        label = f"{publisher}: {title}" if publisher and title else (title or publisher)
        lines.append(f"- {label} · {url}".rstrip(" ·"))
    return "\n".join(lines) if len(lines) > 1 else "Sources: none recorded."


def _credits_section(credits: Iterable[str]) -> str:
    """`Credits:` block, one line per asset; empty when there is nothing to credit."""
    lines = [str(credit).strip() for credit in credits]
    lines = [line for line in lines if line]
    if not lines:
        return ""
    return "\n".join(["Credits:", *(f"- {line}" for line in lines)])


def _chapters_section(chapters: Iterable[dict[str, Any]]) -> str:
    """`Chapters:` block: `M:SS Title`, one per chapter, empty when none."""
    lines = [f"{chapter['time']} {chapter['title']}" for chapter in chapters]
    if not lines:
        return ""
    return "\n".join(["Chapters:", *lines])


def _with_credits(description: str, credits: Iterable[str]) -> str:
    """`description` with its Credits block replaced by the current one.

    The block goes between `Sources:` and the hashtags, which is always the last
    paragraph. An earlier Credits block is dropped first, so re-running the tool
    never stacks credit lines.
    """
    blocks = [
        block
        for block in description.strip().split("\n\n")
        if not block.startswith("Credits:")
    ]
    section = _credits_section(credits)
    if section:
        position = len(blocks) - 1 if blocks and blocks[-1].lstrip().startswith("#") else len(blocks)
        blocks.insert(position, section)
    return "\n\n".join(blocks)


def render_description(
    draft: PackageDraft,
    sources: list[dict[str, Any]],
    credits: Iterable[str] | None = None,
    chapters: Iterable[dict[str, Any]] | None = None,
    footer: str | None = None,
) -> str:
    hashtags = " ".join(draft.hashtags)
    parts = [draft.description.strip()]
    if footer and footer.strip():
        parts.append(footer.strip())
    chapters_section = _chapters_section(chapters or [])
    if chapters_section:
        parts.append(chapters_section)
    parts.extend([_sources_section(sources), hashtags])
    return clean_dashes(_with_credits("\n\n".join(parts), credits or []))


def write_outputs(
    *,
    slug: str,
    timeline: dict[str, Any],
    script: dict[str, Any],
    sources: list[dict[str, Any]],
    draft: PackageDraft,
    rows: list[dict[str, Any]],
    niche: NicheIndex | None,
    mismatches: list[str],
    models: dict[str, Any],
    out_dir: Path,
    config: PackageConfig | None = None,
    credits: list[str] | None = None,
    chapters: list[dict[str, Any]] | None = None,
    fmt: "formats.Format" | None = None,
    footer: str | None = None,
    captions_copy: Path | None = None,
) -> dict[str, Any]:
    """Write every packaging artefact. Returns the `package.json` payload."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    credits = list(credits or [])
    chapters = list(chapters or [])
    fmt = fmt or formats.PORTRAIT

    warnings = consistency_warnings(
        draft.description, script, timeline, config if config is not None else load_config()
    )

    if captions_copy is not None and Path(captions_copy).exists():
        (out_dir / "captions.srt").write_bytes(Path(captions_copy).read_bytes())
        cues: list[Any] = list(timeline.get("captions") or [])
    else:
        cues = write_srt(timeline.get("captions") or [], out_dir / "captions.srt")
    description = render_description(draft, sources, credits, chapters, footer)
    errors = dash_errors(description, "description")
    if errors:
        raise ValueError("; ".join(errors))
    (out_dir / "title_candidates.json").write_text(
        json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (out_dir / "description.md").write_text(description + "\n", encoding="utf-8")
    (out_dir / "tags.txt").write_text(", ".join(draft.tags) + "\n", encoding="utf-8")
    (out_dir / "pinned_comment.md").write_text(
        draft.pinned_comment.strip() + "\n", encoding="utf-8"
    )

    package = {
        "slug": slug,
        "chosen_title": None,  # the human picks; nothing is uploaded here
        "titles": rows,
        "top_3": [row["title"] for row in rows if row["top_3"]],
        "description": draft.description,
        "hashtags": draft.hashtags,
        "tags": draft.tags,
        "pinned_comment": draft.pinned_comment,
        "srt_mismatches": mismatches,
        "srt_cue_count": len(cues),
        "consistency_warnings": warnings,
        "credits": credits,
        "format": fmt.name,
        "chapters": chapters,
        "sources": [
            {
                "publisher": source.get("publisher"),
                "title": clean_source_title(
                    str(source.get("title") or ""), str(source.get("publisher") or "")
                ),
                "url": source.get("url"),
            }
            for source in sources[:MAX_LISTED_SOURCES]
        ],
        "niche": {
            "source": niche.source if niche else None,
            "rows": len(niche.rows) if niche else 0,
        },
        "models": models,
    }
    (out_dir / "package.json").write_text(
        json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return package


# --- orchestration -----------------------------------------------------------


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


FILM_VIDEO = "film/out/film.mp4"
FILM_CAPTIONS = "film/out/captions.srt"
FILM_BRIEF = "film/brief"
SHORT_VIDEO = "renders/short.mp4"
SHORT_COVER = "renders/cover.jpg"
SHORT_SCENES = "scenes/scenes.json"

_SRT_CUE = re.compile(
    r"(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})[^\n]*\n(.*?)(?=\n\s*\n|\Z)",
    re.S,
)


def _srt_seconds(stamp: str) -> float:
    hours, minutes, rest = stamp.split(":")
    seconds, millis = rest.split(",")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000.0


def captions_from_srt(path: Path | str) -> list[dict[str, Any]]:
    """Cues in an SRT file as `{start, end, text}`. Tier 0, read only."""
    target = Path(path)
    if not target.exists():
        return []
    cues: list[dict[str, Any]] = []
    for start, end, body in _SRT_CUE.findall(target.read_text(encoding="utf-8")):
        text = " ".join(line.strip() for line in body.strip().splitlines() if line.strip())
        if text:
            cues.append({"start": _srt_seconds(start), "end": _srt_seconds(end), "text": text})
    return cues


def probe_video(path: Path | str) -> dict[str, Any]:
    """Width, height and duration of a video from ffprobe; empty when unreadable."""
    data = media.probe(path)
    if not data:
        return {}
    stream = next(
        (item for item in (data.get("streams") or []) if item.get("codec_type") == "video"),
        {},
    )
    try:
        duration = float(
            (data.get("format") or {}).get("duration") or stream.get("duration") or 0.0
        )
    except (TypeError, ValueError):
        duration = 0.0
    return {
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
        "duration": duration,
    }


def film_stage(directory: Path) -> dict[str, Any]:
    """What a film-stage production has instead of a timeline; `{}` when absent.

    The film builder delivers `film/out/film.mp4` and `film/out/captions.srt`;
    `film/brief/` alone (the brief written before the render) is enough to know
    the production is landscape and how long it should be.
    """
    directory = Path(directory)
    video = directory / FILM_VIDEO
    brief = directory / FILM_BRIEF
    if not video.exists() and not brief.is_dir():
        return {}

    info = probe_video(video) if video.exists() else {}
    captions_path = directory / FILM_CAPTIONS
    captions = captions_from_srt(captions_path)
    duration = float(info.get("duration") or 0.0)
    if duration <= 0:
        duration = max((cue["end"] for cue in captions), default=0.0)
    width = int(info.get("width") or 0) or formats.LANDSCAPE.width
    height = int(info.get("height") or 0) or formats.LANDSCAPE.height

    storyboard_path = directory / "05_storyboard.json"
    storyboard = _read_json(storyboard_path) if storyboard_path.exists() else {}
    plan = storyboard.get("music_plan") if isinstance(storyboard, dict) else None
    if not isinstance(plan, dict) or not plan.get("tracks"):
        music_path = brief / "music.json"
        music = _read_json(music_path) if music_path.exists() else {}
        tracks = music.get("tracks") if isinstance(music, dict) else None
        if not isinstance(tracks, dict) or not tracks:
            track = str(music.get("track") or "").strip() if isinstance(music, dict) else ""
            tracks = {"main": track} if track else {}
        plan = {"tracks": tracks}

    packaging_path = brief / "packaging.json"
    packaging = _read_json(packaging_path) if packaging_path.exists() else {}
    return {
        "width": width,
        "height": height,
        "duration": duration,
        "captions": captions,
        "captions_path": captions_path if captions_path.exists() else None,
        "music_plan": plan,
        "packaging": packaging if isinstance(packaging, dict) else {},
    }


def short_stage(directory: Path) -> dict[str, Any]:
    """What a kit-rendered Short has instead of a timeline; `{}` when absent.

    The crayon kit writes `renders/short.mp4`, `renders/cover.jpg` and
    `renders/callouts.json` from `scenes/scenes.json`, so the captions are the
    beats' captions and the frame is portrait.
    """
    directory = Path(directory)
    video = directory / SHORT_VIDEO
    scenes_path = directory / SHORT_SCENES
    if not video.exists() and not scenes_path.exists():
        return {}

    scenes = _json_dict(scenes_path) or {}
    captions: list[dict[str, Any]] = []
    for beat in scenes.get("beats") or []:
        if not isinstance(beat, dict):
            continue
        raw = beat.get("caption")
        text = " ".join(raw) if isinstance(raw, list) else str(raw or "")
        text = " ".join(text.split())
        if not text:
            continue
        captions.append(
            {"start": float(beat.get("t_start") or 0), "end": float(beat.get("t_end") or 0), "text": text}
        )

    info = probe_video(video) if video.exists() else {}
    timing = _json_dict(directory / "06_audio" / "timing.json") or {}
    duration = float(info.get("duration") or 0.0) or float(timing.get("duration") or 0.0)
    if duration <= 0:
        duration = max((cue["end"] for cue in captions), default=0.0)

    return {
        "width": int(info.get("width") or 0) or formats.PORTRAIT.width,
        "height": int(info.get("height") or 0) or formats.PORTRAIT.height,
        "duration": duration,
        "captions": captions,
        "captions_path": None,
        "music_plan": {"tracks": {}},
        "packaging": {},
    }


def ensure_short_timeline(slug: str) -> bool:
    """Write a Short's `07_timeline.json` from its scenes, when it has none.

    `studio qa` reads that file, so a kit-rendered Short needs it before the gate
    can run. Returns True when the file was written.
    """
    directory = paths.PRODUCTIONS_DIR / slug
    path = directory / "07_timeline.json"
    if path.exists():
        return False
    short = short_stage(directory)
    if not short:
        return False
    timeline = {
        "width": short["width"],
        "height": short["height"],
        "durationSeconds": short["duration"],
        "captions": short["captions"],
        "music_plan": short["music_plan"],
    }
    path.write_text(json.dumps(timeline, indent=1) + "\n", encoding="utf-8")
    return True


def install_cover(slug: str, out_dir: Path) -> Path | None:
    """Copy a Short's `renders/cover.jpg` to the package thumbnail slot.

    The web UI only looks in `10_package/thumbnails/thumbnail*.png`, so the
    kit's cover is copied there under that name.
    """
    source = paths.PRODUCTIONS_DIR / slug / SHORT_COVER
    if not source.is_file():
        return None
    target = Path(out_dir) / "thumbnails" / "thumbnail.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    return target


def _description_footer(script: dict[str, Any], film: dict[str, Any]) -> str:
    """A plain closing line for the description (a legal notice, not a disclaimer)."""
    packaging = script.get("packaging")
    footer = str(packaging.get("description_footer") or "") if isinstance(packaging, dict) else ""
    if not footer.strip() and film:
        brief = film.get("packaging")
        footer = str(brief.get("description_footer") or "") if isinstance(brief, dict) else ""
    return clean_dashes(footer.strip())


def _audio_timing(slug: str) -> dict[str, Any]:
    """`06_audio/timing.json` (per-line start/end), or `{}` when not rendered yet."""
    path = paths.PRODUCTIONS_DIR / slug / "06_audio" / "timing.json"
    return _read_json(path) if path.exists() else {}


def _duration_seconds(timeline: dict[str, Any]) -> float:
    """Timeline length, falling back to the last caption's end."""
    try:
        return float(timeline.get("durationSeconds") or 0)
    except (TypeError, ValueError):
        pass
    ends = [
        float(caption.get("end") or 0)
        for caption in (timeline.get("captions") or [])
        if caption.get("end") is not None
    ]
    return max(ends) if ends else 0.0


def _load_production(
    slug: str,
) -> tuple[dict, dict, dict, list, Path, dict[str, Any]]:
    """Timeline, script, concepts, sources, output dir and film-stage parts.

    A film production (no `07_timeline.json`) gets a timeline built from
    `film/out/film.mp4` and its captions; `film` is `{}` for timeline ones.
    """
    directory = paths.PRODUCTIONS_DIR / slug
    if not directory.is_dir():
        raise FileNotFoundError(f"no production directory: {directory}")
    script = _read_json(directory / "03_script.json")
    film: dict[str, Any] = {}
    timeline_path = directory / "07_timeline.json"
    if timeline_path.exists():
        timeline = _read_json(timeline_path)
    else:
        film = film_stage(directory) or short_stage(directory)
        if not film:
            raise FileNotFoundError(
                "no 07_timeline.json, no film stage "
                f"({FILM_VIDEO} or {FILM_BRIEF}/) and no Short "
                f"({SHORT_VIDEO} or {SHORT_SCENES}): {directory}"
            )
        timeline = {
            "width": film["width"],
            "height": film["height"],
            "durationSeconds": film["duration"],
            "captions": film["captions"],
            "music_plan": film["music_plan"],
        }
    concepts_path = directory / "02_concepts.json"
    if concepts_path.exists():
        concepts = _read_json(concepts_path)
    elif film.get("packaging"):
        packaging = film["packaging"]
        concepts = {
            "selected": {
                "id": str(packaging.get("title") or ""),
                "description": str(packaging.get("promise") or ""),
            }
        }
    else:
        concepts = {}
    sources_path = directory / "sources.json"
    sources = _read_json(sources_path) if sources_path.exists() else []
    if not isinstance(sources, list):
        sources = []
    return timeline, script, concepts, sources, directory / PACKAGE_DIR, film


def _research_markdown(slug: str) -> str | None:
    """`01_research.md` prose, used to resolve script claims to source ids."""
    path = paths.PRODUCTIONS_DIR / slug / "01_research.md"
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def _topic(script: dict[str, Any], concepts: dict[str, Any]) -> str:
    title = str(script.get("title") or "").strip()
    return title or _concept_text(concepts)


def _hook(script: dict[str, Any]) -> str:
    lines = script.get("lines") or []
    return str(lines[0].get("text") or "") if lines else ""


def package_production(
    slug: str,
    *,
    niche_data: Path | None = None,
    no_llm: bool = False,
    transport: llm.Transport | None = None,
    config: PackageConfig | None = None,
) -> dict[str, Any]:
    """Run the packaging stage for one production. Never uploads anything."""
    config = load_config() if config is None else config
    timeline, script, concepts, sources, out_dir, film = _load_production(slug)
    fmt = timeline_format(timeline)
    duration = _duration_seconds(timeline)
    timing = _audio_timing(slug)
    chapters = (
        build_chapters(script, timing, duration) if fmt.name == "landscape" else []
    )
    niche_path = niche_data if niche_data is not None else default_niche_path(config)
    niche = load_niche(niche_path)
    mismatches = build_srt_from_script(timeline, script)
    sources = cited_sources(script, sources, _research_markdown(slug))
    topic = _topic(script, concepts)
    hook = _hook(script)
    credits = music_credits(timeline)  # Tier 0, and it fails before any model call
    footer = _description_footer(script, film)
    captions_copy = film.get("captions_path") if film else None
    install_cover(slug, out_dir)

    if no_llm:
        out_dir.mkdir(parents=True, exist_ok=True)
        if captions_copy is not None:
            (out_dir / "captions.srt").write_bytes(Path(captions_copy).read_bytes())
            cues: list[Any] = list(timeline.get("captions") or [])
        else:
            cues = write_srt(timeline.get("captions") or [], out_dir / "captions.srt")
        reference = title_features(
            topic, niche, topic=topic, hook=hook, banned_phrases=config.banned_phrases
        )
        payload = {
            "slug": slug,
            "mode": "no-llm",
            "srt_cue_count": len(cues),
            "srt_mismatches": mismatches,
            "niche": {
                "source": niche.source,
                "rows": len(niche.rows),
                "tokens": len(niche.token_stats),
            },
            "reference_title": {"title": reference.title, **reference.as_dict()},
            "credits": credits,
            "format": fmt.name,
            "chapters": chapters,
            "out_dir": str(out_dir),
        }
        (out_dir / "niche_features.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        if credits:  # the licence block is Tier 0, so a dry run can write it too
            description_path = out_dir / "description.md"
            existing = (
                description_path.read_text(encoding="utf-8")
                if description_path.exists()
                else ""
            )
            packaged = existing.strip() and not existing.lstrip().startswith(
                NO_LLM_DESCRIPTION_NOTE
            )
            base = existing if packaged else "\n\n".join(
                part
                for part in (NO_LLM_DESCRIPTION_NOTE, footer, _sources_section(sources))
                if part
            )
            description_path.write_text(
                clean_dashes(_with_credits(base, credits)) + "\n", encoding="utf-8"
            )
        return payload

    draft, packager_result = generate_packaging(
        script,
        concepts,
        niche,
        config,
        production=slug,
        transport=transport,
        fmt=fmt,
        minutes=(duration / 60.0) if duration else None,
    )
    report, judge_result = judge_titles(
        list(draft.titles),
        script,
        concepts,
        packager_model_key=packager_result.model_key,
        production=slug,
        transport=transport,
    )
    rows = rank_titles(
        draft, report, niche, config, topic=topic, hook=hook
    )
    return write_outputs(
        slug=slug,
        timeline=timeline,
        script=script,
        sources=sources,
        draft=draft,
        rows=rows,
        niche=niche,
        mismatches=mismatches,
        models={
            "packager": {
                "model_key": packager_result.model_key,
                "model_id": packager_result.model_id,
            },
            "judge": {
                "model_key": judge_result.model_key,
                "model_id": judge_result.model_id,
            },
        },
        out_dir=out_dir,
        config=config,
        credits=credits,
        chapters=chapters,
        fmt=fmt,
        footer=footer,
        captions_copy=captions_copy,
    )

#!/usr/bin/env python3
"""Niche Radar: measure every candidate niche the same way, every week.

Pipeline per niche: expand its seed queries with YouTube search autocomplete ->
harvest recent long-form uploads with yt-dlp (via `tools/niche-scan`) -> drop videos
whose title shares no topic word with the niche -> profile the top channels plus
breakout candidates -> compute one fixed set of metrics -> diff against the newest
previous snapshot. "Early" becomes a measurable trend (rising breakout rate, new
channels winning, low saturation) instead of a guess.

The relevance gate matters: YouTube search answers any query with trending videos, so
without it a GTA 6 trailer inflates one niche's demand, breakout rate and newcomers.

No API keys, no model calls, no network beyond youtube.com and Google autocomplete.

    python3 tools/niche-radar/radar.py                    # all niches, full scan
    python3 tools/niche-radar/radar.py --niches money-psychology,engineering-logistics
    python3 tools/niche-radar/radar.py --report-only      # recompute from today's caches
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import re
import statistics as st
import sys
import urllib.parse
from collections import Counter
from pathlib import Path
from typing import Callable, NamedTuple

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NICHE_SCAN_PATH = ROOT / "tools" / "niche-scan" / "niche_scan.py"
DEFAULT_SEEDS = HERE / "seeds.yaml"
SUGGEST_URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q="

# Every lifecycle rule and every "is this early?" cutoff lives here, so a threshold
# change is one edit and the digest stays comparable week to week.
#
# No lifecycle cut is an absolute count. A count of big channels says "how many I
# sampled", not "how crowded the niche is": 40-channel and 500-channel samples of the
# same market would read as different labels. Every cut below is a share of views or a
# minimum sample size, so doubling the sample cannot move a niche between labels.
THRESHOLDS: dict[str, float] = {
    "long_form_seconds": 180,      # shorter than this is a Short, not a candidate
    "demand_days": 30,             # "demand" looks at uploads this recent
    "demand_top": 30,              # ... and takes the 30 most-viewed of them
    "demand_min_n": 5,             # ... and is unknown below this many videos
    "recent_days": 60,             # "recent" = this young; breakout rate and both shares
    "small_subs": 10_000,          # a small channel: fewer subscribers than this
    "breakout_multiple": 50,       # a breakout video gets this many x its subs in views
    "new_channel_days": 120,       # "newcomer" = oldest listed upload this young
    "big_subs": 100_000,           # a big channel: this many subscribers or more
    "small_win_top": 50,           # small_win_share is over this many most-viewed videos
    # Lifecycle, in this order of evidence:
    "min_recent_videos": 20,               # fewer recent measured videos than this: Unknown
    "emerging_small_win_share": 0.20,      # small channels in the most-watched top 50
    "emerging_big_view_share_max": 0.40,   # big channels take less than this of views
    "emerging_newcomers": 3,               # at least this many new channels winning
    "saturated_big_view_share": 0.80,      # big channels take this much of views ...
    "saturated_small_win_share_max": 0.05, # ... and small ones have stopped winning
    "crowded_big_view_share": 0.60,        # else big channels taking this much is Crowded
    "max_breakouts": 8,
    "subtopics": 6,
    "spill_examples": 3,           # dropped titles shown in the snapshot and digest
    "unusable_share": 0.20,        # flag a query above this share of unreadable rows
}

STOPWORDS = frozenset("""
a about after all also an and any are as at be been before being but by can could did do
does for from get got had has have he her here him his how i if in into is it its just
like me more most my no not now of on one only or other our out over she so some than
that the their them then there these they this those to too up us very was we were what
when where which who why will with would you your
""".split())


def _fold(word: str) -> str:
    """Simple plural folding: `savings` -> `saving`, `prices` -> `price`, `studies` -> `study`."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes", "zes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


# Words that say nothing about a topic: a title matching only these is not in the niche.
# Folded before use, so `mistakes` is covered by `mistake`.
GENERIC = frozenset(_fold(word) for word in """
video videos guide guides explained explain why how what best top new real truth you
your mistakes things stuff life make makes made get got want needs need actually really
everything anything something nothing ways tips feel work works every old dont cant wont
didnt doesnt isnt arent youre thats year
""".split())

RISKS = ("low", "medium", "high")

# Title words that mark entertainment, gaming or music, which YouTube search pushes into
# every niche's results. A title carrying one is dropped for every niche unless that
# niche's own `keywords:` list names the word (`trailer` for trucking, say). Entries
# with a space are matched as phrases; the rest as whole words.
OFF_TOPIC = (
    "gta", "gameplay", "walkthrough", "playthrough", "minecraft", "roblox", "fortnite",
    "valorant", "pubg", "speedrun", "mod", "mods", "dlc", "trailer", "mv", "lyrics",
    "remix", "official music video", "vlog", "prank", "asmr", "reaction", "unboxing",
)

_NICHE_SCAN = None


def niche_scan():
    """`tools/niche-scan/niche_scan.py`, loaded by path (the folder name has a dash)."""
    global _NICHE_SCAN
    if _NICHE_SCAN is None:
        spec = importlib.util.spec_from_file_location("niche_scan", NICHE_SCAN_PATH)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load {NICHE_SCAN_PATH}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _NICHE_SCAN = module
    return _NICHE_SCAN


# ---------------------------------------------------------------- seeds
def load_seeds(path: Path | str) -> list[dict]:
    """The niche list from seeds.yaml (`niches:`), seeds normalised to strings."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    niches = []
    for entry in raw.get("niches") or []:
        item = dict(entry)
        item["seeds"] = [str(seed).strip() for seed in entry.get("seeds") or [] if str(seed).strip()]
        if entry.get("keywords"):
            item["keywords"] = [str(word).strip() for word in entry["keywords"] if str(word).strip()]
        niches.append(item)
    return niches


# ---------------------------------------------------------------- expand
def suggest_url(seed: str) -> str:
    return SUGGEST_URL + urllib.parse.quote_plus(seed)


def parse_suggestions(text: str) -> list[str]:
    """Google's firefox-client payload: [query, [suggestion, ...]]."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list) or len(data) < 2 or not isinstance(data[1], list):
        return []
    return [item.strip() for item in data[1] if isinstance(item, str) and item.strip()]


def expand(
    seeds: list[str],
    cache_path: Path | str,
    limit: int | None = None,
    fetch: Callable[[str], str] | None = None,
    quiet: bool = False,
) -> list[str]:
    """Seed plus autocomplete suggestions, deduped, capped, cached per day.

    A failed or empty request falls back to the seed alone: autocomplete is a nice
    broadening of the query, never a prerequisite for the run.
    """
    if fetch is None:
        fetch = lambda url: niche_scan().http_get(url)  # noqa: E731
    cache_file = Path(cache_path)
    cache: dict[str, list[str]] = {}
    if cache_file.exists():
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except ValueError:
            cache = {}

    queries: list[str] = []
    seen: set[str] = set()

    def add(query: str) -> None:
        key = query.lower()
        if query and key not in seen:
            seen.add(key)
            queries.append(query)

    clean = [str(seed).strip() for seed in seeds if str(seed).strip()]
    # Every curated seed survives a small cap; suggestions fill the rest.
    for seed in clean:
        add(seed)

    for seed in clean:
        if seed in cache:
            suggestions = [str(item) for item in cache[seed]]
        else:
            try:
                text = fetch(suggest_url(seed))
            except Exception:  # autocomplete is optional; the seed always runs
                text = ""
            suggestions = parse_suggestions(text)
            if not suggestions and not quiet:
                print(f"! autocomplete returned nothing for {seed!r}; using the seed alone",
                      file=sys.stderr)
            cache[seed] = suggestions
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps(cache, indent=1, sort_keys=True), encoding="utf-8")
        for query in suggestions:
            add(query)
    return queries[:limit] if limit else queries


# ---------------------------------------------------------------- relevance
def content_words(text: str) -> set[str]:
    """Folded lowercase content words of a phrase: no stopwords, no numbers, no apostrophes."""
    flat = str(text).lower().replace("'", "").replace("\u2019", "")
    return {
        _fold(word) for word in re.findall(r"[a-z]+", flat)
        if len(word) >= 3 and word not in STOPWORDS
    }


def niche_vocabulary(niche: dict, queries: list[str] | None = None) -> set[str]:
    """The words that put a video in this niche: seeds + expanded queries + `keywords:`.

    Generic words never enter the vocabulary, so a title matching only "how", "top" or
    "mistakes" can never qualify. Empty when the niche has neither seeds nor keywords.
    """
    words: set[str] = set()
    for text in list(niche.get("seeds") or []) + list(queries or []) + list(niche.get("keywords") or []):
        words |= content_words(text)
    return words - GENERIC


_OFF_TOPIC_PHRASES = tuple(word for word in OFF_TOPIC if " " in word)
_OFF_TOPIC_WORDS = frozenset(word for word in OFF_TOPIC if " " not in word)


def off_topic_word(title: str) -> str | None:
    """The OFF_TOPIC word or phrase a title carries, or None.

    Whole words and multi-word phrases, so `mod` does not match `model`. Case and
    punctuation are ignored.
    """
    text = " " + " ".join(re.findall(r"[a-z0-9]+", str(title).lower())) + " "
    for phrase in _OFF_TOPIC_PHRASES:
        if f" {phrase} " in text:
            return phrase
    words = set(text.split())
    for word in _OFF_TOPIC_WORDS:
        if word in words:
            return word
    return None


def relevant_title(title: str, vocabulary: set[str], allowed: set[str] | frozenset[str] = frozenset()) -> bool:
    """True when the title is on topic for a niche.

    A title with an OFF_TOPIC word is refused even when its vocabulary matches, because
    the word says what the video really is. A niche that names that word in its own
    `keywords:` list (`allowed`) keeps it: a trucking niche may talk about trailers.
    """
    off_topic = off_topic_word(title)
    if off_topic is not None and off_topic not in allowed:
        return False
    return bool(content_words(title) & vocabulary)


def gate_vocabulary(niche: dict, queries: list[str] | None = None) -> tuple[set[str], set[str]]:
    """The vocabulary for a niche and the OFF_TOPIC words its own keywords allow."""
    return niche_vocabulary(niche, queries), niche_keywords(niche)


def niche_keywords(niche: dict) -> set[str]:
    """The words of a niche's own `keywords:` list, folded plus as written."""
    words: set[str] = set()
    for text in niche.get("keywords") or []:
        clean = str(text).strip().lower()
        if not clean:
            continue
        words.add(clean)
        words |= set(re.findall(r"[a-z0-9]+", clean))
        words.add(_fold(clean))
    return words


def harvest_gate(rows: list[dict], vocabulary: set[str], allowed: set[str] | frozenset[str] = frozenset()) -> dict:
    """Split harvested rows by title relevance, before any metric or channel is touched.

    YouTube search answers nearly any query with the same trending videos, so a GTA 6
    clip can arrive under "psychology of spending". Counting those inflates demand,
    breakout rate and newcomers for the wrong reason. Titles carrying an OFF_TOPIC word
    are dropped whatever their vocabulary says, unless `allowed` (the niche's own
    keywords) names that word. `spill` keeps the dropped count and the biggest dropped
    titles so the digest can show what was filtered. Rows with
    no channel or no views are counted per query: a query that yields mostly those is a
    sampling hole, and the digest must say so instead of reading it as thin demand.
    """
    kept: list[dict] = []
    dropped: dict[str, int] = {}
    spill_ids: set[str] = set()
    totals: Counter[str] = Counter()
    unusable: Counter[str] = Counter()
    for row in rows:
        query = str(row.get("q") or "").strip()
        if query:
            totals[query] += 1
            if not row.get("channel_id") or not row.get("views"):
                unusable[query] += 1
        title = str(row.get("title") or "").strip()
        if relevant_title(title, vocabulary, allowed):
            kept.append(row)
            continue
        # A video several queries returned is one dropped video, not one per query.
        spill_ids.add(str(row.get("id") or title))
        if title:
            dropped[title] = max(dropped.get(title, 0), int(row.get("views") or 0))

    examples = sorted(dropped.items(), key=lambda item: (-item[1], item[0]))
    flagged = [
        {"q": query, "unusable": count, "rows": totals[query],
         "share": round(count / totals[query], 3)}
        for query, count in unusable.items()
        if count and count / totals[query] > THRESHOLDS["unusable_share"]
    ]
    flagged.sort(key=lambda item: (-item["share"], item["q"]))
    return {
        "rows": kept,
        "spill": len(spill_ids),
        "spill_examples": [title for title, _ in examples[: int(THRESHOLDS["spill_examples"])]],
        "unusable_queries": flagged,
    }


# ---------------------------------------------------------------- harvest
def load_harvest(path: Path | str) -> list[dict]:
    """Harvest cache rows; a missing or half-written cache reads as empty."""
    file = Path(path)
    if not file.is_file():
        return []
    rows = []
    for line in file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def harvest_queries(rows: list[dict]) -> list[str]:
    """The queries a harvest actually ran, in row order, deduped.

    The relevance vocabulary must mirror the harvest: deriving it from these rows makes
    `--run` and `--report-only` filter the same videos, whatever query cap was used.
    """
    return list(dict.fromkeys(
        str(row["q"]) for row in rows if row.get("q")
    ))


def long_form(rows: list[dict], min_seconds: int | None = None) -> list[dict]:
    """Deduped long-form videos with views, duration and a channel.

    Relevance is settled earlier, by `harvest_gate`: by the time rows reach here the
    titles already share a topic word with the niche.
    """
    floor = min_seconds if min_seconds is not None else THRESHOLDS["long_form_seconds"]
    kept: dict[str, dict] = {}
    for row in rows:
        video_id = row.get("id")
        duration = row.get("duration")
        views = row.get("views")
        if not video_id or not row.get("channel_id"):
            continue
        if not isinstance(duration, (int, float)) or duration < floor:
            continue
        if not isinstance(views, (int, float)) or views <= 0:
            continue
        best = kept.get(video_id)
        if best is None or views > best["views"]:
            kept[video_id] = row
    return list(kept.values())


def top_channels(videos: list[dict], limit: int) -> list[str]:
    """Channel ids by summed views of their harvested videos in this niche."""
    totals: dict[str, int] = {}
    for video in videos:
        cid = video.get("channel_id") or ""
        totals[cid] = totals.get(cid, 0) + int(video.get("views") or 0)
    ranked = sorted(totals, key=lambda cid: (-totals[cid], cid))
    return ranked[:limit]


def cross_query_channels(rows: list[dict]) -> set[str]:
    """Channels whose video title was harvested under 2+ of the niche's queries.

    Runs on the raw rows, not on `long_form`: dedupe keeps one `q` per video, so the
    cross-query signal only exists before it. A video several search intents all find
    is what "this subject is in demand" looks like before the channel is big.
    """
    seen: dict[tuple[str, str], set[str]] = {}
    for row in rows:
        cid = row.get("channel_id")
        title = str(row.get("title") or "").strip().lower()
        query = str(row.get("q") or "").strip().lower()
        if cid and title and query:
            seen.setdefault((cid, title), set()).add(query)
    return {cid for (cid, _), queries in seen.items() if len(queries) >= 2}


def select_channels(rows: list[dict], incumbents: int, candidates: int) -> dict[str, list[str]]:
    """Channels to profile: incumbents by summed views PLUS breakout candidates.

    Summed views alone selects only channels that are already big, and a breakout is a
    channel under 10k subs: with an incumbents-only sample `breakout_rate` and
    `newcomers` are 0 by construction. So candidates are ranked by their single best
    harvested video instead (one 300k video on a 2k-sub channel is exactly the point),
    with cross-query channels first because they were found under several search
    intents. Cross-query channels count toward the cap but are never dropped for it.
    """
    videos = long_form(rows)
    champions = top_channels(videos, incumbents)
    chosen = set(champions)
    best: dict[str, int] = {}
    for video in videos:
        cid = video.get("channel_id") or ""
        best[cid] = max(best.get(cid, 0), int(video.get("views") or 0))
    # Long-form only: a channel with just Shorts in the harvest can never break out here.
    cross = (cross_query_channels(rows) & set(best)) - chosen
    cross_list = sorted(cross, key=lambda cid: (-best.get(cid, 0), cid))
    by_views = sorted(
        (cid for cid in best if cid not in chosen and cid not in cross),
        key=lambda cid: (-best[cid], cid),
    )
    picks = cross_list + by_views[: max(candidates - len(cross_list), 0)]
    return {"channels": champions + picks, "incumbents": champions, "candidates": picks}


def profile_cached(
    channels: dict[str, dict],
    cache_path: Path | str,
    offline: bool = False,
    workers: int = 8,
) -> dict:
    """Channel profiles, reusing every channel already in the shared day cache."""
    cache_file = Path(cache_path)
    known: dict[str, dict] = {}
    if cache_file.exists():
        try:
            known = json.loads(cache_file.read_text(encoding="utf-8"))
        except ValueError:
            known = {}
    missing = [cid for cid in channels if cid not in known]
    if missing and not offline:
        scan = niche_scan()
        partial = cache_file.with_name(cache_file.stem + "-new.json")
        fresh = scan.profile_all({cid: channels[cid] for cid in missing}, str(partial), workers=workers)
        known.update(fresh)
        partial.unlink(missing_ok=True)
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(known), encoding="utf-8")
    return known


# ---------------------------------------------------------------- metrics
def _age_index(profiles: dict) -> dict[str, float]:
    """video id -> age in days, from the channel profiles of the harvest."""
    index: dict[str, float] = {}
    for profile in profiles.values():
        for item in profile.get("longform") or []:
            if item.get("id") and item.get("age_days") is not None:
                index[item["id"]] = float(item["age_days"])
    return index


def _video_age(video: dict, index: dict[str, float], today: dt.date) -> float | None:
    age = index.get(video.get("id"))
    if age is not None:
        return age
    if video.get("age_days") is not None:
        return float(video["age_days"])
    published = video.get("published")
    if published:
        try:
            return float((today - dt.date.fromisoformat(str(published)[:10])).days)
        except ValueError:
            return None
    return None


def _median(values: list[int]) -> int | None:
    return int(round(st.median(values))) if values else None


def subtopics(titles: list[str], limit: int | None = None) -> list[str]:
    """Most common title bigrams, lowercased, stopwords removed, once per video."""
    cap = limit or int(THRESHOLDS["subtopics"])
    counts: Counter[str] = Counter()
    for title in titles:
        words = [w for w in re.findall(r"[a-z0-9']+", title.lower()) if w not in STOPWORDS]
        counts.update({" ".join(pair) for pair in zip(words, words[1:])})
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [gram for gram, _ in ranked[:cap]]


class Verdict(NamedTuple):
    """A lifecycle label, its confidence, and why it is low (empty when confident)."""

    lifecycle: str
    confidence: str
    note: str


def lifecycle(
    measured_recent: int,
    small_channels: int,
    small_win_share: float,
    big_view_share: float,
    newcomers: int,
) -> Verdict:
    """Unknown > Emerging > Saturated > Crowded > Rising, in that order of evidence.

    `small_win_share` and `big_view_share` are shares of views, so the label survives a
    change of sample size. A count of big channels would not: with 500 profiled channels
    every niche clears any absolute cut, and the label says nothing.
    """
    if measured_recent < THRESHOLDS["min_recent_videos"]:
        return Verdict("Unknown (too few recent videos)", "low",
                       f"only {measured_recent} recent videos with a known channel")
    if not small_channels:
        return Verdict("Unknown (sample has no small channels)", "low",
                       "no profiled channel under 10k subs")
    if (small_win_share >= THRESHOLDS["emerging_small_win_share"]
            and big_view_share < THRESHOLDS["emerging_big_view_share_max"]
            and newcomers >= THRESHOLDS["emerging_newcomers"]):
        return Verdict("Emerging", "ok", "")
    if (big_view_share >= THRESHOLDS["saturated_big_view_share"]
            and small_win_share < THRESHOLDS["saturated_small_win_share_max"]):
        return Verdict("Saturated", "ok", "")
    if big_view_share >= THRESHOLDS["crowded_big_view_share"]:
        return Verdict("Crowded", "ok", "")
    return Verdict("Rising", "ok", "")


def niche_metrics(videos: list[dict], profiles: dict, today: dt.date) -> dict:
    """The fixed weekly measurement of one niche. Pure: no network, no clock beyond `today`.

    `demand` describes what the niche's successful recent videos get, not what every
    harvested upload gets: the median view count of a tiny channel's 12-view upload is
    not demand. `small_win_share` and `big_view_share` describe who gets the views, as
    shares, so they mean the same thing at any sample size.
    """
    index = _age_index(profiles)
    totals: dict[str, int] = {}
    ages: dict[str, float | None] = {}
    for video in videos:
        cid = video.get("channel_id") or ""
        totals[cid] = totals.get(cid, 0) + int(video.get("views") or 0)
        ages[video.get("id")] = _video_age(video, index, today)

    subs_by_channel = {
        cid: int(profile.get("subs") or 0) for cid, profile in profiles.items()
    }

    # Demand: the niche's recent hits. Only profiled channels have a measured age, and
    # only their better uploads say what a viewer will watch today.
    demand_values = sorted(
        (
            int(video["views"]) for video in videos
            if video.get("channel_id") in profiles
            and ages.get(video.get("id")) is not None
            and ages[video["id"]] <= THRESHOLDS["demand_days"]
        ),
        reverse=True,
    )[: int(THRESHOLDS["demand_top"])]
    demand = (
        _median(demand_values)
        if len(demand_values) >= THRESHOLDS["demand_min_n"] else None
    )

    recent = [
        video for video in videos
        if ages.get(video.get("id")) is not None
        and ages[video["id"]] <= THRESHOLDS["recent_days"]
    ]

    breakout_videos = []
    breakout_channels: set[str] = set()
    for video in recent:
        subs = subs_by_channel.get(video.get("channel_id") or "")
        if not subs or subs >= THRESHOLDS["small_subs"]:
            continue
        if int(video.get("views") or 0) < THRESHOLDS["breakout_multiple"] * subs:
            continue
        breakout_channels.add(video.get("channel_id") or "")
        breakout_videos.append({
            "id": video.get("id"),
            "title": video.get("title") or "",
            "channel": video.get("channel") or video.get("channel_id") or "",
            "subs": int(subs),
            "views": int(video.get("views") or 0),
            "multiple": round(int(video["views"]) / subs, 1),
            "age_days": ages[video["id"]],
        })
    breakout_videos.sort(key=lambda item: -item["multiple"])
    # Denominator: recent videos whose channel subs are known, so the rate is a rate
    # over a real sample and not over videos that could never break out.
    measured = [
        video for video in recent
        if subs_by_channel.get(video.get("channel_id") or "")
    ]
    rate = round(len(breakout_videos) / len(measured), 3) if measured else 0.0

    newcomer_channels = 0
    for cid in breakout_channels:
        known = [
            float(item["age_days"]) for item in (profiles.get(cid) or {}).get("longform") or []
            if item.get("age_days") is not None
        ]
        if known and max(known) <= THRESHOLDS["new_channel_days"]:
            newcomer_channels += 1

    # Who gets the views: a share of recent measured views, and a share of the recent
    # videos a viewer actually watches. Both are sample-size independent by construction.
    measured_views = sum(int(video.get("views") or 0) for video in measured)
    big_views = sum(
        int(video.get("views") or 0) for video in measured
        if subs_by_channel.get(video.get("channel_id") or "", 0) >= THRESHOLDS["big_subs"]
    )
    big_view_share = round(big_views / measured_views, 3) if measured_views else 0.0

    top_recent = sorted(
        measured, key=lambda video: (-int(video.get("views") or 0), str(video.get("id") or ""))
    )[: int(THRESHOLDS["small_win_top"])]
    small_wins = sum(
        1 for video in top_recent
        if subs_by_channel.get(video.get("channel_id") or "", 0) < THRESHOLDS["small_subs"]
    )
    small_win_share = round(small_wins / len(top_recent), 3) if top_recent else 0.0

    total_views = sum(totals.values())
    top_share = round(max(totals.values()) / total_views, 3) if total_views else 0.0
    big_channels = sum(
        1 for subs in subs_by_channel.values() if subs >= THRESHOLDS["big_subs"]
    )
    small_channels = sum(
        1 for subs in subs_by_channel.values() if 0 < subs < THRESHOLDS["small_subs"]
    )

    verdict = lifecycle(len(measured), small_channels, small_win_share, big_view_share,
                        newcomer_channels)

    return {
        "videos": len(videos),
        "channels": len(totals),
        "profiled_channels": len(profiles),
        "demand": demand,
        "demand_n": len(demand_values),
        "breakout_rate": rate,
        "breakout_denominator": len(measured),
        "breakouts": breakout_videos[: int(THRESHOLDS["max_breakouts"])],
        "newcomers": newcomer_channels,
        "small_win_share": small_win_share,
        "big_view_share": big_view_share,
        "top_channel_share": top_share,
        "big_channels": big_channels,
        "lifecycle": verdict.lifecycle,
        "confidence": verdict.confidence,
        "confidence_note": verdict.note,
        "subtopics": subtopics([video["title"] for video in breakout_videos]),
    }


# ---------------------------------------------------------------- trend
def load_previous(out_dir: Path | str, today: dt.date) -> dict | None:
    """Newest snapshot strictly older than `today`, or None."""
    best: tuple[dt.date, Path] | None = None
    for path in Path(out_dir).glob("radar-*.json"):
        match = re.fullmatch(r"radar-(\d{4}-\d{2}-\d{2})\.json", path.name)
        if not match:
            continue
        try:
            day = dt.date.fromisoformat(match.group(1))
        except ValueError:
            continue
        if day < today and (best is None or day > best[0]):
            best = (day, path)
    if best is None:
        return None
    try:
        return json.loads(best[1].read_text(encoding="utf-8"))
    except ValueError:
        return None


def attach_trends(niches: list[dict], previous: dict | None) -> list[dict]:
    """Per-niche deltas against the previous snapshot; no history is stated, not hidden."""
    before = {row.get("id"): row for row in (previous or {}).get("niches") or []}
    for niche in niches:
        old = before.get(niche.get("id"))
        if old is None:
            niche["trend"] = None
            niche["history"] = "not enough history yet"
            continue
        demand, old_demand = niche.get("demand"), old.get("demand")
        niche["trend"] = {
            "breakout_rate_delta": round(
                float(niche.get("breakout_rate") or 0) - float(old.get("breakout_rate") or 0), 3
            ),
            "demand_delta_pct": (
                round(100 * (demand - old_demand) / old_demand, 1)
                if demand and old_demand else None
            ),
            "newcomers_delta": int(niche.get("newcomers") or 0) - int(old.get("newcomers") or 0),
        }
    return niches


def trend_arrow(trend: dict | None) -> str:
    if not trend:
        return "–"
    delta = float(trend.get("breakout_rate_delta") or 0)
    if delta >= 0.005:
        return "↑"
    if delta <= -0.005:
        return "↓"
    return "→"


# ---------------------------------------------------------------- output
def _views(value: int | None) -> str:
    return "n/a" if value is None else niche_scan().fmt(value)


def _trend_text(niche: dict) -> str:
    trend = niche.get("trend")
    if not trend:
        return niche.get("history") or "not enough history yet"
    parts = [f"breakout rate {trend['breakout_rate_delta']:+.3f}"]
    if trend.get("demand_delta_pct") is not None:
        parts.append(f"demand {trend['demand_delta_pct']:+.1f}%")
    parts.append(f"newcomers {trend['newcomers_delta']:+d}")
    return ", ".join(parts)


def render_markdown(payload: dict) -> str:
    lines = [
        f"# Niche radar — {payload['date']}",
        "",
        f"{len(payload['niches'])} candidate niches · search window: last {payload['window']} · "
        f"seeds: {payload['seeds_file']}",
        "",
        "Deterministic weekly measurement (autocomplete -> harvest -> channel profiles). "
        "Long-form only (>= 180 s). No model calls, no API keys.",
        "",
        "| niche | lifecycle | demand (30 d) | breakout rate | small-channel wins | big-channel view share | newcomers | risk | style fit | trend |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for niche in payload["niches"]:
        lines.append(
            f"| {niche.get('name') or niche.get('id')} | {niche['lifecycle']} | "
            f"{_views(niche.get('demand'))} | {niche['breakout_rate']:.0%} | "
            f"{niche['small_win_share']:.0%} | {niche['big_view_share']:.0%} | "
            f"{niche['newcomers']} | {niche.get('risk') or 'n/a'} | "
            f"{niche.get('style_fit') or 'none yet'} | {trend_arrow(niche.get('trend'))} |"
        )

    for niche in payload["niches"]:
        lines += ["", f"## {niche.get('name') or niche.get('id')} — {niche['lifecycle']}", ""]
        sample = niche.get("sample") or {}
        confidence = (
            f" · confidence low: {niche.get('confidence_note')}"
            if niche.get("confidence") == "low" else ""
        )
        lines.append(
            f"- profiled {niche.get('profiled_channels', 0)} channels "
            f"({sample.get('incumbents', 0)} incumbents + {sample.get('candidates', 0)} "
            f"candidates){confidence}"
        )
        lines.append(
            f"- {niche['videos']} long-form videos across {niche['channels']} channels; "
            f"typical views for a recent hit {_views(niche.get('demand'))} "
            f"(top {niche.get('demand_n', 0)} of the last "
            f"{int(THRESHOLDS['demand_days'])} days)"
        )
        lines.append(
            f"- small channels (< 10k subs) made {niche['small_win_share']:.0%} of the "
            f"{int(THRESHOLDS['small_win_top'])} most-watched recent videos; channels at "
            f"100k+ subs took {niche['big_view_share']:.0%} of recent views; top channel "
            f"holds {niche['top_channel_share']:.0%} of harvested views"
        )
        lines.append(
            f"- breakouts at {niche['breakout_rate']:.0%} of recent videos; "
            f"{niche['newcomers']} new channel(s) already winning; "
            f"{niche['big_channels']} big channel(s) profiled"
        )
        if niche.get("spill"):
            examples = niche.get("spill_examples") or []
            shown = ", ".join(f"“{title}”" for title in examples)
            lines.append(
                f"- filtered {niche['spill']} off-topic videos (e.g. {shown})"
                if shown else f"- filtered {niche['spill']} off-topic videos"
            )
        for item in niche.get("unusable_queries") or []:
            lines.append(
                f"- unusable rows in query “{item['q']}”: {item['unusable']}/{item['rows']} "
                f"have no views or channel ({item['share']:.0%}), so it contributes no signal"
            )
        lines.append(
            f"- risk {niche.get('risk') or 'n/a'} · style {niche.get('style_fit') or 'none yet'} · "
            f"report score {niche.get('report_score')} · trend: {_trend_text(niche)}"
        )
        if niche["breakouts"]:
            lines += ["", "Top breakouts:", ""]
            for row in niche["breakouts"][:3]:
                age = row["age_days"]
                age_text = f"{age:.0f} d" if age is not None else "age unknown"
                lines.append(
                    f"- {niche_scan().fmt(row['subs'])} subs -> {niche_scan().fmt(row['views'])} "
                    f"({row['multiple']:.0f}x, {age_text}) — {row['channel']}: {row['title']}"
                )
        if niche["subtopics"]:
            lines += ["", "Sub-topics: " + ", ".join(niche["subtopics"])]
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------- run
def _select(niches: list[dict], wanted: str | None) -> list[dict]:
    if not wanted:
        return niches
    ids = [item.strip() for item in wanted.split(",") if item.strip()]
    known = {niche["id"] for niche in niches}
    unknown = [item for item in ids if item not in known]
    if unknown:
        sys.exit(f"unknown niche id(s): {', '.join(unknown)}; have {', '.join(sorted(known))}")
    return [niche for niche in niches if niche["id"] in ids]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", default=str(DEFAULT_SEEDS), help="seeds.yaml path")
    parser.add_argument("--max-queries-per-niche", type=int, default=12)
    parser.add_argument("--niches", default=None, help="comma-separated niche ids")
    parser.add_argument("--window", default="month", choices=["today", "week", "month", "year"])
    parser.add_argument("--channels-per-niche", type=int, default=40)
    parser.add_argument("--candidates-per-niche", type=int, default=40,
                        help="breakout candidates per niche (best single video + cross-query)")
    parser.add_argument("--report-only", action="store_true", help="recompute from today's caches")
    parser.add_argument("--out", default="research/niches", help="snapshot directory")
    parser.add_argument("--cache", default=".cache/niche-radar")
    parser.add_argument("--quiet", action="store_true", help="no progress lines on stderr")
    args = parser.parse_args(argv)

    day = dt.date.today()
    stamp = day.isoformat()
    out_dir = Path(args.out)
    cache_dir = Path(args.cache)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    say = (lambda *a, **k: None) if args.quiet else (lambda msg: print(msg, file=sys.stderr, flush=True))

    niches = _select(load_seeds(args.seeds), args.niches)

    if not args.report_only:
        niche_scan().YTDLP = niche_scan().find_ytdlp()

    videos_by_niche: dict[str, list[dict]] = {}
    picks_by_niche: dict[str, dict] = {}
    gates_by_niche: dict[str, dict] = {}
    measured_niches: list[dict] = []
    for niche in niches:
        nid = niche["id"]
        harvest_path = cache_dir / f"harvest-{stamp}-{nid}.jsonl"
        expand_path = cache_dir / f"expand-{stamp}.json"
        if args.report_only:
            rows = load_harvest(harvest_path)
            if not rows:
                say(f"! no harvest cache for {nid}; skipped (run --run first)")
                continue
        else:
            queries = expand(
                niche["seeds"],
                expand_path,
                limit=args.max_queries_per_niche,
                quiet=args.quiet,
            )
            say(f"expand: {nid} -> {len(queries)} queries")
            rows = niche_scan().harvest(queries, args.window, str(harvest_path))

        vocabulary = niche_vocabulary(niche, harvest_queries(rows))
        gate = harvest_gate(rows, vocabulary, niche_keywords(niche))
        rows = gate["rows"]
        videos_by_niche[nid] = long_form(rows)
        picks_by_niche[nid] = select_channels(
            rows, args.channels_per_niche, args.candidates_per_niche
        )
        gates_by_niche[nid] = gate
        measured_niches.append(niche)
        say(f"harvest: {nid} {len(videos_by_niche[nid])} long-form videos "
            f"(filtered {gate['spill']} off-topic); "
            f"profile {len(picks_by_niche[nid]['channels'])} channels "
            f"({len(picks_by_niche[nid]['incumbents'])} incumbents + "
            f"{len(picks_by_niche[nid]['candidates'])} candidates)")
        for item in gate["unusable_queries"]:
            say(f"! unusable rows: {item['unusable']}/{item['rows']} of query "
                f"{item['q']!r} have no views or channel")

    if not measured_niches:
        sys.exit("no niches measured: no harvest cache for today, so run without --report-only")

    wanted: dict[str, dict] = {}
    focus: dict[str, set[str]] = {}
    for nid, pick in picks_by_niche.items():
        focus[nid] = set(pick["channels"])
        for cid in focus[nid]:
            wanted.setdefault(cid, {"name": ""})
    profiles = profile_cached(
        wanted, cache_dir / f"channels-{stamp}.json", offline=args.report_only
    )
    say(f"profile: {len(profiles)} channels known ({len(wanted)} wanted)")
    missing = [cid for cid in wanted if cid not in profiles]
    if missing:
        say(f"! {len(missing)} of {len(wanted)} selected channels have no profile, so their "
            f"videos are unmeasured; rerun with --run to fill the cache")

    measured = []
    for niche in measured_niches:
        videos = videos_by_niche[niche["id"]]
        own_profiles = {cid: profiles[cid] for cid in focus[niche["id"]] if cid in profiles}
        metrics = niche_metrics(videos, own_profiles, day)
        pick = picks_by_niche[niche["id"]]
        gate = gates_by_niche[niche["id"]]
        row = {
            "id": niche["id"],
            **metrics,
            "spill": gate["spill"],
            "spill_examples": gate["spill_examples"],
            "unusable_queries": gate["unusable_queries"],
            "sample": {
                "incumbents": sum(1 for cid in pick["incumbents"] if cid in own_profiles),
                "candidates": sum(1 for cid in pick["candidates"] if cid in own_profiles),
            },
        }
        for key in ("name", "risk", "rpm_band", "style_fit", "report_score"):
            row[key] = niche.get(key)
        measured.append(row)

    previous = load_previous(out_dir, day)
    attach_trends(measured, previous)
    payload = {
        "date": stamp,
        "window": args.window,
        "seeds_file": str(args.seeds),
        "niches": measured,
    }

    json_path = out_dir / f"radar-{stamp}.json"
    md_path = out_dir / f"radar-{stamp}.md"
    json_path.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(payload), encoding="utf-8")
    say(f"write: {json_path} and {md_path}")
    print(str(md_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""YouTube niche scanner: finds small channels breaking out in a topic space.

Pipeline: harvest recent uploads via yt-dlp searches -> filter to niche titles ->
profile candidate channels (subs, per-video views, upload age) from channel pages
and RSS -> rank topics, breakouts, sustained risers and format hooks.

Prints a compact digest (a few hundred tokens) and writes a full markdown report.
No API keys, no model calls, no network beyond youtube.com.

    python3 niche_scan.py                      # core query set, ~8 min
    python3 niche_scan.py --set full           # every query, ~15 min
    python3 niche_scan.py --report-only        # reuse today's cached harvest
    python3 niche_scan.py --window week --channels 120
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import json
import os
import re
import shutil
import statistics as st
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
NOW = dt.datetime.now(dt.timezone.utc)
TODAY = NOW.strftime("%Y-%m-%d")

# ---------------------------------------------------------------- filter config
NICHE = re.compile(
    r"what if|what happens|why |how |explained|science|physics|chemis|biolog|brain|"
    r"body|space|universe|atom|ocean|deep sea|\bcell|dimension|paradox|quantum|human|"
    r"earth|gravity|light|time|black hole|evolution|microscop|bacteria|anatomy|neuron|"
    r"dna|protein|energy|magnet|sleep|survive|secret|hidden", re.I)
EXCLUDE = re.compile(
    r"trailer|official|movie|season |episode|gameplay|song|music video|dance|nursery|"
    r"cocomelon|prank|vlog|reaction|celebrity|\bnews\b|politics|highlights|full movie|"
    r"teaser|review|podcast|interview", re.I)

# off-niche content that leaks through keyword filters
BRAND = re.compile(
    r"microsoft|colors\b|wion|report|agency|university|official|news|studios?$|\btv\b|films?$", re.I)

OFF_NICHE = re.compile(
    r"gta|skibidi|godzilla|ghidorah|tv man|anime|mane 6|quran|democrat|convocation|"
    r"cities skylines|\bvr\b|doflamingo|manhwa|minecraft|fortnite|naruto|hazbin|"
    r"pregnant|cold ceo|novel|chapter \d|sung by|fandub|rubik|kdrama|drama|"
    r"lord of the rings|harry potter|marvel|star wars|pokemon|minecraft", re.I)

TOPICS = {
    "deep sea / ocean": r"deep sea|ocean|abyss|trench|underwater|sea creature|squid|anglerfish|mariana",
    "black holes / relativity": r"black hole|event horizon|relativity|time dilation|speed of light|wormhole|neutron star",
    "human body hypotheticals": r"your body|bladder|toilet|lung|kidney|sweat|hair|teeth|nail|stomach|blood|heart|skin|sleep|blink|breath|hold your",
    "sleep & dreams": r"sleep|dream|insomnia|nightmare",
    "space scale & simulation": r"universe|solar system|planet|galaxy|voyager|light-year|simulation|big bang|nasa|mars|moon|saturn|jupiter",
    "physics thought experiments": r"paradox|thought experiment|quantum|entangle|infinity|fourth dimension|dimension|antimatter|gravity",
    "micro world / cells": r"bacteria|cell|virus|microscop|dna|atom|protein|parasite|fungus|mold",
    "brain & perception": r"brain|memory|perception|optic|hallucinat|conscious|deja vu|\biq\b|glitch",
    "survival / extreme": r"survive|extreme|pressure|deepest|hottest|coldest|vacuum|lava|nuclear|radiation",
    "evolution & animals": r"evolution|extinct|dinosaur|specie|animal|insect|spider|shark|ant\b|dodo|orca|rabbit",
}

TOPIC_RE = re.compile("|".join(TOPICS.values()), re.I)

FORMATS = {
    "second-person body constraint": r"you were|you woke|you had|you never|you stayed|you became|you stopped|you shrunk|you fell|you get stuck|you had to",
    "pest / creature retaliation": r"\bant\b|ants\b|cockroach|roach|spider|wasp|bee\b|mosquito|termite|rat\b|fly\b|housefly|snail|slug",
    "timeline decomposition": r"hour by hour|day by day|second by second|minute by minute|at different distances|simulation|size comparison|timeline",
    "serialised 'every X'": r"every planet|every place|every animal|every country|everyone on earth|every way|all the ways",
    "scale / numbers in title": r"\b\d{2,}[,.]?\d*\s*(years?|days?|hours?|km|kilomet|miles?|feet|degrees|subs|times|%)",
}

# ---------------------------------------------------------------- helpers
def find_ytdlp() -> str:
    for cand in (shutil.which("yt-dlp"), os.path.expanduser("~/.local/bin/yt-dlp"),
                 os.path.expanduser("~/bin/yt-dlp")):
        if cand and os.path.exists(cand):
            return cand
    try:
        import yt_dlp  # noqa: F401
        return f"{sys.executable} -m yt_dlp"
    except ImportError:
        sys.exit("yt-dlp not found. Install with: python3 -m pip install --user -U yt-dlp")


def yt(args: list[str], timeout: int = 300) -> str:
    cmd = YTDLP.split() + ["--no-warnings"] + args
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        return ""


def http_get(url: str, timeout: int = 25) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception:
        return ""


def walk(o, kw):
    if isinstance(o, dict):
        if kw in o:
            yield o[kw]
        for v in o.values():
            yield from walk(v, kw)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, kw)


def num(s) -> int | None:
    s = str(s).replace(",", "").strip().lower()
    m = re.match(r"([\d.]+)\s*(k|m|b|thousand|million|billion)?", s)
    if not m:
        return None
    mult = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6,
            "b": 1e9, "billion": 1e9}.get(m.group(2) or "", 1)
    return int(float(m.group(1)) * mult)


AGE = re.compile(r"(\d+)\s*(second|minute|hour|hr|day|week|wk|month|mo|year|yr)s?\s+ago", re.I)
UNIT = {"second": 1 / 86400, "minute": 1 / 1440, "hour": 1 / 24, "hr": 1 / 24, "day": 1,
        "week": 7, "wk": 7, "month": 30, "mo": 30, "year": 365, "yr": 365}


def age_days(txt: str) -> float | None:
    m = AGE.search(txt or "")
    return round(int(m.group(1)) * UNIT[m.group(2).lower()], 2) if m else None


def init_data(html: str):
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


# window -> youtube search filter protobuf (field 1: 2=today 3=week 4=month 5=year, 2=video)
def search_filter(window: str) -> str:
    import base64
    days = {"today": 2, "week": 3, "month": 4, "year": 5}[window]
    inner = bytes([0x08, days, 0x10, 0x01])
    return base64.urlsafe_b64encode(bytes([0x12, len(inner)]) + inner).decode()


# ---------------------------------------------------------------- harvest
def load_queries(path: str, which: str) -> list[str]:
    out, section = [], None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
                continue
            if section in (which, "all") or (which == "full" and section == "core"):
                out.append(line)
    if not out:
        sys.exit(f"no queries found in {path} for set '{which}'")
    return out


def harvest(queries: list[str], window: str, cache: str, workers: int = 4) -> list[dict]:
    if os.path.exists(cache):
        rows = [json.loads(l) for l in open(cache)]
        print(f"harvest: reusing cache ({len(rows)} rows)", file=sys.stderr)
        return rows
    sp = search_filter(window)

    def one(q: str) -> list[dict]:
        url = (f"https://www.youtube.com/results?search_query="
               f"{urllib.parse.quote_plus(q)}&sp={sp}")
        got = []
        for attempt in range(3):                      # youtube returns empty when throttled
            got = []
            for line in yt(["--flat-playlist", "--dump-json", url]).splitlines():
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("_type") != "url":
                    continue
                got.append({"q": q, "id": d.get("id"), "channel_id": d.get("channel_id"),
                            "channel": d.get("channel"), "title": d.get("title"),
                            "duration": d.get("duration"), "views": d.get("view_count")})
            if got:
                break
            time.sleep(4 * (attempt + 1))
        print(f"  {'!' if not got else ' '} {q!r} -> {len(got)}", file=sys.stderr, flush=True)
        return got

    rows = []
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for got in ex.map(one, queries):
            rows += got
    with open(cache, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(f"harvest: {len(rows)} rows from {len(queries)} queries", file=sys.stderr)
    return rows


def niche_videos(rows: list[dict], min_views: int, min_dur: int = 20, max_dur: int = 7200) -> list[dict]:
    seen = {}
    for r in rows:
        t = r.get("title") or ""
        if not r.get("channel_id") or r.get("views") is None or r.get("duration") is None:
            continue
        if not (min_dur <= r["duration"] <= max_dur) or r["views"] < min_views:
            continue
        if not NICHE.search(t) or EXCLUDE.search(t):
            continue
        prev = seen.get(r["id"])
        if prev is None or r["views"] > prev["views"]:
            seen[r["id"]] = r
    return list(seen.values())


# ---------------------------------------------------------------- channel profile
def parse_tab(html: str) -> list[dict]:
    d = init_data(html)
    if d is None:
        return []
    out = []
    for kw in ("lockupViewModel", "shortsLockupViewModel"):
        for it in walk(d, kw):
            blob = json.dumps(it)
            m = re.search(r"/vi/([\w-]{11})/", blob) or re.search(r"shorts-shelf-item-([\w-]{11})", blob)
            if not m:
                continue
            texts = []
            for c in walk(it, "contentMetadataViewModel"):
                for r in c.get("metadataRows") or []:
                    for p in r.get("metadataParts") or []:
                        t = (p.get("text") or {}).get("content")
                        if t:
                            texts.append(t)
            views = None
            for t in texts:
                if re.search(r"view", t, re.I) or re.fullmatch(r"[\d.]+[kmb]?", t.strip(), re.I):
                    views = num(t)
                    if views is not None:
                        break
            if views is None:
                mv = re.search(r"([\d,.]+[kmb]?)\s*(thousand|million|billion)?\s*views",
                               it.get("accessibilityText") or "", re.I)
                if mv:
                    views = num(mv.group(1) + (mv.group(2) or ""))
            ad = None
            for t in texts:
                ad = age_days(t)
                if ad is not None:
                    break
            title = None
            for t in walk(it, "title"):
                if isinstance(t, dict) and t.get("content"):
                    title = t["content"]
                    break
            out.append({"id": m.group(1), "views": views, "age_days": ad, "title": title})
    seen, res = set(), []
    for x in out:
        if x["id"] in seen or x["views"] is None:
            continue
        seen.add(x["id"])
        res.append(x)
    return res


def subs_of(d) -> int | None:
    if d is None:
        return None
    for c in walk(d, "contentMetadataViewModel"):
        for r in c.get("metadataRows") or []:
            for p in r.get("metadataParts") or []:
                m = re.match(r"([\d.]+[kmb]?)\s+subscribers",
                             (p.get("text") or {}).get("content") or "", re.I)
                if m:
                    return num(m.group(1))
    return None


def rss_ages(cid: str) -> dict[str, float]:
    feed = http_get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
    out = {}
    for mid, pub in re.findall(r"<yt:videoId>([\w-]+)</yt:videoId>.*?<published>([^<]+)</published>",
                               feed, re.S):
        try:
            d0 = dt.datetime.fromisoformat(pub.replace("Z", "+00:00"))
            out[mid] = round((NOW - d0).total_seconds() / 86400, 2)
        except Exception:
            pass
    return out


def profile(cid: str) -> dict:
    vhtml = http_get(f"https://www.youtube.com/channel/{cid}/videos")
    d = init_data(vhtml)
    longform = parse_tab(vhtml)
    subs = subs_of(d)
    shorts = []
    if len(longform) < 12:
        shtml = http_get(f"https://www.youtube.com/channel/{cid}/shorts")
        shorts = parse_tab(shtml)
        if subs is None:
            subs = subs_of(init_data(shtml))
    ages = rss_ages(cid)
    for x in longform + shorts:
        if x["age_days"] is None and x["id"] in ages:
            x["age_days"] = ages[x["id"]]
    return {"channel_id": cid, "subs": subs, "longform": longform, "shorts": shorts}


def profile_all(channels: dict, cache: str, workers: int = 8) -> dict:
    if os.path.exists(cache):
        prof = json.load(open(cache))
        print(f"profile: reusing cache ({len(prof)} channels)", file=sys.stderr)
        return prof
    prof = {}
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(profile, cid): cid for cid in channels}
        for f in cf.as_completed(futs):
            p = f.result()
            prof[p["channel_id"]] = p
            if len(prof) % 25 == 0:
                print(f"  profiled {len(prof)}/{len(channels)}", file=sys.stderr, flush=True)
    json.dump(prof, open(cache, "w"))
    return prof


# ---------------------------------------------------------------- analysis
def analyse(vids: list[dict], profiles: dict, seeds: dict, hot_views: int, recent_days: float) -> dict:
    def items(p):
        return [x for x in (p.get("longform", []) + p.get("shorts", [])) if x.get("views")]

    def recent(p):
        return [x for x in items(p) if (x.get("age_days") or 99) <= recent_days]

    def med(xs):
        return st.median(xs) if xs else 0

    # topic demand
    buckets: dict[str, dict] = {}
    for v in vids:
        if v["views"] < hot_views:
            continue
        tl = (v["title"] or "").lower()
        for name, pat in TOPICS.items():
            if re.search(pat, tl):
                b = buckets.setdefault(name, {"views": [], "chs": {}})
                b["views"].append(v["views"])
                b["chs"][v["channel_id"]] = b["chs"].get(v["channel_id"], 0) + 1
                break
    topics = []
    for name, b in buckets.items():
        vs = sorted(b["views"])
        n = len(vs)
        topch = max(b["chs"].values())
        topshare = sum(vs[-topch:]) / sum(vs)
        p90 = vs[min(n - 1, max(0, int(round(0.9 * (n - 1)))))]
        topics.append({"topic": name, "videos": n, "channels": len(b["chs"]),
                       "median": int(med(vs)), "p90": int(max(p90, med(vs))),
                       "top_share": round(topshare, 2)})
    topics.sort(key=lambda t: -t["median"])

    # format hooks among hot videos
    formats = {k: 0 for k in FORMATS}
    hot = [v for v in vids if v["views"] >= hot_views]
    for v in hot:
        tl = (v["title"] or "").lower()
        for k, pat in FORMATS.items():
            if re.search(pat, tl):
                formats[k] += 1
    formats = dict(sorted(formats.items(), key=lambda kv: -kv[1]))

    breakouts, risers, fading = [], [], []
    for cid, p in profiles.items():
        subs = p.get("subs") or 0
        name = (seeds.get(cid) or {}).get("name") or cid
        rec = recent(p)
        if len(rec) < 2:
            continue
        best = max(rec, key=lambda x: x["views"])
        title = best.get("title") or ""
        if subs and subs <= 300_000 and best["views"] >= subs * 3 \
                and (NICHE.search(title) or TOPIC_RE.search(title)) \
                and not OFF_NICHE.search(title + " " + name):
            breakouts.append({"channel": name, "cid": cid, "subs": subs,
                              "views": best["views"], "mult": round(best["views"] / subs, 1),
                              "age": best.get("age_days"), "title": title,
                              "median": int(med([x["views"] for x in rec]))})
        hits = [x for x in rec if x["views"] >= max(50_000, subs * 5)]
        if subs <= 300_000 and len(hits) >= 3:
            risers.append({"channel": name, "cid": cid, "subs": subs, "hits": len(hits),
                           "seq": [int(x["views"]) for x in rec[:6]],
                           "title": hits[0].get("title") or ""})
        if subs >= 500_000 and len(rec) >= 5 and name and not OFF_NICHE.search(name) \
                and not BRAND.search(name):
            # an explainer incumbent that is fading: newest uploads far below its own recent middle
            on = sum(1 for x in rec if NICHE.search(x.get("title") or ""))
            newest = med([x["views"] for x in rec[:2]])
            prior = med([x["views"] for x in rec[2:8]])
            if on >= len(rec) * 0.5 and prior and newest <= prior * 0.5:
                fading.append({"channel": name, "subs": subs, "median": int(newest),
                               "seq": [int(x["views"]) for x in rec[:4]]})
    breakouts.sort(key=lambda r: -r["mult"])
    risers.sort(key=lambda r: -r["hits"])
    fading.sort(key=lambda r: -r["subs"])
    return {"topics": topics, "formats": formats, "breakouts": breakouts,
            "risers": risers, "fading": fading,
            "stats": {"videos": len(vids), "hot_videos": len(hot),
                      "channels": len({v["channel_id"] for v in vids}),
                      "profiled": len(profiles)}}


# ---------------------------------------------------------------- output
def fmt(n: int) -> str:
    """Compact but not lossy: 480, 1.6k, 33k, 1.2M."""
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n/1_000:.0f}k"
    if n >= 1_000:
        return f"{n/1_000:.1f}k".replace(".0k", "k")
    return str(n)


def digest(a: dict, window: str, args) -> str:
    s = a["stats"]
    out = [f"niche-scan {TODAY} [{window}{', long-form included' if args.max_dur > 240 else ''}] "
           f"{s['videos']} videos / {s['channels']} channels / {s['hot_videos']} hot / {s['profiled']} profiled"]
    out.append("")
    out.append("TOPICS by median views (hot videos)  [top-channel share: lower = more winnable]")
    for t in a["topics"][:args.top_topics]:
        out.append(f"  {t['topic']:<28} {t['videos']:>3}v {t['channels']:>3}ch  med {fmt(t['median']):>6}  "
                   f"p90 {fmt(t['p90']):>6}  top {t['top_share']*100:>3.0f}%")
    out.append("")
    out.append("BREAKOUTS  subs -> best recent video (x subs)")
    for b in a["breakouts"][:args.top_rows]:
        out.append(f"  {fmt(b['subs']):>6} subs -> {fmt(b['views']):>6} ({b['mult']:.0f}x)  "
                   f"{b['channel'][:24]:<24} {(b['title'] or '')[:56]}")
    out.append("")
    out.append("SUSTAINED RISERS  (3+ recent uploads at 5x subs)")
    for r in a["risers"][:args.top_rows]:
        out.append(f"  {r['channel'][:24]:<24} {fmt(r['subs']):>6} subs  {r['hits']} hits  "
                   f"{[fmt(x) for x in r['seq']]}")
    out.append("")
    out.append("FORMAT HOOKS in hot titles: " + ", ".join(f"{k} {v}" for k, v in a["formats"].items()))
    if a["fading"]:
        out.append("FADING INCUMBENTS: " + ", ".join(
            f"{f['channel'][:20]} {fmt(f['subs'])}->{fmt(f['median'])}" for f in a["fading"][:5]))
    return "\n".join(out)


def render(a: dict, window: str, args) -> str:
    s = a["stats"]
    L = [f"# YouTube niche scan — {TODAY}", "",
         f"Window: last {window} · {s['videos']} niche videos · {s['channels']} channels · "
         f"{s['profiled']} channels profiled · hot threshold {fmt(args.hot)} views.", "",
         "Auto-generated by `niche_scan.py` (yt-dlp search + channel page scrape). "
         "Single snapshot: no watch-time or retention data. Ages are rounded by YouTube.", "",
         "## Topics by median views", "",
         "| topic | videos | channels | median | p90 | top-channel share |", "|---|---|---|---|---|---|"]
    for t in a["topics"]:
        thin = " (thin sample)" if t["videos"] < 5 else ""
        L.append(f"| {t['topic']} | {t['videos']} | {t['channels']} | {fmt(t['median'])} | "
                 f"{fmt(t['p90'])} | {t['top_share']*100:.0f}%{thin} |")
    L += ["", "## Small-channel breakouts", "", "| subs | video views | x subs | age (days) | channel | video |",
          "|---|---|---|---|---|---|"]
    for b in a["breakouts"]:
        L.append(f"| {b['subs']:,} | {b['views']:,} | {b['mult']:.0f}x | {b['age']} | {b['channel']} | "
                 f"{(b['title'] or '').replace('|', '/')} |")
    L += ["", "## Sustained risers (3+ recent uploads at 5x subs)", ""]
    for r in a["risers"]:
        L.append(f"- **{r['channel']}** — {r['subs']:,} subs, {r['hits']} hits, recent: "
                 f"{', '.join(format(x, ',') for x in r['seq'])} — {r['title']}")
    L += ["", "## Format hooks in hot titles", ""]
    for k, v in a["formats"].items():
        L.append(f"- {k}: {v}")
    if a["fading"]:
        L += ["", "## Fading incumbents (>=500k subs, recent median < 60k)", ""]
        for f in a["fading"]:
            L.append(f"- {f['channel']} — {f['subs']:,} subs, recent median {f['median']:,}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- main
def main() -> None:
    global YTDLP
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default="core", choices=["core", "full", "all"], help="query set to run")
    ap.add_argument("--queries", default=os.path.join(HERE, "queries.txt"))
    ap.add_argument("--window", default="month", choices=["today", "week", "month", "year"])
    ap.add_argument("--channels", type=int, default=200, help="channels to profile")
    ap.add_argument("--hot", type=int, default=50_000, help="views threshold for 'hot' videos")
    ap.add_argument("--recent-days", type=float, default=45.0)
    ap.add_argument("--min-dur", type=int, default=20, help="seconds")
    ap.add_argument("--max-dur", type=int, default=7200, help="seconds")
    ap.add_argument("--min-views", type=int, default=8_000, help="search-side floor before profiling")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="research", help="report directory")
    ap.add_argument("--cache", default=".cache/niche-scan")
    ap.add_argument("--report-only", action="store_true", help="reuse today's caches")
    ap.add_argument("--recompute", action="store_true", help="ignore today's caches")
    ap.add_argument("--top-rows", type=int, default=8)
    ap.add_argument("--top-topics", type=int, default=10)
    ap.add_argument("--json", metavar="PATH", help="also dump the full analysis as JSON")
    ap.add_argument("--quiet", action="store_true", help="write files, print only the report path")
    args = ap.parse_args()

    YTDLP = find_ytdlp()
    os.makedirs(args.cache, exist_ok=True)
    if args.recompute:
        for f in ("harvest", "channels"):
            p = os.path.join(args.cache, f"{f}-{TODAY}-{args.window}.jsonl" if f == "harvest"
                             else f"{f}-{TODAY}.json")
            if os.path.exists(p):
                os.remove(p)

    if args.report_only:
        hcache = os.path.join(args.cache, f"harvest-{TODAY}-{args.window}.jsonl")
        if not os.path.exists(hcache):
            sys.exit(f"--report-only needs {hcache}; run a full scan first")
        rows = [json.loads(l) for l in open(hcache)]
    else:
        rows = harvest(load_queries(args.queries, args.set), args.window,
                       os.path.join(args.cache, f"harvest-{TODAY}-{args.window}.jsonl"),
                       workers=args.workers)

    vids = niche_videos(rows, args.min_views, args.min_dur, args.max_dur)
    print(f"niche videos: {len(vids)}", file=sys.stderr)
    seeds = {}
    for v in vids:
        s = seeds.setdefault(v["channel_id"], {"name": v["channel"], "best": 0, "n": 0})
        s["best"] = max(s["best"], v["views"])
        s["n"] += 1
    ranked = sorted(seeds, key=lambda c: (-seeds[c]["best"], -seeds[c]["n"]))[:args.channels]
    profiles = profile_all({c: seeds[c] for c in ranked},
                           os.path.join(args.cache, f"channels-{TODAY}.json"),
                           workers=max(args.workers + 2, 6))

    analysis = analyse(vids, profiles, seeds, args.hot, args.recent_days)
    os.makedirs(args.out, exist_ok=True)
    report = os.path.join(args.out, f"niche-scan-{TODAY}.md")
    open(report, "w").write(render(analysis, args.window, args))
    if args.json:
        json.dump(analysis, open(args.json, "w"), indent=1)

    if args.quiet:
        print(report)
    else:
        print(digest(analysis, args.window, args))
        print(f"\nreport: {report}")


if __name__ == "__main__":
    main()

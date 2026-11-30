"""`tools/niche-radar/radar.py`: metrics, lifecycle, trend, seeds and fallbacks.

No network: harvest rows and channel profiles are built in the test, and the
autocomplete fetch is injected.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RADAR_PATH = ROOT / "tools" / "niche-radar" / "radar.py"
SEEDS_PATH = ROOT / "tools" / "niche-radar" / "seeds.yaml"

TODAY = dt.date(2026, 11, 28)


def _load_tool():
    spec = importlib.util.spec_from_file_location("niche_radar_tool", RADAR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


radar = _load_tool()


# --- fixtures --------------------------------------------------------------
def _video(vid, cid, channel, views, title="A title", duration=600):
    return {
        "q": "seed query",
        "id": vid,
        "channel_id": cid,
        "channel": channel,
        "title": title,
        "duration": duration,
        "views": views,
    }


CORE_PROFILES = {
    "small_a": {
        "channel_id": "small_a",
        "subs": 500,
        "longform": [
            {"id": "v1", "age_days": 10},
            {"id": "v2", "age_days": 100},
            {"id": "v3", "age_days": 200},
        ],
    },
    "small_b": {
        "channel_id": "small_b",
        "subs": 1000,
        "longform": [
            {"id": "v4", "age_days": 5},
            {"id": "v5", "age_days": 40},
            {"id": "v6", "age_days": 90},
        ],
    },
    "big1": {
        "channel_id": "big1",
        "subs": 200_000,
        "longform": [
            {"id": "v6", "age_days": 20},
            {"id": "v7", "age_days": 50},
        ],
    },
}

CORE_VIDEOS = [
    _video("v1", "small_a", "Small A", 200_000, "How the Scam Works"),
    _video("v2", "small_a", "Small A", 80_000, "Why the Money Vanishes"),
    _video("v3", "small_a", "Small A", 60_000, "The Old Trick"),
    _video("v4", "small_b", "Small B", 100_000, "How the Scam Ends"),
    _video("v5", "small_b", "Small B", 1_000, "Small Upload"),
    _video("v6", "big1", "Big One", 500_000, "How the Money Works"),
    _video("v7", "big1", "Big One", 400_000, "Why It Costs More"),
]


def _profiles(*channels):
    return {
        cid: {"channel_id": cid, "subs": subs,
              "longform": [{"id": f"{cid}{index}", "age_days": age} for index in range(2)]}
        for cid, subs, age in channels
    }


def _channel(cid, subs, count, views, age=10, title="A title"):
    """A profiled channel plus `count` videos of `views` each, `age` days old."""
    profile = {"channel_id": cid, "subs": subs,
               "longform": [{"id": f"{cid}{index}", "age_days": age} for index in range(count)]}
    videos = [_video(f"{cid}{index}", cid, cid.upper(), views, title) for index in range(count)]
    return profile, videos


def _combine(*parts):
    """Merge `_channel` parts into one (profiles, videos) pair."""
    profiles: dict[str, dict] = {}
    videos: list[dict] = []
    for profile, rows in parts:
        profiles[profile["channel_id"]] = profile
        videos += rows
    return profiles, videos


def _duplicate(parts, factor):
    """The same fixture `factor` times over, with distinct channel ids and the same ratios."""
    copies = []
    for index in range(factor):
        for profile, rows in parts:
            cid = f"{profile['channel_id']}{index}"
            copies.append((
                {**profile, "channel_id": cid,
                 "longform": [{**item, "id": f"{cid}_{item['id']}"}
                              for item in profile["longform"]]},
                [{**video, "id": f"{cid}_{video['id']}", "channel_id": cid} for video in rows],
            ))
    return copies


# --- metrics ---------------------------------------------------------------
def test_metrics_exact_values():
    metrics = radar.niche_metrics(CORE_VIDEOS, CORE_PROFILES, TODAY)

    assert metrics["videos"] == 7
    assert metrics["channels"] == 3
    # Recent (<= 30 d): v1, v4, v6. Three is under the minimum of five, so demand is
    # unknown rather than the median of a sample too small to mean anything.
    assert metrics["demand"] is None
    assert metrics["demand_n"] == 3
    # 5 videos are <= 60 d old; 2 of them break out (400x and 100x)
    assert metrics["breakout_rate"] == 0.4
    assert [row["id"] for row in metrics["breakouts"]] == ["v1", "v4"]
    assert metrics["breakouts"][0]["multiple"] == 400.0
    assert metrics["breakouts"][1]["subs"] == 1_000
    # big1 owns 900k of the 1.201M recent views.
    assert metrics["big_view_share"] == 0.749
    # Of the 5 most-watched recent videos, 3 are on channels under 10k subs.
    assert metrics["small_win_share"] == 0.6
    # small_b's oldest listed upload is 90 d old, small_a's is 200 d
    assert metrics["newcomers"] == 1
    assert metrics["top_channel_share"] == 0.671
    assert metrics["big_channels"] == 1
    # 5 recent videos is below the 20-video minimum: say Unknown, not Crowded.
    assert metrics["lifecycle"] == "Unknown (too few recent videos)"
    assert metrics["confidence"] == "low"
    assert metrics["confidence_note"] == "only 5 recent videos with a known channel"
    assert "demand_all" not in metrics


def test_metrics_without_ages_has_no_demand_and_no_breakouts():
    videos = [_video("x1", "c1", "C1", 50_000)]
    profiles = {"c1": {"channel_id": "c1", "subs": 100, "longform": []}}
    metrics = radar.niche_metrics(videos, profiles, TODAY)
    assert metrics["demand"] is None
    assert metrics["demand_n"] == 0
    assert metrics["breakout_rate"] == 0.0
    assert metrics["breakouts"] == []


def test_demand_is_the_median_of_the_top_30_recent_videos():
    profile = {"channel_id": "c1", "subs": 5_000,
               "longform": [{"id": f"d{index}", "age_days": 10} for index in range(1, 41)]}
    videos = [_video(f"d{index}", "c1", "C1", index * 1_000) for index in range(1, 41)]
    metrics = radar.niche_metrics(videos, {"c1": profile}, TODAY)

    assert metrics["demand_n"] == 30
    # The top 30 run 40k down to 11k; the median of 30 values is (26k + 25k) / 2.
    assert metrics["demand"] == 25_500


def test_demand_ignores_old_uploads():
    recent = {"channel_id": "c1", "subs": 5_000,
              "longform": [{"id": f"n{index}", "age_days": 10} for index in range(5)]}
    old = {"channel_id": "c2", "subs": 5_000,
           "longform": [{"id": f"o{index}", "age_days": 200} for index in range(5)]}
    videos = [_video(f"n{index}", "c1", "C1", (index + 1) * 100_000) for index in range(5)]
    videos += [_video(f"o{index}", "c2", "C2", 9_000_000) for index in range(5)]
    metrics = radar.niche_metrics(videos, {"c1": recent, "c2": old}, TODAY)

    # 100k..500k; the 9M uploads are a year old and are not demand today.
    assert metrics["demand_n"] == 5
    assert metrics["demand"] == 300_000


def test_demand_is_null_below_five_recent_videos():
    profile = {"channel_id": "c1", "subs": 5_000,
               "longform": [{"id": f"d{index}", "age_days": 10} for index in range(4)]}
    videos = [_video(f"d{index}", "c1", "C1", 10_000) for index in range(4)]
    metrics = radar.niche_metrics(videos, {"c1": profile}, TODAY)

    assert metrics["demand_n"] == 4
    assert metrics["demand"] is None


def test_shares_are_exact():
    profiles, videos = _combine(
        _channel("big", 200_000, 13, 1_000_000),
        _channel("mid", 50_000, 3, 1_000_000),
        _channel("small", 1_000, 4, 1_000_000),
    )
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    # 13M of the 20M recent views belong to the 200k-sub channel.
    assert metrics["big_view_share"] == 0.65
    # 4 of the 20 most-watched recent videos are on the 1k-sub channel.
    assert metrics["small_win_share"] == 0.2


def test_small_win_share_counts_only_the_50_most_watched():
    parts = [_channel("big", 200_000, 45, 1_000_000)]
    parts.append((
        {"channel_id": "small", "subs": 1_000,
         "longform": [{"id": f"small{index}", "age_days": 10} for index in range(10)]},
        [_video(f"small{index}", "small", "SMALL", 2_000_000 if index < 8 else 10)
         for index in range(10)],
    ))
    profiles, videos = _combine(*parts)
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    # The top 50 = 8 small hits + 42 big ones; the two 10-view uploads are below the cut.
    assert metrics["small_win_share"] == 0.16


def test_lifecycle_emerging():
    profiles, videos = _combine(*[
        _channel(cid, subs, 8, 200_000) for cid, subs in (("s1", 100), ("s2", 200), ("s3", 300))
    ])
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    assert metrics["breakout_rate"] == 1.0
    assert metrics["small_win_share"] == 1.0
    assert metrics["big_view_share"] == 0.0
    assert metrics["newcomers"] == 3
    assert metrics["lifecycle"] == "Emerging"


def test_lifecycle_saturated():
    # A small channel is in the sample, so "no small wins" is evidence, not a gap.
    parts = [_channel(f"c{index}", 150_000, 5, 1_000_000) for index in range(9)]
    parts.append(_channel("minnow", 900, 1, 100))
    profiles, videos = _combine(*parts)
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    assert metrics["big_view_share"] == 1.0
    assert metrics["small_win_share"] < 0.05
    assert metrics["confidence"] == "ok"
    assert metrics["lifecycle"] == "Saturated"


def test_lifecycle_crowded():
    profiles, videos = _combine(
        _channel("big", 200_000, 13, 1_000_000),
        _channel("mid", 50_000, 3, 1_000_000),
        _channel("small", 1_000, 4, 1_000_000),
    )
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    assert metrics["big_view_share"] == 0.65
    assert metrics["lifecycle"] == "Crowded"


def test_lifecycle_rising():
    profiles, videos = _combine(
        _channel("m1", 50_000, 13, 50_000),
        _channel("m2", 50_000, 12, 50_000),
        _channel("small", 500, 1, 10),
    )
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    assert metrics["big_view_share"] == 0.0
    assert metrics["small_win_share"] == 0.038
    assert metrics["newcomers"] == 0
    assert metrics["lifecycle"] == "Rising"


def test_the_same_fixture_tenfold_keeps_the_label():
    # Shares, not counts: the same market with ten times the channels must read the
    # same, because a bigger sample of it is not a more crowded market.
    base = [_channel("s1", 100, 8, 200_000),
            _channel("s2", 200, 8, 200_000),
            _channel("s3", 300, 8, 200_000),
            _channel("big", 200_000, 6, 100_000)]
    profiles, videos = _combine(*base)
    one = radar.niche_metrics(videos, profiles, TODAY)

    more_profiles, more_videos = _combine(*_duplicate(base, 10))
    ten = radar.niche_metrics(more_videos, more_profiles, TODAY)

    assert ten["videos"] == one["videos"] * 10
    assert ten["big_view_share"] == one["big_view_share"]
    assert ten["small_win_share"] >= radar.THRESHOLDS["emerging_small_win_share"]
    assert ten["lifecycle"] == one["lifecycle"] == "Emerging"


# --- sampling --------------------------------------------------------------
def _aged_profile(cid, subs, *ages):
    """A profile whose listed uploads are the videos `ages` names at those ages."""
    return {"channel_id": cid, "subs": subs,
            "longform": [{"id": vid, "age_days": age} for vid, age in ages]}


def test_candidate_sampling_profiles_the_small_channel_incumbents_miss():
    rows = [_video(f"b{index}", "big1", "Big One", 400_000) for index in range(40)]
    rows += [_video(f"t{index}", "tiny", "Tiny Two K", 120_000, "One Video, 120k Views")
             for index in range(20)]
    videos = radar.long_form(rows)
    # The incumbents-only sample ranks summed views, so `tiny` never makes the cut.
    assert radar.top_channels(videos, 1) == ["big1"]

    pick = radar.select_channels(rows, incumbents=1, candidates=5)
    assert pick["incumbents"] == ["big1"]
    assert pick["candidates"] == ["tiny"]

    profiles = {
        "big1": _aged_profile("big1", 200_000, ("b0", 100), ("b1", 100)),
        "tiny": _aged_profile("tiny", 2_000, *[(f"t{index}", 5) for index in range(20)]),
    }
    # Old sample: big channels only, nothing recent -> no sample, no verdict.
    old = radar.niche_metrics(videos, {"big1": profiles["big1"]}, TODAY)
    assert old["breakout_rate"] == 0.0
    assert old["breakout_denominator"] == 0
    assert old["confidence"] == "low"
    assert old["lifecycle"] == "Unknown (too few recent videos)"

    # New sample: `tiny` is profiled and its 120k views over 2k subs is a breakout.
    new = radar.niche_metrics(videos, profiles, TODAY)
    assert new["breakout_rate"] == 1.0
    assert new["breakout_denominator"] == 20
    # The snapshot keeps the 8 biggest breakouts, all from the small channel here.
    assert [row["multiple"] for row in new["breakouts"]] == [60.0] * 8
    assert {row["channel"] for row in new["breakouts"]} == {"Tiny Two K"}
    assert new["newcomers"] == 1
    assert new["confidence"] == "ok"


def test_low_confidence_unknown_when_no_small_channel_is_profiled():
    profiles, videos = _combine(
        _channel("big_a", 150_000, 12, 50_000),
        _channel("big_b", 300_000, 12, 90_000),
    )
    metrics = radar.niche_metrics(videos, profiles, TODAY)

    assert metrics["big_channels"] == 2
    assert metrics["confidence"] == "low"
    assert metrics["lifecycle"] == "Unknown (sample has no small channels)"
    assert metrics["confidence_note"] == "no profiled channel under 10k subs"

    row = {"id": "x", "name": "X", **metrics,
           "sample": {"incumbents": 2, "candidates": 0}}
    markdown = radar.render_markdown({"date": "2026-11-28", "window": "month",
                                      "seeds_file": "seeds.yaml", "niches": [row]})
    assert "profiled 2 channels (2 incumbents + 0 candidates) · confidence low" in markdown
    assert "confidence low: no profiled channel under 10k subs" in markdown
    assert "Unknown (sample has no small channels)" in markdown


def test_candidate_flag_caps_the_sample():
    rows = [_video(f"v{index}", f"c{index}", f"C{index}", 100_000 - index * 1_000)
            for index in range(1, 6)]
    assert radar.select_channels(rows, incumbents=1, candidates=2)["candidates"] == ["c2", "c3"]
    assert radar.select_channels(rows, incumbents=1, candidates=0)["channels"] == ["c1"]
    assert len(radar.select_channels(rows, incumbents=0, candidates=5)["candidates"]) == 5


def test_cross_query_title_is_a_candidate_before_a_bigger_single_query_one():
    rows = [
        _video("x1", "tiny", "Tiny", 1_000, "The Same Hit"),
        {**_video("x1", "tiny", "Tiny", 1_000, "The Same Hit"), "q": "another query"},
        {**_video("y1", "quiet", "Quiet", 900_000, "Quiet One"), "q": "third query"},
    ]
    pick = radar.select_channels(rows, incumbents=0, candidates=1)
    assert pick["candidates"] == ["tiny"]  # found by 2 queries; `quiet` only by one


def test_subtopics_drop_stopwords_and_count_once_per_video():
    titles = ["How the Scam Works", "How the Scam Works Again", "Why Scams Spread"]
    grams = radar.subtopics(titles)
    words = {word for gram in grams for word in gram.split()}
    assert words.isdisjoint(radar.STOPWORDS)
    assert grams.count("scam works") == 1
    assert grams[0] == "scam works"
    assert len(grams) <= 6


def test_long_form_filter_drops_short_video_and_keeps_any_title():
    rows = [
        _video("short1", "c1", "C1", 10_000, "Weird unrelated words", duration=60),
        _video("long1", "c1", "C1", 20_000, "Weird unrelated words", duration=400),
        _video("long1", "c1", "C1", 30_000, "Weird unrelated words", duration=400),
    ]
    kept = radar.long_form(rows)
    assert [row["id"] for row in kept] == ["long1"]
    assert kept[0]["views"] == 30_000  # dedupe keeps the best views


def test_video_found_by_two_niches_counts_in_both():
    shared = _video("shared", "c1", "C1", 20_000, duration=400)
    niche_a = radar.long_form([shared, _video("a1", "c1", "C1", 5_000, duration=400)])
    niche_b = radar.long_form([shared, _video("b1", "c2", "C2", 7_000, duration=400)])
    profiles = _profiles(("c1", 500, 10), ("c2", 600, 10))

    for videos, own in ((niche_a, "a1"), (niche_b, "b1")):
        ids = {row["id"] for row in videos}
        assert "shared" in ids and own in ids
        metrics = radar.niche_metrics(videos, profiles, TODAY)
        assert metrics["videos"] == 2


# --- relevance gate ---------------------------------------------------------
def _money_niche():
    return next(niche for niche in radar.load_seeds(SEEDS_PATH)
                if niche["id"] == "money-psychology")


def test_gta_title_is_dropped_for_every_niche():
    title = "GTA 6 Feels Like Something's Off..."
    assert not radar.relevant_title(title, radar.niche_vocabulary(_money_niche()))
    # Not just money psychology: the trending spill title matches no niche vocabulary.
    assert not any(
        radar.relevant_title(title, radar.niche_vocabulary(niche))
        for niche in radar.load_seeds(SEEDS_PATH)
    )
    # ... and neither does the other GTA pattern that leaked into both samples.
    assert not radar.relevant_title(
        "GTA 6: DON'T Make These Mistakes in Chapter 2 (No Spoilers)",
        radar.niche_vocabulary(_money_niche()),
    )


def test_real_money_title_is_kept_and_generic_overlap_is_not():
    vocab = radar.niche_vocabulary(_money_niche())
    assert radar.relevant_title("Why You Can't Stop Spending Money", vocab)
    # Every word here is generic: "top", "mistakes", "you", "make".
    assert not radar.relevant_title("Top 10 Mistakes You Make", vocab)
    assert not radar.relevant_title("This New Video Explained", vocab)


def test_keywords_and_plurals_feed_the_vocabulary():
    niche = _money_niche()
    assert niche["keywords"], "money psychology should carry curated keywords"
    vocab = radar.niche_vocabulary(niche)
    assert {"money", "budget", "debt", "frugal"} <= vocab
    assert radar.content_words("Savings") == {"saving"}  # plural folding
    assert radar.relevant_title("My Savings Disappeared", vocab)
    assert radar.relevant_title("The Frugal Trap", vocab)  # keyword-only word
    # A niche with no keywords still works from its seeds and expanded queries.
    bare = {"id": "x", "seeds": ["why bridges collapse"]}
    assert "elevator" in radar.niche_vocabulary(bare, ["how grain elevators work"])
    assert radar.relevant_title("The Bridge That Fell", radar.niche_vocabulary(bare))


def test_harvest_gate_counts_spill_and_keeps_the_biggest_examples():
    vocab = radar.niche_vocabulary(_money_niche())
    rows = [
        _video("ok", "c1", "C1", 5_000, "Why You Can't Save Money"),
        _video("g1", "gta", "GTA", 900_000, "GTA 6 Feels Like Something's Off"),
        _video("g2", "gta", "GTA", 400_000, "GTA 6 Trailer Reaction"),
        _video("g3", "gta", "GTA", 300_000, "GTA 6 Leaked Gameplay"),
        _video("g4", "gta", "GTA", 100_000, "GTA 6 Map"),
    ]
    gate = radar.harvest_gate(rows, vocab)

    assert [row["id"] for row in gate["rows"]] == ["ok"]
    assert gate["spill"] == 4
    assert gate["spill_examples"] == [
        "GTA 6 Feels Like Something's Off", "GTA 6 Trailer Reaction", "GTA 6 Leaked Gameplay",
    ]
    # The gate runs before selection, so the spill channel is never profiled.
    picks = radar.select_channels(gate["rows"], incumbents=1, candidates=3)
    assert picks["channels"] == ["c1"]


def test_harvest_gate_flags_a_query_that_is_mostly_unusable():
    def row(query, vid, views, channel="c1", title="Psychology of spending"):
        return {"q": query, "id": vid, "channel_id": channel, "channel": "C",
                "title": title, "duration": 600, "views": views}

    rows = [
        row("psychology of spending", "u1", None),
        row("psychology of spending", "u2", None, channel=""),
        row("psychology of spending", "u3", 0),
        row("psychology of spending", "u4", None),
        row("psychology of spending", "u5", None),
        row("why you can't save money", "k1", 5_000, title="Why You Can't Save Money"),
        row("why you can't save money", "k2", None, title="Why You Can't Save Money"),
        row("why you can't save money", "k3", 7_000, title="Why You Can't Save Money"),
        row("why you can't save money", "k4", 9_000, title="Why You Can't Save Money"),
        row("why you can't save money", "k5", 11_000, title="Why You Can't Save Money"),
        row("why you can't save money", "k6", 13_000, title="Why You Can't Save Money"),
    ]
    gate = radar.harvest_gate(rows, radar.niche_vocabulary(_money_niche()))

    assert gate["unusable_queries"] == [
        {"q": "psychology of spending", "unusable": 5, "rows": 5, "share": 1.0},
    ]
    assert len(radar.long_form(gate["rows"])) == 5  # unusable rows never become videos


def test_vocabulary_follows_the_queries_the_harvest_ran():
    rows = [_video("x1", "c1", "C1", 10, "Grain Elevators Explained")]
    rows[0]["q"] = "how grain elevators work"
    assert radar.harvest_queries(rows) == ["how grain elevators work"]
    vocab = radar.niche_vocabulary({"id": "x", "seeds": ["how do water towers work"]},
                                   radar.harvest_queries(rows))
    assert {"grain", "elevator", "tower"} <= vocab
    assert radar.relevant_title("Grain Elevators Explained", vocab)


def test_digest_reports_filtered_spill_and_unusable_query():
    metrics = radar.niche_metrics(CORE_VIDEOS, CORE_PROFILES, TODAY)
    row = {
        "id": "money-psychology", **metrics, "name": "Money psychology",
        "spill": 2,
        "spill_examples": ["GTA 6 Feels Like Something's Off", "GTA 6 Trailer Reaction"],
        "unusable_queries": [
            {"q": "psychology of spending", "unusable": 549, "rows": 549, "share": 1.0},
        ],
    }
    payload = {"date": "2026-11-28", "window": "month", "seeds_file": "seeds.yaml",
               "niches": [row]}
    markdown = radar.render_markdown(payload)

    assert "filtered 2 off-topic videos (e.g. “GTA 6 Feels Like Something's Off”" in markdown
    assert "unusable rows in query “psychology of spending”: 549/549" in markdown
    # The snapshot keeps both fields, so next week's diff and a human can see them.
    reloaded = json.loads(json.dumps(payload, ensure_ascii=False))["niches"][0]
    assert reloaded["spill"] == 2 and len(reloaded["spill_examples"]) == 2


# --- trend -----------------------------------------------------------------
def _snapshot(day, breakout_rate, demand, newcomers):
    return {
        "date": day,
        "window": "month",
        "seeds_file": "seeds.yaml",
        "niches": [{
            "id": "money-psychology",
            "breakout_rate": breakout_rate,
            "demand": demand,
            "newcomers": newcomers,
        }],
    }


def test_trend_deltas_against_newest_previous_snapshot(tmp_path):
    (tmp_path / "radar-2026-11-21.json").write_text(
        json.dumps(_snapshot("2026-11-21", 0.05, 80_000, 1)), encoding="utf-8"
    )
    (tmp_path / "radar-2026-11-27.json").write_text(
        json.dumps(_snapshot("2026-11-27", 0.10, 100_000, 1)), encoding="utf-8"
    )
    (tmp_path / "radar-2026-11-28.json").write_text(
        json.dumps(_snapshot("2026-11-28", 0.90, 900_000, 9)), encoding="utf-8"
    )

    previous = radar.load_previous(tmp_path, TODAY)
    assert previous is not None and previous["date"] == "2026-11-27"

    niches = radar.attach_trends(
        [{"id": "money-psychology", "breakout_rate": 0.15, "demand": 120_000, "newcomers": 2}],
        previous,
    )
    assert niches[0]["trend"] == {
        "breakout_rate_delta": 0.05,
        "demand_delta_pct": 20.0,
        "newcomers_delta": 1,
    }
    assert "history" not in niches[0]


def test_trend_works_against_a_snapshot_without_the_share_fields(tmp_path):
    old = _snapshot("2026-11-21", 0.05, 80_000, 1)
    assert "small_win_share" not in old["niches"][0]
    (tmp_path / "radar-2026-11-21.json").write_text(json.dumps(old), encoding="utf-8")

    previous = radar.load_previous(tmp_path, TODAY)
    row = {"id": "money-psychology", "breakout_rate": 0.15, "demand": 120_000,
           "newcomers": 2, "small_win_share": 0.24, "big_view_share": 0.35}
    niche = radar.attach_trends([row], previous)[0]

    assert niche["trend"] == {
        "breakout_rate_delta": 0.1,
        "demand_delta_pct": 50.0,
        "newcomers_delta": 1,
    }


def test_trend_without_history_is_stated(tmp_path):
    assert radar.load_previous(tmp_path, TODAY) is None
    niches = radar.attach_trends([{"id": "money-psychology", "breakout_rate": 0.0, "demand": None,
                                   "newcomers": 0}], None)
    assert niches[0]["trend"] is None
    assert niches[0]["history"] == "not enough history yet"


def test_trend_arrow():
    assert radar.trend_arrow({"breakout_rate_delta": 0.02}) == "↑"
    assert radar.trend_arrow({"breakout_rate_delta": -0.02}) == "↓"
    assert radar.trend_arrow({"breakout_rate_delta": 0.0}) == "→"
    assert radar.trend_arrow(None) == "–"


# --- seeds -----------------------------------------------------------------
def test_seeds_load_nine_niches_with_six_seeds_and_valid_risk():
    niches = radar.load_seeds(SEEDS_PATH)
    assert len(niches) == 9
    ids = [niche["id"] for niche in niches]
    assert len(set(ids)) == 9
    for niche in niches:
        assert niche["id"] and niche["name"]
        assert len(niche["seeds"]) >= 6, niche["id"]
        assert niche["risk"] in radar.RISKS, niche["id"]
        assert niche.get("style_fit") is None or isinstance(niche["style_fit"], str)
        assert 1 <= int(niche["report_score"]) <= 5


# --- expand ----------------------------------------------------------------
def test_expand_falls_back_to_seed_when_fetch_raises(tmp_path):
    def boom(url):
        raise RuntimeError("offline")

    queries = radar.expand(["why you can't save money"], tmp_path / "expand.json", fetch=boom)
    assert queries == ["why you can't save money"]


def test_expand_falls_back_on_unparseable_payload(tmp_path):
    queries = radar.expand(["seed"], tmp_path / "expand.json", fetch=lambda url: "<html>")
    assert queries == ["seed"]


def test_expand_keeps_seed_plus_suggestions_deduped_and_capped(tmp_path):
    payload = json.dumps(["seed", ["seed", "seed one", "seed two", "seed three"]])
    path = tmp_path / "expand.json"
    queries = radar.expand(["seed"], path, limit=3, fetch=lambda url: payload)
    assert queries == ["seed", "seed one", "seed two"]
    # the day cache answers the second call without any fetch
    again = radar.expand(["seed"], path, limit=3, fetch=lambda url: (_ for _ in ()).throw(RuntimeError()))
    assert again == ["seed", "seed one", "seed two"]


def test_expand_keeps_every_seed_before_suggestions(tmp_path):
    payload = json.dumps(["seed one", ["seed one more"]])
    queries = radar.expand(["seed one", "seed two"], tmp_path / "expand.json", limit=2,
                           fetch=lambda url: payload)
    assert queries == ["seed one", "seed two"]


# --- digest ----------------------------------------------------------------
def test_digest_table_has_one_row_per_niche_and_renders_trends():
    profiles, videos = _combine(
        _channel("big", 200_000, 13, 1_000_000, title="How the scam works"),
        _channel("mid", 50_000, 3, 1_000_000, title="How the scam works"),
        _channel("small", 1_000, 4, 1_000_000, title="How the scam works"),
    )
    metrics = radar.niche_metrics(videos, profiles, TODAY)
    row = {"id": "money-psychology", **metrics, "name": "Money psychology", "risk": "medium",
           "rpm_band": "x", "style_fit": "lt-money", "report_score": 4}
    radar.attach_trends([row], _snapshot("2026-11-21", 0.1, 100_000, 1))
    markdown = radar.render_markdown({"date": "2026-11-28", "window": "month",
                                      "seeds_file": "seeds.yaml", "niches": [row]})

    assert "| Money psychology | Crowded |" in markdown
    assert "| small-channel wins | big-channel view share |" in markdown
    assert "| 20% | 65% |" in markdown
    assert "profiled 3 channels (0 incumbents + 0 candidates)" in markdown
    assert "Sub-topics:" in markdown

    from studio import radar as studio_radar

    table = studio_radar.table(markdown)
    lines = table.splitlines()
    assert lines[0].startswith("| niche |")
    assert len(lines) == 3
    assert "Money psychology" in lines[2]


# --- off-topic spill (Phase 7) ----------------------------------------------
def _engineering_niche():
    return next(niche for niche in radar.load_seeds(SEEDS_PATH)
                if niche["id"] == "engineering-logistics")


def test_gta_titles_are_dropped_even_when_a_niche_word_matches():
    money = radar.niche_vocabulary(_money_niche())
    # "money" is the niche's own word, and the video is still a GTA video.
    assert not radar.relevant_title("15 Ways to Make Money in GTA 6", money)
    # "port" is an engineering word, and the video is still a GTA video.
    assert not radar.relevant_title("GTA 5 Android Port", radar.niche_vocabulary(_engineering_niche()))


def test_a_clean_engineering_title_survives_the_gate():
    vocabulary = radar.niche_vocabulary(_engineering_niche())
    assert radar.relevant_title("This Ship LIFTS Entire Cruise Ships. How Does It Work?", vocabulary)
    # "model" must not read as the off-topic "mod".
    assert radar.relevant_title("A model ship in a bottle", vocabulary)


def test_game_is_not_an_off_topic_word():
    niche = {"id": "game-economics", "keywords": ["game", "price", "player"]}
    assert radar.relevant_title("Why game prices rose", radar.niche_vocabulary(niche))
    assert "game" not in radar.OFF_TOPIC
    assert "gta" in radar.OFF_TOPIC
    assert "official music video" in radar.OFF_TOPIC


def test_a_niche_keyword_can_allow_an_off_topic_word():
    trucking = {"id": "trucking", "keywords": ["trailer", "hitch", "cargo", "truck"]}
    vocabulary = radar.niche_vocabulary(trucking)
    allowed = radar.niche_keywords(trucking)
    assert radar.relevant_title("How a trailer hitch works", vocabulary, allowed)
    # Without the niche's own keywords the same title is spill: that is the point.
    assert not radar.relevant_title("How a trailer hitch works", vocabulary)


def test_harvest_gate_counts_off_topic_rows_as_spill():
    rows = [
        _video("ok", "c1", "C1", 5_000, "This Ship LIFTS Entire Cruise Ships"),
        _video("g1", "gta", "GTA", 900_000, "15 Ways to Make Money in GTA 6"),
    ]
    engine = _engineering_niche()
    gate = radar.harvest_gate(
        rows, radar.niche_vocabulary(engine), radar.niche_keywords(engine)
    )
    assert [row["id"] for row in gate["rows"]] == ["ok"]
    assert gate["spill"] == 1
    assert gate["spill_examples"] == ["15 Ways to Make Money in GTA 6"]


def test_music_video_phrase_is_matched_whole():
    vocabulary = radar.niche_vocabulary(_money_niche())
    assert not radar.relevant_title("The Weeknd - Saving (Official Music Video)", vocabulary)
    # A single word of the phrase on its own is not the phrase.
    assert radar.relevant_title("Why saving money feels like loss", vocabulary)

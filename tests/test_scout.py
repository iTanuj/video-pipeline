"""`studio scout`: offline ranking, evidence, freshness and digest tests.

The fixture report copies the shape of `research/niche-scan-2026-11-21.md`, so the
ported ranking logic is exercised against the real table format.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from studio import scout

TODAY = dt.date(2026, 11, 24)

REPORT = """# YouTube niche scan — 2026-11-21

Window: last month · 30 niche videos · 12 channels · hot threshold 50k views.

## Topics by median views

| topic | videos | channels | median | p90 | top-channel share |
|---|---|---|---|---|---|
| black holes / relativity | 3 | 3 | 420k | 1.6M | 31% |
| evolution & animals | 4 | 3 | 221k | 1.1M | 59% |
| sleep & dreams | 2 | 2 | 254k | 347k | 68% (thin sample) |
| deep sea / ocean | 2 | 2 | 98k | 841k | 48% |

## Small-channel breakouts

| subs | video views | x subs | age (days) | channel | video |
|---|---|---|---|---|---|
| 1,470 | 1,000,000 | 680x | 25.7 | FAR SIGNAL | How Long You'd Last on Every Planet (Real Science) |
| 480 | 302,000 | 629x | 22.3 | Curious Facts HQ | What Happens If You Pour Boiling Water on an Ant Hole? |
| 643 | 391,000 | 608x | 10.52 | AreYouInterested | What Happens If You Spray Vinegar on an Ant Colony? |
| 316 | 36,000 | 114x | 18.24 | Body Decoded | How Knee Replacement Surgery Works? (3D Animation) |
| 2,960 | 3,300,000 | 1115x | 30.51 | Depth Theory | Why You'd Never Want To Meet A Sperm Whale |
"""

# The fixture harvest holds 30 rows: three that match breakout titles exactly and
# one whose channel differs, so title-only matching must not resolve.
HARVEST_ROWS: list[dict] = [
    {
        "q": "what if science",
        "id": "vidPlanet01",
        "channel_id": "UCfake0001",
        "channel": "FAR SIGNAL",
        "title": "How Long You'd Last on Every Planet (Real Science)",
        "duration": 754,
        "views": 1_000_000,
        "verified": None,
    },
    {
        "q": "what if science",
        "id": "vidAntHole1",
        "channel_id": "UCfake0002",
        "channel": "Curious Facts HQ",
        "title": "What Happens If You Pour Boiling Water on an Ant Hole?",
        "duration": 512,
        "views": 302_000,
        "verified": True,
    },
    {
        "q": "what happens if",
        "id": "vidAntColo1",
        "channel_id": "UCfake0003",
        "channel": "AreYouInterested",
        "title": "What Happens If You Spray Vinegar on an Ant Colony?",
        "duration": 480,
        "views": 391_000,
        "verified": True,
    },
    {
        # same title, different channel: must stay unresolved
        "q": "deep sea",
        "id": "vidWrongChan",
        "channel_id": "UCfake0004",
        "channel": "Someone Else",
        "title": "Why You'd Never Want To Meet A Sperm Whale",
        "duration": 900,
        "views": 3_300_000,
        "verified": None,
    },
]


def _harvest_rows() -> list[dict]:
    rows = list(HARVEST_ROWS)
    for number in range(len(rows), 30):
        rows.append(
            {
                "q": "what if science",
                "id": f"vidFiller{number:02d}",
                "channel_id": f"UCfiller{number:04d}",
                "channel": f"Filler Channel {number}",
                "title": f"Filler explainer {number}",
                "duration": 600 + number,
                "views": 10_000 + number,
                "verified": None,
            }
        )
    return rows


def _write_harvest(cache_dir: Path, name: str = "harvest-2026-11-21-month.jsonl") -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / name
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in _harvest_rows()) + "\n",
        encoding="utf-8",
    )
    return path


def _write_report(research_dir: Path, markdown: str = REPORT) -> Path:
    research_dir.mkdir(parents=True, exist_ok=True)
    path = research_dir / "niche-scan-2026-11-21.md"
    path.write_text(markdown, encoding="utf-8")
    return path


# --- ranking ---------------------------------------------------------------
def test_rank_order_and_scores_are_hand_computed():
    ranked = scout.rank(REPORT)
    assert [item["topic"] for item in ranked] == [
        "black holes / relativity",
        "evolution & animals",
        "sleep & dreams",
        "deep sea / ocean",
    ]

    # openness = 1.5 - share, breakouts factor = 1 + 0.25 * min(n, 4)
    assert ranked[0]["winnability"] == pytest.approx(1.19)  # 1.5 - 0.31, no breakouts
    assert ranked[0]["score"] == pytest.approx(420_000 * 1.19)
    assert ranked[0]["breakout_count"] == 0

    assert ranked[1]["winnability"] == pytest.approx(1.365)  # (1.5 - 0.59) * 1.5
    assert ranked[1]["score"] == pytest.approx(221_000 * 1.365)
    assert ranked[1]["breakout_count"] == 2

    assert ranked[2]["winnability"] == pytest.approx(0.82)  # 1.5 - 0.68
    assert ranked[2]["score"] == pytest.approx(254_000 * 0.82)

    assert ranked[3]["winnability"] == pytest.approx(1.275)  # (1.5 - 0.48) * 1.25
    assert ranked[3]["score"] == pytest.approx(98_000 * 1.275)
    assert ranked[3]["breakout_count"] == 1
    assert ranked[3]["best_breakout_title"] == "Why You'd Never Want To Meet A Sperm Whale"


def test_openness_clamps_to_0_6_and_1_5():
    markdown = REPORT.replace("| 420k | 1.6M | 31% |", "| 420k | 1.6M | 0% |").replace(
        "| 254k | 347k | 68% (thin sample) |", "| 254k | 347k | 100% (thin sample) |"
    )
    ranked = {item["topic"]: item for item in scout.rank(markdown)}
    # 100% share with no breakouts -> 0.5, clamped up to 0.6
    assert ranked["sleep & dreams"]["winnability"] == pytest.approx(0.6)
    # 0% share -> 1.5, clamped down to 1.5
    assert ranked["black holes / relativity"]["winnability"] == pytest.approx(1.5)


def test_breakout_factor_stops_at_four_breakouts():
    extra = "".join(
        f"| 500 | 90,000 | 190x | 9.0 | Ant Farm {n} | What Happens If You Poke A Spider {n}? |\n"
        for n in range(6)
    )
    markdown = REPORT + "\n## More breakouts\n\n| subs | video views | x subs | age (days) | channel | video |\n"
    markdown += "|---|---|---|---|---|---|\n" + extra
    ranked = {item["topic"]: item for item in scout.rank(markdown)}
    evolution = ranked["evolution & animals"]
    assert evolution["breakout_count"] == 8  # 2 from the report + 6 extras
    assert evolution["winnability"] == pytest.approx(round((1.5 - 0.59) * 2.0, 3))


def test_match_topic_uses_topic_keywords():
    topics = ["space scale & simulation", "physics thought experiments", "human body hypotheticals"]
    assert scout.match_topic("What If Apophis Hit Earth? Hour by Hour", topics) == (
        "space scale & simulation"
    )
    assert scout.match_topic("What If You Had Two Hearts?", topics) == (
        "human body hypotheticals"
    )
    assert scout.match_topic("A video about cooking pasta", topics) is None


# --- evidence --------------------------------------------------------------
def test_breakout_evidence_finds_ids_and_returns_none_when_unmatched(tmp_path):
    harvest = _write_harvest(tmp_path)
    evidence = scout.breakout_evidence(REPORT, harvest)
    assert len(evidence) == 5
    by_title = {row["title"]: row for row in evidence}

    assert by_title["How Long You'd Last on Every Planet (Real Science)"]["id"] == "vidPlanet01"
    assert by_title["What Happens If You Pour Boiling Water on an Ant Hole?"]["id"] == "vidAntHole1"
    assert by_title["Why You'd Never Want To Meet A Sperm Whale"]["id"] is None
    assert by_title["What Happens If You Spray Vinegar on an Ant Colony?"]["id"] == "vidAntColo1"
    assert by_title["How Knee Replacement Surgery Works? (3D Animation)"]["id"] is None

    assert by_title["How Long You'd Last on Every Planet (Real Science)"]["topic"] is None
    assert by_title["What Happens If You Pour Boiling Water on an Ant Hole?"]["topic"] == (
        "evolution & animals"
    )
    assert by_title["Why You'd Never Want To Meet A Sperm Whale"]["topic"] == "deep sea / ocean"


def test_breakout_evidence_matches_case_and_whitespace_insensitively(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    path = cache / "harvest-2026-11-21-month.jsonl"
    path.write_text(
        json.dumps(
            {
                "q": "what if science",
                "id": "caseRow001",
                "channel_id": "UCx",
                "channel": "  far   signal ",
                "title": "how long you'd  LAST on every planet (real science)",
                "duration": 754,
                "views": 1_000_000,
                "verified": None,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    evidence = {row["title"]: row for row in scout.breakout_evidence(REPORT, path)}
    assert evidence["How Long You'd Last on Every Planet (Real Science)"]["id"] == "caseRow001"


def test_breakout_evidence_without_harvest_returns_none_ids(tmp_path):
    evidence = scout.breakout_evidence(REPORT, tmp_path / "missing.jsonl")
    assert evidence and all(row["id"] is None for row in evidence)


# --- freshness -------------------------------------------------------------
@pytest.mark.parametrize(
    ("name", "expected_age", "warns"),
    [
        ("harvest-2026-11-21-month.jsonl", 3.0, False),
        ("harvest-2026-11-17-month.jsonl", 7.0, False),
        ("harvest-2026-11-16-month.jsonl", 8.0, True),
    ],
)
def test_freshness_warning(tmp_path, name, expected_age, warns):
    _write_harvest(tmp_path, name)
    age = scout.harvest_age_days(tmp_path, today=TODAY)
    assert age == pytest.approx(expected_age)
    warning = scout.freshness_warning(age)
    assert (warning is not None) is warns
    if warns:
        assert "8.0 days" in warning


def test_freshness_warning_without_harvest(tmp_path):
    assert scout.newest_harvest(tmp_path) is None
    assert scout.harvest_age_days(tmp_path, today=TODAY) is None
    warning = scout.freshness_warning(None)
    assert warning is not None and "studio scout --run" in warning


def test_newest_harvest_falls_back_to_mtime_without_a_date(tmp_path):
    path = tmp_path / "harvest-NODATE.jsonl"
    path.write_text("{}\n", encoding="utf-8")
    assert scout.newest_harvest(tmp_path) == path
    assert scout.harvest_age_days(tmp_path, today=TODAY) is not None


# --- empty inputs ----------------------------------------------------------
def test_empty_cache_and_research_do_not_crash(tmp_path):
    (tmp_path / "research").mkdir()
    (tmp_path / ".cache" / "niche-scan").mkdir(parents=True)
    result = scout.scout(tmp_path, today=TODAY)
    assert result.ranked == []
    assert result.digest_path is None
    assert "--run" in result.message
    assert scout.rank("") == []
    assert scout.newest_report(tmp_path / "research") is None


def test_newest_report_prefers_the_filename_date(tmp_path):
    older = _write_report(tmp_path)
    newer = tmp_path / "niche-scan-2026-11-22.md"
    newer.write_text(REPORT.replace("420k", "999k"), encoding="utf-8")
    assert scout.newest_report(tmp_path) == newer
    assert older.is_file()


# --- digest ----------------------------------------------------------------
def test_digest_is_short_markdown_without_json(tmp_path):
    ranked = scout.rank(REPORT)
    evidence = scout.breakout_evidence(REPORT, None)
    digest = scout.build_digest(
        ranked,
        evidence,
        "newest niche-scan harvest is 9.0 days old (limit 7); run `studio scout --run`",
        "research/niche-scan-2026-11-21.md",
        TODAY,
        9.0,
    )
    lines = digest.splitlines()
    assert len(lines) <= 45
    assert "{" not in digest and "}" not in digest
    assert "research/niche-scan-2026-11-21.md" in lines[2]
    assert "Top topics" in digest and "Breakouts" in digest
    assert "black holes / relativity" in digest
    assert digest.count("\n| ") >= 4


def test_digest_stays_under_45_lines_with_many_breakouts(tmp_path):
    markdown = REPORT + "\n## More breakouts\n\n| subs | video views | x subs | age (days) | channel | video |\n"
    markdown += "|---|---|---|---|---|---|\n"
    markdown += "".join(
        f"| 500 | 90,000 | {200 + n}x | 9.0 | Ant Farm {n} | What Happens If You Poke A Spider {n}? |\n"
        for n in range(40)
    )
    ranked = scout.rank(markdown)
    evidence = scout.breakout_evidence(markdown, None)
    digest = scout.build_digest(ranked, evidence, None, "research/x.md", TODAY, 3.0)
    assert len(digest.splitlines()) <= 45
    assert "{" not in digest and "}" not in digest


# --- title families --------------------------------------------------------
@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("What Happens If You Pour Salt on a Slug?", "do-x-to-thing"),
        ("What If You Woke Up 20,000 Years Ago?", "last-person-time"),
        (
            "Every Kind of Rain in the Universe, Explained in 10 minutes",
            "every-explained",
        ),
        ("What If You Could Read Minds?", "second-person"),
        ("What If You Had Two Hearts?", "second-person"),
        ("Your Brain Will Fail These 16 Tests (Score Yourself)", None),
    ],
)
def test_family_of_real_breakout_titles(title, expected):
    assert scout.family_of(title) == expected


def _write_family_harvest(tmp_path: Path) -> Path:
    rows = [
        {"id": "a", "channel": "A", "title": "What If You Woke Up in a Cave?", "duration": 300, "views": 1_000},
        {"id": "b", "channel": "B", "title": "What If You Had Three Arms?", "duration": 400, "views": 2_000},
        {"id": "c", "channel": "B", "title": "What If You Had Two Hearts?", "duration": 500, "views": 3_000},
        {"id": "d", "channel": "C", "title": "What Happens If You Pour Salt on a Slug?", "duration": 600, "views": 4_000},
        {"id": "e", "channel": "C", "title": "Every Kind of Cloud Explained", "duration": 700, "views": 5_000},
        {"id": "f", "channel": "D", "title": "Filler explainer", "duration": 800, "views": 6_000},
        # duplicate id: the first row wins, so the huge view count must not leak in
        {"id": "a", "channel": "A", "title": "What If You Woke Up in a Cave?", "duration": 300, "views": 999_999},
        # outside the long-form window, or without views
        {"id": "g", "channel": "B", "title": "What If You Had Four Arms?", "duration": 60, "views": 9_000},
        {"id": "h", "channel": "B", "title": "What If You Had Five Arms?", "duration": 1_600, "views": 9_000},
        {"id": "i", "channel": "B", "title": "What If You Had Six Arms?", "duration": 500, "views": None},
    ]
    path = tmp_path / "harvest-2026-11-24-month.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def test_family_rank_orders_by_breakouts_then_lift_and_keeps_long_form_only(tmp_path):
    evidence = [
        {"title": "What If You Had Two Hearts?"},
        {"title": "What If You Could Read Minds?"},
        {"title": "Every Kind of Rain in the Universe, Explained in 10 minutes"},
        {"title": "What If You Woke Up 20,000 Years Ago?"},
    ]
    families = scout.family_rank(_write_family_harvest(tmp_path), evidence)
    assert [item["family"] for item in families] == [
        "second-person",
        "every-explained",
        "last-person-time",
        "do-x-to-thing",
    ]
    stats = {item["family"]: item for item in families}
    # baseline median is 3500 over the six kept rows
    assert stats["second-person"]["n"] == 2
    assert stats["second-person"]["median_views"] == 2_500
    assert stats["second-person"]["lift"] == 0.7
    assert stats["second-person"]["breakouts"] == 2
    assert stats["second-person"]["channels"] == 1
    assert stats["second-person"]["top_channel_share"] == 1.0
    assert stats["every-explained"]["lift"] == 1.4
    assert stats["last-person-time"]["n"] == 1
    assert stats["last-person-time"]["median_views"] == 1_000
    assert stats["last-person-time"]["breakouts"] == 1
    assert stats["do-x-to-thing"]["lift"] == 1.1
    assert stats["do-x-to-thing"]["breakouts"] == 0


def test_family_rank_without_a_harvest_is_empty(tmp_path):
    assert scout.family_rank(tmp_path / "missing.jsonl", []) == []
    assert scout.family_rank(None, []) == []


def test_digest_stays_under_45_lines_with_ten_topics_four_families_and_twelve_breakouts():
    ranked = [
        {
            "topic": f"topic {number}",
            "median_views": 100_000 + number,
            "top_channel_share": 0.3,
            "breakout_count": 1,
        }
        for number in range(1, 11)
    ]
    families = [
        {
            "family": name,
            "n": 10,
            "median_views": 120_000,
            "lift": 1.2,
            "channels": 5,
            "top_channel_share": 0.3,
            "breakouts": 3,
        }
        for name in (
            "second-person",
            "every-explained",
            "last-person-time",
            "do-x-to-thing",
        )
    ]
    evidence = [
        {
            "id": f"vid{number:03d}",
            "channel": f"Channel {number}",
            "subs": 500,
            "views": 200_000,
            "multiple": 200.0 + number,
            "title": f"What If You Test Number {number}?",
            "topic": "topic 1",
            "family": "second-person",
        }
        for number in range(1, 13)
    ]
    digest = scout.build_digest(
        ranked, evidence, None, "research/x.md", TODAY, 1.0, families
    )
    assert len(digest.splitlines()) <= 45
    assert "## Title patterns (long-form only)" in digest
    assert "| family | videos | median views | lift | breakouts |" in digest
    assert digest.count("| second-person |") == 1


def test_digest_prints_the_family_for_an_unmatched_breakout():
    evidence = [
        {
            "id": "vidSlug001",
            "channel": "HiddenMachinery",
            "subs": 571,
            "views": 431_000,
            "multiple": 755.0,
            "title": "What Happens If You Pour Salt on a Slug?",
            "topic": None,
            "family": "do-x-to-thing",
        }
    ]
    digest = scout.build_digest(
        scout.rank(REPORT), evidence, None, "research/x.md", TODAY, 1.0
    )
    assert "| do-x-to-thing | What Happens If You Pour Salt on a Slug?" in digest
    assert "unmatched" not in digest


# --- scan + end to end -----------------------------------------------------
def test_run_scan_builds_argv_and_returns_exit_code(tmp_path, monkeypatch):
    captured: dict = {}

    def fake_run(argv, cwd=None, check=False):
        captured["argv"] = argv
        captured["cwd"] = cwd
        captured["check"] = check
        return SimpleNamespace(returncode=3)

    monkeypatch.setattr(scout.subprocess, "run", fake_run)
    code = scout.run_scan(tmp_path, python="/usr/bin/python3")

    assert code == 3
    assert captured["cwd"] == tmp_path
    assert captured["check"] is False
    assert captured["argv"] == [
        "/usr/bin/python3",
        str(tmp_path / "tools" / "niche-scan" / "niche_scan.py"),
        "--out",
        str(tmp_path / "research"),
        "--cache",
        str(tmp_path / ".cache" / "niche-scan"),
        "--quiet",
    ]


def test_scout_writes_digest_under_tmp_root(tmp_path):
    _write_report(tmp_path / "research")
    _write_harvest(tmp_path / ".cache" / "niche-scan")

    result = scout.scout(tmp_path, today=TODAY)

    digest_path = tmp_path / "productions" / "_scout" / "2026-11-24" / "00_digest.md"
    assert result.digest_path == digest_path
    assert digest_path.is_file()
    text = digest_path.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 45
    assert result.ranked[0]["topic"] == "black holes / relativity"
    assert result.harvest_age_days == pytest.approx(3.0)
    assert result.warning is None
    assert [row["id"] for row in result.evidence][0] == "vidPlanet01"


def test_scout_aborts_when_the_scan_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(scout, "run_scan", lambda root, python=None: 1)
    with pytest.raises(RuntimeError, match="exit code 1"):
        scout.scout(tmp_path, run=True, today=TODAY)

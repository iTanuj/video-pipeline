"""The channel lane and the packaging rules (`config/channel.yaml` `lane:`).

Calibrated on the real failures in research/channel-audit: the lottery long video
that never said "lottery", the flashlight Short thumbnail that never said what it
was about, and a long video made before any Short had earned it.

Every test works on a temp root; no real production is read or written.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from studio import cli, package
from studio.web import runner
from studio.web.app import create_app

REPO = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "channel_rules"
LANE_YAML = (FIXTURES / "channel.yaml").read_text(encoding="utf-8")

PIPELINE = """
formats:
  long:
    stages: [research, script]
  short:
    stages: [research, script]
stages:
  research:
    kind: tier0
    run: []
  script:
    kind: tier0
    run: []
    writes: ["03_script.json"]
    gate: {name: 3_script, mode: human}
opus:
  command: ["claude", "-p"]
  budget: {film: 1, film_correction: 1}
  reason: "test: one film run per production"
reviewer_role: reviewer
"""

APPROVALS = """# Style approvals

| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |
|---|---|---|---|---|---|
| lt-scams | user | 2026-11-26 | 979bad3d16a4 | fcb7752d02c5 | approved |
"""


# --- helpers -----------------------------------------------------------------


def _write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def channel_root(tmp_path: Path, *, lane: bool = True, yaml_text: str | None = None) -> Path:
    """A temp repo root with a channel.yaml (the lane block, or nothing at all)."""
    config = tmp_path / "config"
    config.mkdir(parents=True, exist_ok=True)
    text = yaml_text if yaml_text is not None else (LANE_YAML if lane else "name: Test\n")
    (config / "channel.yaml").write_text(text, encoding="utf-8")
    return tmp_path


def make_root(tmp_path: Path, *, lane: bool = True) -> Path:
    """A temp root `studio make` can run in: the lane, the pipeline and the routing."""
    root = channel_root(tmp_path, lane=lane)
    shutil.copyfile(REPO / "config" / "models.yaml", root / "config" / "models.yaml")
    (root / "config" / "pipeline.yaml").write_text(PIPELINE, encoding="utf-8")
    return root


def production(
    root: Path,
    slug: str,
    *,
    title: str | None = None,
    thumbs: dict[str, Any] | None = None,
    subject: list[str] | None = None,
    style: str | None = None,
    fmt: str | None = None,
) -> Path:
    """One production folder: an optional package.json, thumbnail json and subject."""
    prod = root / "productions" / slug
    prod.mkdir(parents=True, exist_ok=True)
    if title is not None:
        _write_json(prod / "10_package" / "package.json", {"titles": [{"rank": 1, "title": title}]})
    for name, payload in (thumbs or {}).items():
        _write_json(prod / "10_package" / "thumbnails" / name, payload)
    if subject is not None:
        _write_json(prod / "subject.json", {"subject_terms": subject})
    if style is not None or fmt is not None:
        conductor = {"slug": slug}
        if style is not None:
            conductor["style"] = style
        if fmt is not None:
            conductor["format"] = fmt
        _write_json(prod / "conductor.json", conductor)
    return prod


def stats_file(root: Path, rows: list[dict[str, Any]], *, age_days: int = 0) -> Path:
    path = root / "research" / "channel-audit" / "public" / "videos.json"
    _write_json(path, rows)
    if age_days:
        stamp = time.time() - age_days * 86400
        os.utime(path, (stamp, stamp))
    return path


def short(vid: str, views: int, title: str = "A Short") -> dict[str, Any]:
    return {"id": vid, "tab": "short", "title": title, "view_count": views}


def by_rule(results: list[package.RuleResult]) -> dict[str, package.RuleResult]:
    return {row.rule: row for row in results}


def _load_script(relative: str, name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / relative)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- P1/P2: the lottery video ------------------------------------------------


def test_lottery_packaging_never_says_lottery(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "lottery-harder-on-purpose",
        title="Your Two-Dollar Ticket vs the Math Behind the Sign",
        thumbs={"thumb_a.json": {"number": "*$1.5*", "unit": "BILLION", "phrase": "ON PURPOSE."}},
    )
    rows = by_rule(
        package.check_packaging(
            root,
            "lottery-harder-on-purpose",
            subject="lottery, powerball, jackpot",
            fmt="long",
        )
    )
    assert rows["P1"].status == "FAIL"
    assert "Your Two-Dollar Ticket vs the Math Behind the Sign" in rows["P1"].message
    assert "lottery" in rows["P1"].message and "powerball" in rows["P1"].message
    assert rows["P2"].status == "FAIL"
    assert "ON PURPOSE." in rows["P2"].message
    # The checks report; they never propose a replacement title.
    assert "Why Did" not in rows["P1"].message


def test_lottery_titled_with_the_subject_passes(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "lottery-harder-on-purpose",
        title="Why Did Powerball Make Its Jackpot Harder to Win?",
        thumbs={"thumb_a.json": {"number": "*$1.5*", "unit": "BILLION", "phrase": "ON PURPOSE."}},
    )
    rows = by_rule(
        package.check_packaging(root, "lottery-harder-on-purpose", subject="lottery, powerball, jackpot")
    )
    assert rows["P1"].status == "PASS"
    assert "powerball" in rows["P1"].message.lower() or "jackpot" in rows["P1"].message.lower()


def test_plurals_and_markup_still_match(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(root, "jackpot-short", title="Jackpots: *Why* They Grow", subject=["jackpot"])
    rows = by_rule(package.check_packaging(root, "jackpot-short"))
    assert rows["P1"].status == "PASS"


# --- P2/P3: the flashlight Short ---------------------------------------------


def test_flashlight_thumbnail_says_nothing_about_the_ocean(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "flashlight-ocean",
        title="What If You Shine a Flashlight at the Bottom of the Ocean?",
        thumbs={"thumb_a.json": {"phrase": "THE DEEP SAW YOU"}},
    )
    rows = by_rule(
        package.check_packaging(
            root,
            "flashlight-ocean",
            subject="flashlight, ocean, deep sea",
            fmt="short",
        )
    )
    assert rows["P1"].status == "PASS"
    assert rows["P2"].status == "FAIL"
    assert "THE DEEP SAW YOU" in rows["P2"].message
    assert rows["P3"].status == "PASS"


def test_thumbnail_json_may_declare_what_it_draws(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "flashlight-ocean",
        title="What If You Shine a Flashlight at the Bottom of the Ocean?",
        thumbs={"thumb_a.json": {"phrase": "THE DEEP SAW YOU", "subject_drawn": "ocean floor"}},
    )
    rows = by_rule(
        package.check_packaging(
            root,
            "flashlight-ocean",
            subject="flashlight, ocean, deep sea",
            fmt="short",
        )
    )
    assert rows["P2"].status == "PASS"
    assert "subject_drawn" in rows["P2"].message


def test_no_thumbnails_reports_skip_not_fail(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(root, "bare", title="What If a Shark Swam Up a River?", subject=["shark"])
    rows = by_rule(package.check_packaging(root, "bare", fmt="short"))
    assert rows["P2"].status == "SKIP"
    assert rows["P1"].status == "PASS"


# --- P2 variant by variant ---------------------------------------------------


LOTTERY_THUMBS = ("thumb_a.json", "thumb_b.json", "thumb_c.json")


def test_one_good_variant_does_not_cover_the_blank_ones(tmp_path: Path) -> None:
    """The real lottery thumbnails: only thumb_b says JACKPOT, and it was not posted."""
    root = channel_root(tmp_path)
    production(
        root,
        "lottery-harder-on-purpose",
        title="Your Two-Dollar Ticket vs the Math Behind the Sign",
        thumbs={
            name: json.loads((FIXTURES / "lottery" / name).read_text(encoding="utf-8"))
            for name in LOTTERY_THUMBS
        },
    )
    rows = by_rule(
        package.check_packaging(
            root, "lottery-harder-on-purpose", subject="lottery, powerball, jackpot"
        )
    )
    assert rows["P2"].status == "FAIL"
    assert "thumb_a.json" in rows["P2"].message
    assert "thumb_c.json" in rows["P2"].message
    assert "thumb_b.json" not in rows["P2"].message
    assert "ON PURPOSE." in rows["P2"].message


def test_a_layout_key_is_not_thumbnail_text(tmp_path: Path) -> None:
    """`layout: shark` describes the design; it never appears on the picture."""
    root = channel_root(tmp_path)
    production(
        root,
        "shark-short",
        title="What If a Shark Swam Up a River?",
        thumbs={"thumb_a.json": {"layout": "shark", "phrase": "THE RIVER SAW YOU"}},
    )
    rows = by_rule(package.check_packaging(root, "shark-short", subject="shark", fmt="short"))
    assert rows["P2"].status == "FAIL"
    assert "THE RIVER SAW YOU" in rows["P2"].message


def test_a_subject_drawn_per_variant_is_checked_per_variant(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "shark-short",
        title="What If a Shark Swam Up a River?",
        thumbs={
            "thumb_a.json": {"phrase": "THE RIVER SAW YOU", "subject_drawn": "shark"},
            "thumb_b.json": {"phrase": "THE RIVER SAW YOU"},
        },
    )
    rows = by_rule(package.check_packaging(root, "shark-short", subject="shark", fmt="short"))
    assert rows["P2"].status == "FAIL"
    assert "thumb_b.json" in rows["P2"].message
    assert "thumb_a.json" not in rows["P2"].message


def test_thumb_text_is_checked_as_its_own_variant(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "shark-short",
        title="What If a Shark Swam Up a River?",
        thumbs={"thumb_a.json": {"phrase": "SHARK IN A RIVER"}},
    )
    rows = by_rule(
        package.check_packaging(root, "shark-short", subject="shark", fmt="short", thumb_text="ONE BITE")
    )
    assert rows["P2"].status == "FAIL"
    assert "--thumb-text" in rows["P2"].message
    assert "thumb_a.json" not in rows["P2"].message


# --- P3: the format comes from the production, not the lane default ----------


def test_landscape_package_json_makes_it_long(tmp_path: Path) -> None:
    """The lottery has no conductor.json; its package.json says landscape."""
    root = channel_root(tmp_path)
    prod = production(
        root,
        "lottery-harder-on-purpose",
        title="Why Did Powerball Make Its Jackpot Harder to Win?",
        thumbs={"thumb_a.json": {"phrase": "A $2 TICKET ON PURPOSE."}},
    )
    _write_json(
        prod / "10_package" / "package.json",
        {"format": "landscape", "titles": [{"rank": 1, "title": "Why Did Powerball Make Its Jackpot Harder to Win?"}]},
    )
    rows = by_rule(package.check_packaging(root, "lottery-harder-on-purpose", subject="powerball"))
    assert package.production_format(root, "lottery-harder-on-purpose") == "long"
    assert rows["P3"].status == "SKIP"
    assert "long" in rows["P3"].message


def test_portrait_package_json_stays_a_short(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    prod = production(root, "shark-short", title="A Bull Shark Leaves a River", subject=["shark"])
    _write_json(
        prod / "10_package" / "package.json",
        {"format": "portrait", "titles": [{"rank": 1, "title": "A Bull Shark Leaves a River"}]},
    )
    rows = by_rule(package.check_packaging(root, "shark-short"))
    assert package.production_format(root, "shark-short") == "short"
    assert rows["P3"].status == "WARN"


def test_the_timeline_format_is_read_when_nothing_else_says(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    prod = production(root, "no-package", title="A Bull Shark Leaves a River", subject=["shark"])
    _write_json(prod / "04_timeline.json", {"format": "landscape", "width": 1920, "height": 1080})
    rows = by_rule(package.check_packaging(root, "no-package"))
    assert package.production_format(root, "no-package") == "long"
    assert rows["P3"].status == "SKIP"


def test_conductor_wins_over_the_package_json(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    prod = production(root, "both", title="A Bull Shark Leaves a River", subject=["shark"], fmt="short")
    _write_json(prod / "10_package" / "package.json", {"format": "landscape"})
    assert package.production_format(root, "both") == "short"
    assert by_rule(package.check_packaging(root, "both"))["P3"].status == "WARN"


def test_a_guessed_short_format_says_so(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(root, "shark-short", title="The Real Reason a Bull Shark Leaves a River", subject=["shark"])
    rows = by_rule(package.check_packaging(root, "shark-short"))
    assert rows["P3"].status == "WARN"
    assert "guess" in rows["P3"].message


def test_an_explicit_short_format_is_not_a_guess(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "shark-short",
        title="The Real Reason a Bull Shark Leaves a River",
        subject=["shark"],
        fmt="short",
    )
    rows = by_rule(package.check_packaging(root, "shark-short"))
    assert rows["P3"].status == "WARN"
    assert "guess" not in rows["P3"].message


# --- P3: Short titles speak to the viewer ------------------------------------


def test_shark_short_addresses_the_viewer(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "shark-in-river-water",
        title="What Happens If You Put a Shark in River Water",
        thumbs={"thumb_a.json": {"phrase": "SHARK IN A RIVER"}},
    )
    rows = by_rule(package.check_packaging(root, "shark-in-river-water", subject="shark", fmt="short"))
    assert rows["P1"].status == "PASS"
    assert rows["P3"].status == "PASS"


def test_bull_shark_short_warns_about_the_missing_you(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "shark-in-river-water",
        title="The Real Reason a Bull Shark Leaves a River",
        thumbs={"thumb_a.json": {"phrase": "BULL SHARK"}},
    )
    rows = by_rule(package.check_packaging(root, "shark-in-river-water", subject="shark", fmt="short"))
    assert rows["P1"].status == "PASS"
    assert rows["P3"].status == "WARN"


def test_long_title_is_not_held_to_the_viewer_rule(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(root, "shark-long", title="A Bull Shark in a River", subject=["shark"], fmt="long")
    rows = by_rule(package.check_packaging(root, "shark-long", fmt="long"))
    assert rows["P3"].status == "SKIP"


# --- P4: reach-risk words ----------------------------------------------------


def test_dettol_title_warns_about_reach(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(
        root,
        "dettol-short",
        title="What Happens If You Swallow Dettol?",
        thumbs={"thumb_a.json": {"phrase": "DETTOL DOSE"}},
    )
    rows = by_rule(package.check_packaging(root, "dettol-short", subject="dettol", fmt="short"))
    assert rows["P4"].status == "WARN"
    assert "dettol" in rows["P4"].message.lower()
    assert package.verdict(list(rows.values())) == "WARN"


# --- P1 when nobody says what the video is about -----------------------------


def test_missing_subject_fails_with_the_plain_prompt(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(root, "nameless", title="Your Two-Dollar Ticket vs the Math")
    rows = by_rule(package.check_packaging(root, "nameless"))
    assert rows["P1"].status == "FAIL"
    assert rows["P1"].message == package.SUBJECT_PROMPT


# --- P5: one look per channel ------------------------------------------------


def test_style_outside_the_lane_warns(tmp_path: Path) -> None:
    yaml_text = LANE_YAML.replace(
        "  film_styles: []",
        "  film_styles: [lt-dark]\n  reach_risk_terms: []\n  long_form:\n"
        "    rule: expand-a-winner\n    beat: median\n"
        "    stats_file: research/channel-audit/public/videos.json\n    stats_max_age_days: 7",
    )
    root = channel_root(tmp_path, yaml_text=yaml_text)
    production(root, "styled", title="What If You Heard Everything?", thumbs={"a.json": {"phrase": "YOU HEARD IT"}}, style="lt-scams")
    rows = by_rule(package.check_packaging(root, "styled", subject=["sound"], fmt="short"))
    assert rows["P5"].status == "WARN"
    assert "lt-scams" in rows["P5"].message
    assert rows["P1"].status == "FAIL"  # "sound" is not in that title: the rule is honest


def test_empty_film_styles_skips_p5(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    production(root, "styled", title="What If a Shark Swam Up a River?", subject=["shark"], style="lt-scams")
    rows = by_rule(package.check_packaging(root, "styled"))
    assert rows["P5"].status == "SKIP"


# --- a lane that does not exist ----------------------------------------------


def test_no_lane_block_skips_every_lane_rule(tmp_path: Path) -> None:
    root = channel_root(tmp_path, lane=False)
    assert package.load_lane(root / "config" / "channel.yaml") is None
    production(root, "anything", title="Your Two-Dollar Ticket", subject=["lottery"])
    lane_results = package.check_lane(root, topic="What if you could taste colours", subject="taste", fmt="long")
    assert {row.status for row in lane_results} == {"SKIP"}
    packaging_results = package.check_packaging(root, "anything")
    assert {row.status for row in packaging_results} == {"SKIP"}
    assert package.verdict(lane_results) == "SKIP"


def test_lane_block_loads_typed(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    lane = package.load_lane(root / "config" / "channel.yaml")
    assert lane is not None
    assert lane.id == "whatif-science"
    assert lane.primary_format == "short"
    assert lane.premise_voice == package.LANE_VOICE_SECOND_PERSON
    assert lane.long_form.beat == "median"
    assert lane.long_form.stats_max_age_days == 7
    assert "dettol" in lane.reach_risk_terms
    assert lane.film_styles == []


# --- L1: a long video expands a Short that beat the median -------------------


@pytest.fixture()
def median_root(tmp_path: Path) -> Path:
    root = channel_root(tmp_path)
    stats_file(
        root,
        [
            short("s46", 46),
            short("s53", 53),
            short("s217", 217),
            short("s592", 592, "Ants"),
            short("cNu-s2TQkiw", 886, "What if you could hear everything?"),
            {"id": "long-1", "tab": "long", "title": "A long one", "view_count": 13},
        ],
    )
    return root


def test_short_median_ignores_long_videos(median_root: Path) -> None:
    rows = package.read_stats(package.stats_path(median_root, None))
    assert package.short_median(rows) == 217


def test_long_from_a_winner_passes(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What if you could taste colours", subject="taste", fmt="long", from_short="s592"))
    assert rows["L1"].status == "PASS"
    assert "592" in rows["L1"].message and "217" in rows["L1"].message


def test_long_from_a_below_median_short_fails(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What if you could taste colours", subject="taste", fmt="long", from_short="s53"))
    assert rows["L1"].status == "FAIL"
    assert "53" in rows["L1"].message


def test_long_from_exactly_the_median_fails(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What if you could taste colours", subject="taste", fmt="long", from_short="s217"))
    assert rows["L1"].status == "FAIL"


def test_long_from_an_unknown_id_fails(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What if you could taste colours", subject="taste", fmt="long", from_short="nope"))
    assert rows["L1"].status == "FAIL"
    assert "nope" in rows["L1"].message


def test_long_with_no_from_short_fails(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What if you could taste colours", subject="taste", fmt="long"))
    assert rows["L1"].status == "FAIL"
    assert "217" in rows["L1"].message


def test_long_on_stale_numbers_fails_and_says_how_to_refresh(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    stats_file(root, [short("s1", 900)], age_days=30)
    rows = by_rule(package.check_lane(root, topic="What if you could taste colours", subject="taste", fmt="long", from_short="s1"))
    assert rows["L1"].status == "FAIL"
    assert "30 days" in rows["L1"].message
    assert "studio channel-stats" in rows["L1"].message


def test_long_with_no_numbers_at_all_fails(tmp_path: Path) -> None:
    root = channel_root(tmp_path)
    rows = by_rule(package.check_lane(root, topic="What if you could taste colours", subject="taste", fmt="long", from_short="s1"))
    assert rows["L1"].status == "FAIL"
    assert "studio channel-stats" in rows["L1"].message


def test_short_needs_no_winner(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What if you could taste colours", subject="taste", fmt="short"))
    assert rows["L1"].status == "SKIP"
    assert rows["L3"].status == "PASS"


# --- L2/L3 and the override --------------------------------------------------


def test_dettol_topic_warns_on_reach(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="What happens if you swallow Dettol", subject="dettol, cleaning", fmt="short"))
    assert rows["L2"].status == "WARN"
    assert "dettol" in rows["L2"].message.lower()
    assert package.verdict(list(rows.values())) == "WARN"


def test_short_topic_without_you_warns(median_root: Path) -> None:
    rows = by_rule(package.check_lane(median_root, topic="A shark in a river", subject="shark", fmt="short"))
    assert rows["L3"].status == "WARN"


def test_override_turns_each_fail_into_overridden(median_root: Path) -> None:
    rows = by_rule(
        package.check_lane(
            median_root,
            topic="What if you could taste colours",
            subject="taste",
            fmt="long",
            from_short="s53",
            override="The shark Short is the one people ask about",
        )
    )
    assert rows["L1"].status == "OVERRIDDEN"
    assert "The shark Short is the one people ask about" in rows["L1"].message
    assert package.verdict(list(rows.values())) == "OVERRIDDEN"


def test_a_short_override_reason_is_ignored_with_a_warning(median_root: Path) -> None:
    rows = by_rule(
        package.check_lane(
            median_root,
            topic="What if you could taste colours",
            subject="taste",
            fmt="long",
            from_short="s53",
            override="too short",
        )
    )
    assert rows["OVERRIDE"].status == "WARN"
    assert rows["L1"].status == "FAIL"


# --- the two command line tools ----------------------------------------------


def test_check_packaging_cli_exits_one_on_the_lottery(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    module = _load_script("scripts/check_packaging.py", "check_packaging_tool")
    root = channel_root(tmp_path / "repo")
    production(
        root,
        "lottery-harder-on-purpose",
        title="Your Two-Dollar Ticket vs the Math Behind the Sign",
        thumbs={"thumb_a.json": {"number": "*$1.5*", "unit": "BILLION", "phrase": "ON PURPOSE."}},
    )
    monkeypatch.setattr(module, "ROOT", root)
    code = module.main(["lottery-harder-on-purpose", "--subject", "lottery, powerball, jackpot"])
    out = capsys.readouterr().out
    assert code == 1
    assert "P1 FAIL" in out
    assert "Verdict: FAIL" in out


def test_check_packaging_cli_json_shape(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    module = _load_script("scripts/check_packaging.py", "check_packaging_tool")
    root = channel_root(tmp_path / "repo")
    production(root, "shark-in-river-water", title="What If You Put a Shark in River Water?", subject=["shark"])
    monkeypatch.setattr(module, "ROOT", root)
    assert module.main(["shark-in-river-water", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["verdict"] == "PASS"
    assert [row["rule"] for row in payload["results"]][:2] == ["P1", "P2"]
    assert all(row["status"] in {"PASS", "WARN", "FAIL", "SKIP", "OVERRIDDEN"} for row in payload["results"])


def test_check_packaging_cli_reports_a_lane_skip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    module = _load_script("scripts/check_packaging.py", "check_packaging_tool")
    root = channel_root(tmp_path / "repo", lane=False)
    production(root, "anything")
    monkeypatch.setattr(module, "ROOT", root)
    assert module.main(["anything"]) == 0
    out = capsys.readouterr().out
    assert "LANE SKIP" in out
    assert "Verdict: SKIP" in out


def test_check_lane_cli_passes_on_the_winner(median_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    module = _load_script("scripts/check_lane.py", "check_lane_tool")
    monkeypatch.setattr(module, "ROOT", median_root)
    assert (
        module.main(
            [
                "--topic", "What if you could taste colours",
                "--subject", "taste, colour",
                "--format", "long",
                "--from-short", "cNu-s2TQkiw",
            ]
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "L1 PASS" in out
    assert "886" in out and "217" in out


def test_check_lane_cli_fails_and_overrides(median_root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    module = _load_script("scripts/check_lane.py", "check_lane_tool")
    monkeypatch.setattr(module, "ROOT", median_root)
    base = ["--topic", "What if you could taste colours", "--subject", "taste", "--format", "long", "--from-short", "s53"]
    assert module.main(base) == 1
    assert "L1 FAIL" in capsys.readouterr().out
    assert module.main([*base, "--override", "The shark Short is the one people ask about"]) == 0
    out = capsys.readouterr().out
    assert "L1 OVERRIDDEN" in out
    assert "Verdict: OVERRIDDEN" in out


# --- studio make -------------------------------------------------------------


def test_make_refuses_a_lane_fail_and_creates_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    root = channel_root(tmp_path)
    stats_file(root, [short("s1", 100)])
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    code = cli.main(
        ["make", "What if you could taste colours", "--style", "lt-scams", "--subject", "taste", "--from-short", "unknown"]
    )
    assert code == 2
    assert not (root / "productions").exists() or not any((root / "productions").iterdir())
    assert "L1 FAIL" in capsys.readouterr().err


def test_make_requires_the_subject_on_a_lane(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    root = channel_root(tmp_path)
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    assert cli.main(["make", "What if you could taste colours", "--style", "lt-scams"]) == 2
    assert package.SUBJECT_PROMPT in capsys.readouterr().err


def test_make_runs_with_no_lane_block(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_root(tmp_path, lane=False)
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    code = cli.main(["make", "Why Leaves Turn Red", "--style", "lt-scams", "--until", "research"])
    out = capsys.readouterr().out
    assert code == 0
    assert "created" in out
    assert (root / "productions" / "why-leaves-turn-red").is_dir()


def test_make_writes_the_subject_and_records_an_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_root(tmp_path)
    stats_file(root, [short("s1", 1000)])
    monkeypatch.setenv("STUDIO_ROOT", str(root))
    code = cli.main(
        [
            "make", "What if you could taste colours", "--style", "lt-scams",
            "--subject", "taste, colour",
            "--from-short", "s1",
            "--override", "The colour Short is the one people share",
            "--until", "research",
        ]
    )
    capsys.readouterr()
    assert code == 0
    prod = root / "productions" / "what-if-you-could-taste-colours"
    assert json.loads((prod / "subject.json").read_text())["subject_terms"] == ["taste", "colour"]
    events = [json.loads(line) for line in (prod / "events.jsonl").read_text().splitlines() if line.strip()]
    overrides = [row for row in events if row["event"] == "lane_override"]
    assert len(overrides) == 1
    assert overrides[0]["detail"] == "The colour Short is the one people share"


# --- the browser API ---------------------------------------------------------


@pytest.fixture()
def api_root(tmp_path: Path) -> Path:
    root = channel_root(tmp_path)
    config = root / "config"
    shutil.copyfile(REPO / "config" / "models.yaml", config / "models.yaml")
    (config / "pipeline.yaml").write_text(PIPELINE, encoding="utf-8")
    studio_bin = root / ".venv" / "bin" / "studio"
    studio_bin.parent.mkdir(parents=True)
    studio_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    studio_bin.chmod(0o755)
    style_dir = root / "harness" / "style" / "lt-scams"
    style_dir.mkdir(parents=True)
    (style_dir / "STYLE.md").write_text("# STYLE\n\nPaper cut.\n", encoding="utf-8")
    (style_dir / "styleframe.jpg").write_bytes(b"jpg")
    (root / "harness" / "style" / "APPROVALS.md").write_text(APPROVALS, encoding="utf-8")
    stats_file(
        root,
        [short("s46", 46), short("s217", 217), short("cNu-s2TQkiw", 886, "What if you could hear everything?")],
    )
    return root


@pytest.fixture()
def launched(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    calls: list[list[str]] = []

    def fake_launch(args: list[str], log_path: Path, root: Path | None = None) -> int:
        calls.append(list(args))
        return 4242

    monkeypatch.setattr(runner, "launch", fake_launch)
    return calls


def _client(root: Path) -> TestClient:
    return TestClient(create_app(root))


def test_api_make_returns_422_when_the_long_video_has_no_winner(api_root: Path, launched: list[list[str]]) -> None:
    with _client(api_root) as http:
        response = http.post(
            "/api/make",
            json={
                "topic": "What if you could taste colours",
                "style": "lt-scams",
                "subject": "taste",
                "from_short": "s46",
            },
        )
    assert response.status_code == 422
    assert "median" in response.json()["detail"]
    assert launched == []


def test_api_make_returns_422_when_the_long_video_names_nobody(api_root: Path, launched: list[list[str]]) -> None:
    with _client(api_root) as http:
        response = http.post(
            "/api/make",
            json={
                "topic": "What if you could taste colours",
                "style": "lt-scams",
                "subject": "taste",
                "from_short": "not-a-video",
            },
        )
    assert response.status_code == 422
    assert "not-a-video" in response.json()["detail"]
    assert launched == []


def test_api_make_returns_422_without_a_subject(api_root: Path, launched: list[list[str]]) -> None:
    with _client(api_root) as http:
        response = http.post("/api/make", json={"topic": "What if you could taste colours", "style": "lt-scams"})
    assert response.status_code == 422
    assert response.json()["detail"] == package.SUBJECT_PROMPT
    assert launched == []


def test_api_make_passes_the_subject_and_the_short(api_root: Path, launched: list[list[str]]) -> None:
    with _client(api_root) as http:
        response = http.post(
            "/api/make",
            json={
                "topic": "What if you could taste colours",
                "style": "lt-scams",
                "subject": "taste, colour",
                "from_short": "cNu-s2TQkiw",
            },
        )
    assert response.status_code == 202
    assert response.json()["slug"] == "what-if-you-could-taste-colours"
    args = launched[0]
    assert args[1] == "make"
    assert "--subject" in args and args[args.index("--subject") + 1] == "taste, colour"
    assert args[args.index("--from-short") + 1] == "cNu-s2TQkiw"
    assert args[-2:] == ["--until", "script"]


def test_api_make_shows_a_warn_without_blocking(api_root: Path, launched: list[list[str]]) -> None:
    with _client(api_root) as http:
        response = http.post(
            "/api/make",
            json={
                "topic": "What if you swallowed river water with a shark in it",
                "style": "lt-scams",
                "subject": "shark",
                "format": "long",
                "from_short": "cNu-s2TQkiw",
            },
        )
    # A valid long request (it expands a winning Short) with a reach-risk word: WARN, not blocked.
    assert response.status_code == 202
    assert any("swallow" in note for note in response.json()["warnings"])


def test_api_shorts_marks_which_beat_the_median(api_root: Path) -> None:
    with _client(api_root) as http:
        body = http.get("/api/channel/shorts").json()
    assert body["median"] == 217
    assert body["stale"] is False
    assert body["file_age_days"] == 0
    by_id = {row["id"]: row for row in body["shorts"]}
    assert by_id["cNu-s2TQkiw"]["beats_median"] is True
    assert by_id["s217"]["beats_median"] is False
    assert by_id["s46"]["beats_median"] is False


def test_api_check_packaging_is_read_only(api_root: Path) -> None:
    production(
        api_root,
        "lottery-harder-on-purpose",
        title="Your Two-Dollar Ticket vs the Math Behind the Sign",
        thumbs={"thumb_a.json": {"number": "*$1.5*", "unit": "BILLION", "phrase": "ON PURPOSE."}},
        subject=["lottery", "powerball", "jackpot"],
    )
    before = sorted(path.as_posix() for path in (api_root / "productions").rglob("*"))
    with _client(api_root) as http:
        response = http.post(
            "/api/productions/lottery-harder-on-purpose/check-packaging",
            json={"title": "Why Did Powerball Make Its Jackpot Harder to Win?", "thumb_text": "ON PURPOSE."},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["verdict"] == "FAIL"
    rows = by_rule([package.RuleResult(**row) for row in body["results"]])
    assert rows["P1"].status == "PASS"
    assert rows["P2"].status == "FAIL"
    after = sorted(path.as_posix() for path in (api_root / "productions").rglob("*"))
    assert before == after


def test_api_check_packaging_rejects_a_path_like_slug(api_root: Path) -> None:
    with _client(api_root) as http:
        response = http.post(
            "/api/productions/..%2F..%2Fetc/check-packaging",
            json={"title": "x", "thumb_text": "y"},
        )
        missing = http.post(
            "/api/productions/no-such-video/check-packaging",
            json={"title": "x", "thumb_text": "y"},
        )
    assert response.status_code in {404, 405, 422}
    assert missing.status_code == 404


def test_api_starts_a_channel_stats_refresh(api_root: Path, launched: list[list[str]]) -> None:
    with _client(api_root) as http:
        response = http.post("/api/channel/stats")
    assert response.status_code == 202
    assert launched[0][1:] == ["channel-stats"]


# --- the pull tool -----------------------------------------------------------


def _pull_module():
    return _load_script("tools/channel-stats/pull.py", "channel_stats_pull")


def _fake_yt_dlp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, backend: dict[str, Any]) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    binary = bin_dir / "yt-dlp"
    body = (FIXTURES / "fake_yt_dlp.py").read_text(encoding="utf-8").split("\n", 1)[1]
    binary.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    binary.chmod(0o755)
    data = tmp_path / "fake_data.json"
    data.write_text(json.dumps(backend), encoding="utf-8")
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("FAKE_YT_DLP_DATA", str(data))
    return binary


def test_pull_writes_the_five_step_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    module = _pull_module()
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    backend = {
        "tabs": {"shorts": ["s1"], "videos": ["v1"], "streams": []},
        "videos": {
            "s1": {
                "title": "What if you could hear everything?",
                "upload_date": "20261120",
                "duration": 42,
                "view_count": 886,
                "like_count": 30,
                "comment_count": 2,
                "description": "A Short.",
                "tags": ["science"],
                "thumbnail": "https://example.test/s1.jpg",
                "webpage_url": "https://www.youtube.com/watch?v=s1",
            },
            "v1": {
                "title": "A long video",
                "upload_date": "20261110",
                "duration": 600,
                "view_count": 13,
                "like_count": 1,
                "comment_count": 0,
                "description": "A long one.",
                "tags": [],
                "thumbnail": "https://example.test/v1.jpg",
                "webpage_url": "https://www.youtube.com/watch?v=v1",
            },
        },
        "channel": {"id": "UC_test", "channel_follower_count": 8, "title": "The What If Club"},
    }
    _fake_yt_dlp(tmp_path, monkeypatch, backend)
    out = tmp_path / "public"
    summary = module.pull(
        "https://www.youtube.com/@TheWhatIfClubTV",
        out,
        fetch=lambda url: b"jpeg",
        today=__import__("datetime").date(2026, 11, 29),
    )

    assert summary["videos"] == 2
    assert summary["with_views"] == 2
    assert summary["failures"] == []

    videos = json.loads((out / "videos.json").read_text(encoding="utf-8"))
    assert [row["id"] for row in videos] == ["v1", "s1"]  # oldest upload first
    assert videos[1]["days_since_upload"] == 9
    assert videos[1]["views_per_day"] == 88.6
    assert videos[0]["tab"] == "long" and videos[1]["tab"] == "short"

    rows = (out / "videos.csv").read_text(encoding="utf-8").splitlines()
    assert rows[0].startswith("id,tab,title,upload_date,duration,view_count")
    assert "description" not in rows[0]

    assert (out / "thumbs" / "20261120_s1.jpg").read_bytes() == b"jpeg"
    assert (out / "thumbs" / "20261110_v1.jpg").is_file()
    header = json.loads((out / "channel.json").read_text(encoding="utf-8"))
    assert header["channel_follower_count"] == 8


def test_pull_survives_a_video_it_cannot_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    module = _pull_module()
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    backend = {
        "tabs": {"shorts": ["gone", "ok"], "videos": [], "streams": []},
        "videos": {"ok": {"title": "Fine", "view_count": 5, "upload_date": "20261120", "thumbnail": ""}},
        "channel": {},
    }
    _fake_yt_dlp(tmp_path, monkeypatch, backend)
    summary = module.pull("https://www.youtube.com/@x", tmp_path / "out", fetch=lambda url: b"j", thumbs=False)
    assert summary["videos"] == 1
    assert len(summary["failures"]) == 1
    assert "gone" in summary["failures"][0]


def test_default_channel_reads_channel_yaml(tmp_path: Path) -> None:
    module = _pull_module()
    root = channel_root(tmp_path)
    assert module.default_channel(root) == "https://www.youtube.com/@TheWhatIfClubTV"


def test_studio_channel_stats_writes_into_the_research_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The CLI wrapper: temp root, fake yt-dlp on PATH, files under research/."""
    root = channel_root(tmp_path)
    tool = root / "tools" / "channel-stats" / "pull.py"
    tool.parent.mkdir(parents=True)
    shutil.copyfile(REPO / "tools" / "channel-stats" / "pull.py", tool)
    backend = {
        "tabs": {"shorts": ["s1"], "videos": [], "streams": []},
        "videos": {"s1": {"title": "A Short", "view_count": 42, "upload_date": "20261120"}},
        "channel": {"id": "UC_test"},
    }
    _fake_yt_dlp(tmp_path, monkeypatch, backend)
    monkeypatch.setattr(cli.paths, "ROOT", root)
    monkeypatch.setattr("studio.package.time.sleep", lambda seconds: None)

    assert cli.main(["channel-stats", "--no-thumbs", "--no-api"]) == 0
    out = capsys.readouterr().out
    assert "1 videos (1 with a view count)" in out
    written = root / "research" / "channel-audit" / "public" / "videos.json"
    assert json.loads(written.read_text(encoding="utf-8"))[0]["id"] == "s1"
    assert (written.parent / "channel.json").is_file()


def test_reapproval_row_supersedes_the_older_one(tmp_path: Path) -> None:
    from studio.web import data as web_data

    table = tmp_path / "APPROVALS.md"
    table.write_text(
        "| style | approved by | at | STYLE.md sha256 | styleframe sha256 | note |\n"
        "|---|---|---|---|---|---|\n"
        "| wi-crayon | user | 2026-11-29 | aaaaaaaaaaaa | f1 | first |\n"
        "| lt-money | user | 2026-11-26 | bbbbbbbbbbbb | f2 | |\n"
        "| wi-crayon | user | 2026-11-29 | cccccccccccc | f1 | re-approved |\n",
        encoding="utf-8",
    )
    rows = web_data.parse_style_approvals(table)
    assert [row["style"] for row in rows] == ["lt-money", "wi-crayon"]
    assert rows[1]["style_sha256"] == "cccccccccccc"

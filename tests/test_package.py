"""Offline tests for the packaging stage: SRT, niche index, generation, ranking."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from studio import llm, package, paths
from studio.package import (
    JudgeReport,
    NicheIndex,
    PackageConfig,
    PackageDraft,
    build_cues,
    build_srt_from_script,
    candidate_features,
    clean_source_title,
    format_timestamp,
    load_niche,
    rank_titles,
    title_features,
    write_srt,
)

BANNED = ["you won't believe", "insane", "shocking", "gone wrong", "!!!", "clickbait"]


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    """Every usage log and production path stays inside tmp_path."""
    monkeypatch.setattr(paths, "PRODUCTIONS_DIR", tmp_path / "productions")
    monkeypatch.setattr(paths, "ROOT", tmp_path)
    return tmp_path


@pytest.fixture
def config() -> PackageConfig:
    return PackageConfig(banned_phrases=list(BANNED))


@pytest.fixture
def script() -> dict:
    return {
        "title": "What If You Shine a Flashlight at the Bottom of the Ocean?",
        "lines": [
            {"id": "L01", "text": "Switch it on."},
            {"id": "L02", "text": "Three and a half kilometers down, your beam finds flakes."},
            {"id": "L03", "text": "Nothing you can see is looking back."},
        ],
    }


@pytest.fixture
def timeline() -> dict:
    return {
        "durationSeconds": 6.0,
        "captions": [
            {"text": "Switch it on.", "start": 0.4, "end": 1.4},
            {"text": "Three and a half kilometers down,", "start": 2.3, "end": 3.2},
            {"text": "your beam finds flakes.", "start": 3.2, "end": 4.1},
            {"text": "Nothing you can see is looking back.", "start": 5.0, "end": 6.0},
        ],
    }


@pytest.fixture
def niche_file(tmp_path):
    rows = [
        {"q": "what if ocean", "id": "a", "channel": "What If", "title": "What If You Shone a Light in the Deep Ocean?", "duration": 600, "views": 900_000},
        {"q": "what if ocean", "id": "b", "channel": "DeepBlue", "title": "What If the Ocean Was Completely Dark?", "duration": 240, "views": 400_000},
        {"q": "shorts", "id": "c", "channel": "TinyScience", "title": "Flashlight beam in the deep sea #shorts", "duration": 45, "views": 120_000},
        {"q": "shorts", "id": "d", "channel": "TinyScience", "title": "Ocean flashlight trick #shorts", "duration": 60, "views": 80_000},
        {"q": "shorts", "id": "e", "channel": "TinyScience", "title": "Flashlight in ocean at night", "duration": 120, "views": 60_000},
        {"q": "shorts", "id": "f", "channel": "TinyScience", "title": "Flashlight ocean pressure test", "duration": 90, "views": 40_000},
        {"q": "shorts", "id": "g", "channel": "TinyScience", "title": "Flashlight ocean creature spot", "duration": 150, "views": 20_000},
        {"q": "long", "id": "h", "channel": "LongForm", "title": "Just chatting about my day", "duration": 600, "views": 10_000},
        {"q": "shorts", "id": "i", "channel": "TinyScience", "title": "Another vlog nobody cares about", "duration": 30, "views": 500},
    ]
    path = tmp_path / "harvest-2026-11-21-month.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


# --- SRT ----------------------------------------------------------------------


def test_format_timestamp_pads_hours_and_milliseconds():
    assert format_timestamp(0) == "00:00:00,000"
    assert format_timestamp(61.5) == "00:01:01,500"
    assert format_timestamp(3661.007) == "01:01:01,007"
    assert format_timestamp(-3) == "00:00:00,000"


def test_write_srt_shape(timeline, tmp_path):
    out = tmp_path / "captions.srt"
    cues = write_srt(timeline["captions"], out)
    assert len(cues) == 4
    text = out.read_text(encoding="utf-8")
    blocks = text.strip().split("\n\n")
    assert len(blocks) == 4
    assert blocks[0] == (
        "1\n00:00:00,400 --> 00:00:01,400\nSwitch it on."
    )
    assert blocks[1].startswith("2\n00:00:02,300 --> 00:00:03,200\n")
    assert text.endswith("\n")


def test_write_srt_clamps_overlap_to_next_start(tmp_path):
    captions = [
        {"text": "first", "start": 0.0, "end": 2.5},
        {"text": "second", "start": 2.0, "end": 3.0},
    ]
    cues = write_srt(captions, tmp_path / "c.srt")
    assert [round(cue.end, 3) for cue in cues] == [2.0, 3.0]
    assert cues[0].end <= cues[1].start


def test_write_srt_drops_zero_length_and_empty_cues(tmp_path):
    captions = [
        {"text": "keep", "start": 0.0, "end": 1.0},
        {"text": "   ", "start": 1.0, "end": 2.0},
        {"text": "zero", "start": 2.0, "end": 2.0},
        {"text": "swallowed", "start": 3.0, "end": 3.0},
    ]
    cues = write_srt(captions, tmp_path / "c.srt")
    assert [cue.text for cue in cues] == ["keep"]
    assert [cue.index for cue in cues] == [1]


def test_write_srt_sorts_out_of_order_captions(tmp_path):
    captions = [
        {"text": "later", "start": 5.0, "end": 6.0},
        {"text": "earlier", "start": 1.0, "end": 2.0},
    ]
    cues = build_cues(captions)
    assert [cue.text for cue in cues] == ["earlier", "later"]
    assert [cue.index for cue in cues] == [1, 2]


def test_script_and_srt_agree(timeline, script):
    assert build_srt_from_script(timeline, script) == []


def test_script_vs_srt_mismatch_is_reported_not_raised(timeline, script):
    timeline["captions"][1]["text"] = "Two kilometers down,"
    mismatches = build_srt_from_script(timeline, script)
    assert mismatches
    assert any("first difference" in item for item in mismatches)
    assert any("missing from captions" in item for item in mismatches)


def test_missing_script_line_is_reported(timeline, script):
    script["lines"].append({"id": "L99", "text": "A line nobody spoke."})
    mismatches = build_srt_from_script(timeline, script)
    assert any("A line nobody spoke." in item for item in mismatches)


# --- niche index --------------------------------------------------------------


def test_load_niche_keeps_shorts_and_what_if_only(niche_file):
    niche = load_niche(niche_file)
    titles = {row.title for row in niche.rows}
    assert len(niche.rows) == 8
    assert "Just chatting about my day" not in titles  # 600 s, no "what if"
    assert "Another vlog nobody cares about" in titles  # 30 s short
    assert all(row.duration <= 180 or "what if" in row.title.lower() for row in niche.rows)


def test_load_niche_missing_file_is_empty(tmp_path):
    niche = load_niche(tmp_path / "nope.jsonl")
    assert niche.rows == []
    assert niche.token_stats == {}
    assert load_niche(None).rows == []


def test_niche_token_stats_use_median_and_count(niche_file):
    niche = load_niche(niche_file)
    stats = niche.token_stats["flashlight"]
    assert stats.count == 5
    assert stats.median_views == 60_000  # median of 120k,80k,60k,40k,20k


def test_niche_top_titles_sorted_by_views(niche_file):
    niche = load_niche(niche_file)
    top = niche.top_titles(3)
    assert [row.views for row in top] == [900_000, 400_000, 120_000]


def test_title_features_shape(niche_file):
    niche = load_niche(niche_file)
    features = title_features(
        "What If Your Flashlight Hit Nothing?",
        niche,
        topic="What If You Shine a Flashlight at the Bottom of the Ocean?",
        hook="Switch it on.",
        banned_phrases=BANNED,
        overlap_max=10.0,
    )
    assert features.chars == len("What If Your Flashlight Hit Nothing?")
    assert features.words == 6
    assert features.starts_with_what_if is True
    assert features.front_loaded is True  # "flashlight" lands inside the first 40 chars
    assert 0.0 <= features.niche_overlap <= 1.0
    assert features.niche_overlap_raw > 0
    assert "flashlight" in features.matched_terms
    assert features.banned_hits == []
    assert features.duplicate_of_hook is False


def test_title_features_flags_banned_and_duplicate(niche_file):
    niche = load_niche(niche_file)
    features = title_features(
        "Insane Shocking Trick!!!",
        niche,
        topic="ocean",
        hook="Insane Shocking Trick!!!",
        banned_phrases=BANNED,
    )
    assert set(features.banned_hits) == {"insane", "shocking", "!!!"}
    assert features.duplicate_of_hook is True


def test_title_features_front_loaded_needs_topic_word_early(niche_file):
    niche = load_niche(niche_file)
    late = title_features(
        "A Very Long Setup Before We Finally Mention an Ocean",
        niche,
        topic="ocean",
        banned_phrases=BANNED,
    )
    early = title_features("Ocean Light at 3.5 km", niche, topic="ocean", banned_phrases=BANNED)
    assert late.front_loaded is False
    assert early.front_loaded is True


def test_overlap_ignores_rare_tokens():
    niche = NicheIndex(
        rows=[],
        token_stats={},
    )
    features = title_features("Unique Wording Here", niche, topic="unique", banned_phrases=BANNED)
    assert features.niche_overlap_raw == 0.0
    assert features.matched_terms == []


def test_candidate_features_normalises_overlap_to_one(niche_file):
    niche = load_niche(niche_file)
    titles = [
        "Flashlight ocean pressure test",
        "Nothing At All Relevant Here",
    ]
    rows = candidate_features(titles, niche, topic="flashlight", banned_phrases=BANNED)
    assert rows[0].niche_overlap == pytest.approx(1.0)
    assert rows[1].niche_overlap == 0.0
    assert rows[0].niche_overlap_raw > rows[1].niche_overlap_raw


# --- generation and judging with an injected transport ------------------------

CANNED_TITLES = [
    "What If Your Flashlight Went Out at 3.5 km Down?",
    "Shining a Flashlight at the Bottom of the Ocean",
    "You Point a Light Into the Deep. Nothing Looks Back",
    "The Ocean Floor Is Watching Your Flashlight",
    "Insane Ocean Flashlight Trick!!!",
    "What Lives Below Your Flashlight Beam?",
]


def canned_draft(**overrides) -> dict:
    payload = {
        "titles": list(CANNED_TITLES),
        "description": (
            "Three and a half kilometers down, your beam finds almost nothing.\n"
            "Below that depth the water swallows light in metres.\n"
            "What is down there does not need light to find you."
        ),
        "hashtags": ["#ocean", "#deepsea", "#science"],
        "tags": [
            "ocean", "deep sea", "flashlight", "what if", "science",
            "marine snow", "bioluminescence", "shorts", "deep ocean",
            "pressure", "darkness",
        ],
        "pinned_comment": "Would you rather swim down there with the light on, or in total darkness?",
    }
    payload.update(overrides)
    return payload


def judge_payload(titles: list[str], top_first: str | None = None) -> dict:
    entries = []
    for title in titles:
        high = title == (top_first or titles[0])
        entries.append(
            {
                "title": title,
                "curiosity": 9 if high else 6,
                "clarity": 9 if high else 6,
                "accuracy": 9 if high else 6,
                "reason": "clear and pay-off-able" if high else "generic",
            }
        )
    return {"titles": entries}


def make_transport(draft: dict, judged_titles: list[str], top_first: str | None = None):
    calls: list[tuple[str, dict]] = []

    def transport(spec, payload):
        calls.append((spec.key, payload))
        if "Score every candidate title" in json.dumps(payload):
            return json.dumps(judge_payload(judged_titles, top_first)), {}
        return json.dumps(draft), {}

    transport.calls = calls  # type: ignore[attr-defined]
    return transport


def test_draft_schema_accepts_canned_payload():
    draft = PackageDraft.model_validate(canned_draft())
    assert len(draft.titles) == 6


def test_shorts_hashtag_added_when_missing():
    draft = PackageDraft.model_validate(canned_draft())
    assert any(tag.lower() == "#shorts" for tag in draft.hashtags)
    assert draft.hashtags.index("#Shorts") <= 2


def test_shorts_moved_into_first_three_when_last():
    draft = PackageDraft.model_validate(
        canned_draft(hashtags=["#ocean", "#deepsea", "#science", "#shorts"])
    )
    assert draft.hashtags[:3][2].lower() == "#shorts"


def test_hashtags_deduplicated_and_hash_prefixed():
    draft = PackageDraft.model_validate(
        canned_draft(hashtags=["ocean", "#ocean", "shorts"])
    )
    assert draft.hashtags[0] == "#ocean"
    assert len([tag for tag in draft.hashtags if tag.lower() == "#ocean"]) == 1


def test_description_hook_over_100_chars_rejected():
    long_hook = "x" * 101 + "\nand more"
    with pytest.raises(ValueError, match="hook"):
        PackageDraft.model_validate(canned_draft(description=long_hook))


def test_title_over_60_chars_rejected():
    with pytest.raises(ValueError, match="60 chars"):
        PackageDraft.model_validate(canned_draft(titles=["y" * 61] + CANNED_TITLES[1:]))


def test_pinned_comment_must_be_a_question_without_subscribe():
    with pytest.raises(ValueError, match="question"):
        PackageDraft.model_validate(canned_draft(pinned_comment="Thanks for watching everyone"))
    with pytest.raises(ValueError, match="subscribe"):
        PackageDraft.model_validate(
            canned_draft(pinned_comment="Want more? Like and subscribe below?")
        )


def test_generation_retries_once_with_validation_error(sandbox, script, config):
    bad = canned_draft(titles=CANNED_TITLES[:3])  # too few titles
    good = canned_draft()
    seen: list[str] = []

    def transport(spec, payload):
        prompt = json.dumps(payload)
        if "failed validation" in prompt:
            seen.append("retry")
            return json.dumps(good), {}
        seen.append("first")
        return json.dumps(bad), {}

    draft, result = package.generate_packaging(
        script, {"selected": {"id": "x", "description": "d"}}, NicheIndex(),
        config, production="demo", transport=transport,
    )
    assert seen == ["first", "retry"]
    assert len(draft.titles) == 6
    assert result.model_key == "glm-flash-ocgo"  # packager's first candidate
    log = (sandbox / "productions" / "demo" / "usage.jsonl").read_text().splitlines()
    assert len(log) == 2


def test_generation_regenerates_once_when_the_draft_overclaims(sandbox, script, config):
    """N9: a universal claim the script does not make costs one regeneration."""
    overclaim = canned_draft(
        description=(
            "Every eye down there is built for blue.\n"
            "Below that depth the water swallows light.\n"
            "What is down there does not need light to find you."
        )
    )
    clean = canned_draft()
    seen: list[str] = []

    def transport(spec, payload):
        prompt = json.dumps(payload)
        if "claims more than the script does" in prompt:
            seen.append("regenerated")
            return json.dumps(clean), {}
        seen.append("first")
        return json.dumps(overclaim), {}

    draft, _ = package.generate_packaging(
        script, {}, NicheIndex(), config, production="demo", transport=transport
    )
    assert seen == ["first", "regenerated"]
    assert draft.description.startswith("Three and a half kilometers down")


def test_generation_does_not_regenerate_a_honest_draft(script, config):
    transport = make_transport(canned_draft(), CANNED_TITLES)
    package.generate_packaging(
        script, {}, NicheIndex(), config, production="demo", transport=transport
    )
    assert len(transport.calls) == 1


def test_generation_prompt_forbids_overclaiming(script, config):
    messages = package.generation_messages(script, {}, NicheIndex(), config)
    prompt = json.dumps(messages)
    assert "Never state anything stronger than the script" in prompt
    assert "hedges" in prompt


def test_judging_prompt_penalises_anthropomorphic_overclaims(script):
    messages = package.judging_messages(["The Deep Hates You"], script, {})
    prompt = json.dumps(messages)
    assert "Score every candidate title" in prompt
    assert "hates you" in prompt
    assert "3 or lower on accuracy" in prompt


def test_generation_fails_after_two_invalid_responses(script, config):
    def transport(spec, payload):
        return json.dumps({"titles": ["only one"]}), {}

    with pytest.raises(ValueError, match="invalid PackageDraft"):
        package.generate_packaging(
            script, {}, NicheIndex(), config, production="demo", transport=transport
        )


def test_judge_uses_a_different_model_than_packager(sandbox, script, config):
    transport = make_transport(canned_draft(), CANNED_TITLES)
    draft, packager_result = package.generate_packaging(
        script, {}, NicheIndex(), config, production="demo", transport=transport
    )
    report, judge_result = package.judge_titles(
        list(draft.titles), script, {},
        packager_model_key=packager_result.model_key, production="demo", transport=transport,
    )
    assert packager_result.model_key == "glm-flash-ocgo"
    assert judge_result.model_key == "deepseek-flash-ocgo"
    assert len(report.titles) == len(CANNED_TITLES)


def test_judge_routing_rejects_a_single_model_role():
    routing = llm.load_routing()
    role = routing.roles["fact_checker"].model_copy(update={"models": ["glm-flash"]})
    broken = routing.model_copy(update={"roles": {**routing.roles, "fact_checker": role}})
    with pytest.raises(ValueError, match="independent model"):
        package.judge_routing("glm-flash", broken)


def test_judge_scores_out_of_range_rejected(script):
    def transport(spec, payload):
        return json.dumps(
            {"titles": [{"title": "T", "curiosity": 11, "clarity": 5, "accuracy": 5, "reason": "x"}]}
        ), {}

    with pytest.raises(ValueError, match="invalid JudgeReport"):
        package.judge_titles(
            ["T"], script, {}, packager_model_key="glm-flash",
            production="demo", transport=transport,
        )


# --- ranking ------------------------------------------------------------------


def _rank(titles, judged, config, niche=None, topic="ocean", hook="Switch it on.", top_first=None):
    padded = list(titles)
    while len(padded) < 6:
        padded.append(f"Filler Candidate Number {len(padded) + 1}")
    draft = PackageDraft.model_validate(canned_draft(titles=padded))
    report = JudgeReport.model_validate(judge_payload(judged if len(judged) == len(padded) else padded, top_first))
    return rank_titles(draft, report, niche, config, topic=topic, hook=hook)


def test_ranking_order_follows_scores(config):
    rows = _rank(CANNED_TITLES, CANNED_TITLES, config)
    assert [row["rank"] for row in rows] == list(range(1, len(rows) + 1))
    scores = [row["score"] for row in rows]
    assert scores == sorted(scores, reverse=True)
    assert sum(1 for row in rows if row["top_3"]) == 3


def test_banned_phrase_gets_penalised(config):
    rows = _rank(CANNED_TITLES, CANNED_TITLES, config)
    banned = next(row for row in rows if row["title"] == "Insane Ocean Flashlight Trick!!!")
    clean = next(row for row in rows if row["title"] == "The Ocean Floor Is Watching Your Flashlight")
    assert banned["features"]["banned_hits"]
    # Same judge scores, same niche overlap, no front-load bonus: the -0.5 per hit decides.
    assert banned["score"] < clean["score"]
    assert banned["rank"] > clean["rank"]


def test_duplicate_of_hook_gets_penalised(config):
    titles = list(CANNED_TITLES)
    titles[0] = "Switch it on."
    rows = _rank(titles, titles, config, hook="Switch it on.")
    duplicate = next(row for row in rows if row["title"] == "Switch it on.")
    assert duplicate["features"]["duplicate_of_hook"] is True


def test_shorter_title_wins_on_equal_judge_scores(config):
    short = "Ocean Light Down Deep"
    long = "The Ocean Floor Is Silently Watching Your Flashlight Beam"
    assert len(long) > config.short_title_max_chars
    rows = {row["title"]: row for row in _rank([short, long], [short, long], config)}
    assert rows[short]["score"] > rows[long]["score"]
    assert rows[short]["features"]["chars"] <= config.short_title_max_chars
    assert rows[long]["features"]["chars"] > config.short_title_max_chars


def test_score_formula_matches_weights():
    cfg = PackageConfig(banned_phrases=[])
    features = title_features("What If Your Beam Went Dark?", NicheIndex(), topic="beam")
    score = package.score_title(mean_judge=10.0, features=features, config=cfg)
    expected = cfg.weight("judge") * 1.0 + cfg.weight("front_loaded") * 1.0
    expected += cfg.weight("short_title") * 1.0
    assert score == pytest.approx(expected)


def test_judge_ignores_a_title_it_was_not_asked_about(config):
    draft = PackageDraft.model_validate(canned_draft(titles=CANNED_TITLES))
    report = JudgeReport.model_validate(judge_payload(CANNED_TITLES[:3]))
    rows = rank_titles(draft, report, NicheIndex(), config)
    unjudged = [row for row in rows if not row["judged"]]
    assert len(unjudged) == 3
    assert all(row["judge"]["mean"] == 0.0 for row in unjudged)


# --- output files -------------------------------------------------------------


def test_package_production_writes_every_file(sandbox, script, timeline, niche_file):
    production = sandbox / "productions" / "demo"
    production.mkdir(parents=True)
    (production / "03_script.json").write_text(json.dumps(script))
    (production / "07_timeline.json").write_text(json.dumps(timeline))
    (production / "02_concepts.json").write_text(
        json.dumps({"selected": {"id": "borrowed-eyes", "description": "Diver POV."}})
    )
    (production / "sources.json").write_text(
        json.dumps([{"id": "S1", "url": "https://example.test/a", "title": "Light in the sea"}])
    )

    transport = make_transport(canned_draft(), CANNED_TITLES)
    result = package.package_production(
        "demo", niche_data=niche_file, transport=transport
    )
    out = production / "10_package"
    for name in (
        "captions.srt", "title_candidates.json", "description.md",
        "tags.txt", "pinned_comment.md", "package.json",
    ):
        assert (out / name).exists(), name

    assert result["chosen_title"] is None
    assert result["srt_mismatches"] == []
    assert len(result["top_3"]) == 3

    description = (out / "description.md").read_text()
    blocks = description.strip().split("\n\n")
    assert blocks[0].startswith("Three and a half kilometers down")
    assert blocks[1].startswith("Sources:")
    assert "https://example.test/a" in blocks[1]
    assert blocks[2].startswith("#")

    assert ", " in (out / "tags.txt").read_text()
    assert (out / "pinned_comment.md").read_text().strip().endswith("?")

    package_json = json.loads((out / "package.json").read_text())
    assert package_json["models"]["packager"]["model_key"] == "glm-flash-ocgo"
    assert package_json["models"]["judge"]["model_key"] == "deepseek-flash-ocgo"
    assert len(package_json["titles"]) == 6


def test_no_llm_writes_only_srt_and_features(sandbox, script, timeline, niche_file):
    production = sandbox / "productions" / "demo"
    production.mkdir(parents=True)
    (production / "03_script.json").write_text(json.dumps(script))
    (production / "07_timeline.json").write_text(json.dumps(timeline))

    result = package.package_production(
        "demo", niche_data=niche_file, no_llm=True
    )
    out = production / "10_package"
    assert (out / "captions.srt").exists()
    assert (out / "niche_features.json").exists()
    assert not (out / "package.json").exists()
    assert result["mode"] == "no-llm"
    assert result["niche"]["rows"] == 8
    assert (sandbox / "productions" / "demo" / "usage.jsonl").exists() is False


def test_cli_no_llm_prints_summary(sandbox, script, timeline, niche_file, capsys):
    production = sandbox / "productions" / "demo"
    production.mkdir(parents=True)
    (production / "03_script.json").write_text(json.dumps(script))
    (production / "07_timeline.json").write_text(json.dumps(timeline))

    from studio import cli

    code = cli.main(["package", "demo", "--niche-data", str(niche_file), "--no-llm"])
    assert code == 0
    printed = capsys.readouterr().out
    assert "srt cues:" in printed
    assert "niche rows:" in printed


def test_cli_unknown_slug_returns_one(sandbox, capsys):
    from studio import cli

    assert cli.main(["package", "ghost", "--no-llm"]) == 1
    assert "no production directory" in capsys.readouterr().err


def test_config_loads_shipped_file():
    config = package.load_config()
    assert config.short_title_max_chars == 50
    assert "insane" in config.banned_phrases
    assert config.weight("banned_hit") == -0.5
    assert config.weight("judge") == 0.45


# --- music credits ------------------------------------------------------------

SMOKING_GUN = {
    "id": "smoking-gun",
    "file": "smoking-gun/smoking_gun.mp3",
    "title": "Smoking Gun",
    "artist": "Kevin MacLeod (incompetech.com)",
    "licence": "CC BY 4.0 (Creative Commons Attribution 4.0 International)",
    "credit_line": (
        '"Smoking Gun" Kevin MacLeod (incompetech.com), licensed under Creative '
        "Commons: By Attribution 4.0 - http://creativecommons.org/licenses/by/4.0/"
    ),
}

SFX_README = """# SFX

## Downloaded ambience (`chameleon-mirror-box`)
- `wind_desert.ogg`: "Windy Ambient Noise" by Some Weirdo, OpenGameArt, **CC0 1.0** (public domain dedication), source <https://opengameart.org/content/windy-ambient-noise>.
"""


def seed_production(
    sandbox,
    monkeypatch,
    *,
    script: dict,
    timeline: dict,
    catalog: list[dict],
    readme: str = SFX_README,
) -> tuple[Path, Path]:
    """A production on disk plus a sandboxed assets/music and render/public/sfx."""
    production = sandbox / "productions" / "demo"
    production.mkdir(parents=True, exist_ok=True)
    (production / "03_script.json").write_text(json.dumps(script))
    (production / "07_timeline.json").write_text(json.dumps(timeline))
    (production / "sources.json").write_text(
        json.dumps([{"id": "S1", "url": "https://example.test/a", "title": "Light in the sea"}])
    )
    music = sandbox / "assets" / "music"
    music.mkdir(parents=True, exist_ok=True)
    (music / "catalog.json").write_text(json.dumps(catalog))
    sfx = sandbox / "render" / "public" / "sfx"
    sfx.mkdir(parents=True, exist_ok=True)
    (sfx / "README.md").write_text(readme)
    monkeypatch.setattr(paths, "ASSETS_DIR", sandbox / "assets")
    monkeypatch.setattr(paths, "RENDER_DIR", sandbox / "render")
    return production, production / "10_package"


def packaged_description(sandbox, monkeypatch, script, timeline, **kwargs) -> str:
    _, out = seed_production(
        sandbox, monkeypatch, script=script, timeline=timeline, **kwargs
    )
    package.package_production(
        "demo", transport=make_transport(canned_draft(), CANNED_TITLES)
    )
    return (out / "description.md").read_text(encoding="utf-8")


def test_cc_by_track_credit_line_lands_after_sources(sandbox, monkeypatch, script, timeline):
    timeline["music_plan"] = {"tracks": {"main": "assets/music/smoking-gun/smoking_gun.mp3"}}
    description = packaged_description(
        sandbox, monkeypatch, script, timeline, catalog=[SMOKING_GUN]
    )
    blocks = description.strip().split("\n\n")
    assert blocks[1].startswith("Sources:")
    assert blocks[2] == f"Credits:\n- {SMOKING_GUN['credit_line']}"
    assert blocks[3].startswith("#")
    assert "creativecommons.org/licenses/by/4.0" in description


def test_cc0_bed_credit_line_comes_from_the_sfx_readme(sandbox, monkeypatch, script, timeline):
    timeline["bed"] = {"src": "sfx/wind_desert.ogg", "volume": 0.08}
    description = packaged_description(sandbox, monkeypatch, script, timeline, catalog=[])
    credits = description.split("Credits:")[1]
    assert '"Windy Ambient Noise"' in credits
    assert "Some Weirdo" in credits
    assert "CC0" in credits


def test_cc_by_track_missing_from_catalog_fails(sandbox, monkeypatch, script, timeline):
    timeline["music_plan"] = {"tracks": {"main": "assets/music/smoking-gun/smoking_gun.mp3"}}
    seed_production(sandbox, monkeypatch, script=script, timeline=timeline, catalog=[])
    with pytest.raises(package.CreditError, match="catalog.json"):
        package.package_production("demo", no_llm=True)


def test_cc_by_entry_without_a_credit_line_fails(sandbox, monkeypatch, script, timeline):
    timeline["music_plan"] = {"tracks": {"main": "assets/music/smoking-gun/smoking_gun.mp3"}}
    uncatalogued = {key: value for key, value in SMOKING_GUN.items() if key != "credit_line"}
    seed_production(
        sandbox, monkeypatch, script=script, timeline=timeline, catalog=[uncatalogued]
    )
    with pytest.raises(package.CreditError, match="no credit_line"):
        package.package_production("demo", no_llm=True)


def test_no_music_means_no_credits_block(sandbox, monkeypatch, script, timeline):
    description = packaged_description(sandbox, monkeypatch, script, timeline, catalog=[])
    assert "Credits:" not in description
    assert description.strip().split("\n\n")[2].startswith("#")


def test_no_llm_writes_the_credits_without_a_model(sandbox, monkeypatch, script, timeline):
    timeline["music_plan"] = {"tracks": {"main": "assets/music/smoking-gun/smoking_gun.mp3"}}
    _, out = seed_production(
        sandbox, monkeypatch, script=script, timeline=timeline, catalog=[SMOKING_GUN]
    )
    result = package.package_production("demo", no_llm=True)
    description = (out / "description.md").read_text(encoding="utf-8")
    assert "Credits:" in description
    assert SMOKING_GUN["credit_line"] in description
    assert result["credits"] == [SMOKING_GUN["credit_line"]]
    assert not (out / "package.json").exists()
    assert not (sandbox / "productions" / "demo" / "usage.jsonl").exists()


def test_no_llm_keeps_an_existing_description_and_only_fixes_credits(
    sandbox, monkeypatch, script, timeline
):
    timeline["music_plan"] = {"tracks": {"main": "assets/music/smoking-gun/smoking_gun.mp3"}}
    _, out = seed_production(
        sandbox, monkeypatch, script=script, timeline=timeline, catalog=[SMOKING_GUN]
    )
    out.mkdir(parents=True, exist_ok=True)
    draft = PackageDraft.model_validate(canned_draft())
    (out / "description.md").write_text(
        package.render_description(draft, [], credits=["old credit line"])
    )

    package.package_production("demo", no_llm=True)

    description = (out / "description.md").read_text(encoding="utf-8")
    assert draft.description in description  # the model text survives
    assert "old credit line" not in description
    assert description.count("Credits:") == 1
    blocks = description.strip().split("\n\n")
    assert blocks[-2].startswith("Credits:")
    assert blocks[-1].startswith("#")


def test_catalog_match_accepts_a_bare_relative_path(sandbox, monkeypatch, script, timeline):
    timeline["music_plan"] = {"tracks": {"main": "smoking-gun/smoking_gun.mp3"}}
    seed_production(
        sandbox, monkeypatch, script=script, timeline=timeline, catalog=[SMOKING_GUN]
    )
    assert package.music_credits(timeline) == [SMOKING_GUN["credit_line"]]


# --- landscape long-form: no #Shorts, chapters --------------------------------

LONG_SCRIPT = {
    "title": "What If You Put a Shark in River Water?",
    "structure": {
        "chapters": [
            {"chapter": "A", "title": "The wall", "lines": "L01, L02"},
            {"chapter": "B", "title": "One sheet", "lines": "L03, L04"},
            {"chapter": "C", "title": "The blood", "lines": "L05, L06"},
        ]
    },
    "lines": [
        {"id": "L01", "text": "Water gets in."},
        {"id": "L02", "text": "The wall is thin and wet."},
        {"id": "L03", "text": "One sheet, no door."},
        {"id": "L04", "text": "The exchange happens across it."},
        {"id": "L05", "text": "The blood carries urea."},
        {"id": "L06", "text": "The shark lowers it."},
    ],
}

LONG_TIMING = {
    "segment_times": {
        "L01": [0.4, 6.0],
        "L02": [6.0, 12.0],
        "L03": [12.0, 20.0],
        "L04": [20.0, 30.0],
        "L05": [30.0, 40.0],
        "L06": [40.0, 50.0],
    }
}


def landscape_draft(**overrides) -> dict:
    payload = canned_draft(
        hashtags=["#sharks", "#rivers", "#biology"],
        tags=[
            "shark", "bull shark", "river", "osmoregulation", "urea",
            "what if", "marine biology", "science", "estuary", "physiology",
        ],
    )
    payload.update(overrides)
    return payload


def test_landscape_hashtags_reject_shorts():
    with pytest.raises(ValueError, match="Shorts"):
        PackageDraft.model_validate(
            landscape_draft(hashtags=["#sharks", "#Shorts", "#biology"]),
            context={"format": "landscape"},
        )


def test_landscape_rejects_shorts_in_tags_or_description():
    with pytest.raises(ValueError, match="Shorts"):
        PackageDraft.model_validate(
            landscape_draft(
                tags=[*landscape_draft()["tags"][:9], "youtube shorts"]
            ),
            context={"format": "landscape"},
        )
    with pytest.raises(ValueError, match="Shorts"):
        PackageDraft.model_validate(
            landscape_draft(
                description="Watch this as a #Shorts.\nThen the rest of the story.",
            ),
            context={"format": "landscape"},
        )


def test_landscape_does_not_add_shorts():
    draft = PackageDraft.model_validate(
        landscape_draft(), context={"format": "landscape"}
    )
    assert all(tag.lower() != "#shorts" for tag in draft.hashtags)


def test_portrait_still_requires_shorts():
    draft = PackageDraft.model_validate(canned_draft())
    assert draft.hashtags.count("#Shorts") == 1
    assert draft.hashtags[:3][2].lower() == "#shorts"


def test_landscape_prompt_talks_long_form_and_forbids_shorts(config):
    messages = package.generation_messages(
        LONG_SCRIPT, {}, None, config, fmt=package.formats.LANDSCAPE, minutes=4.3
    )
    prompt = json.dumps(messages)
    assert "landscape long-form explainer" in prompt
    assert "about 4 minutes" in prompt
    assert "must not appear" in prompt


def test_portrait_prompt_still_asks_for_shorts(config):
    prompt = json.dumps(package.generation_messages(LONG_SCRIPT, {}, None, config))
    assert "vertical YouTube Shorts" in prompt
    assert "one of them must be" in prompt and "#Shorts" in prompt


def test_chapters_start_at_zero_and_ascend():
    chapters = package.build_chapters(LONG_SCRIPT, LONG_TIMING, 50.0)
    assert [chapter["time"] for chapter in chapters] == ["0:00", "0:12", "0:30"]
    assert chapters[0]["start"] == 0.0
    starts = [chapter["start"] for chapter in chapters]
    assert starts == sorted(starts)
    assert chapters[0]["title"] == "The wall"


def test_chapter_under_ten_seconds_fails_the_check():
    timing = {
        "segment_times": {
            "L01": [0.0, 6.0],
            "L02": [6.0, 11.0],
            "L03": [11.0, 12.0],
            "L04": [12.0, 14.0],
            "L05": [15.0, 18.0],
            "L06": [18.0, 50.0],
        }
    }
    with pytest.raises(ValueError, match="under the 10s minimum"):
        package.build_chapters(LONG_SCRIPT, timing, 50.0)


def test_chapters_need_at_least_three():
    one = {"structure": {"chapters": [LONG_SCRIPT["structure"]["chapters"][0]]}}
    with pytest.raises(ValueError, match="at least 3"):
        package.build_chapters(one, LONG_TIMING, 50.0)


def test_chapters_block_sits_between_facts_and_sources():
    draft = PackageDraft.model_validate(canned_draft())
    chapters = package.build_chapters(LONG_SCRIPT, LONG_TIMING, 50.0)
    description = package.render_description(draft, [], chapters=chapters)
    blocks = description.strip().split("\n\n")
    assert blocks[1] == "Chapters:\n0:00 The wall\n0:12 One sheet\n0:30 The blood"
    assert blocks[2].startswith("Sources:")


def test_landscape_package_production_writes_chapters(sandbox, niche_file):
    production = sandbox / "productions" / "long"
    production.mkdir(parents=True)
    (production / "03_script.json").write_text(json.dumps(LONG_SCRIPT))
    (production / "07_timeline.json").write_text(
        json.dumps({"width": 1920, "height": 1080, "durationSeconds": 50.0, "captions": []})
    )
    (production / "06_audio").mkdir()
    (production / "06_audio" / "timing.json").write_text(json.dumps(LONG_TIMING))

    transport = make_transport(landscape_draft(), landscape_draft()["titles"])
    result = package.package_production("long", niche_data=niche_file, transport=transport)

    out = production / "10_package"
    description = (out / "description.md").read_text()
    assert result["format"] == "landscape"
    assert [chapter["time"] for chapter in result["chapters"]] == ["0:00", "0:12", "0:30"]
    assert "#Shorts" not in description
    assert "Chapters:\n0:00 The wall" in description
    assert description.index("Chapters:") < description.index("Sources:")
    package_json = json.loads((out / "package.json").read_text())
    assert len(package_json["chapters"]) == 3


# --- channel identity, film-stage productions, punctuation rule ---------------


def test_channel_identity_comes_from_channel_yaml():
    channel = package.load_channel()
    assert channel.name == "Lever Theory"
    assert channel.handle == "@LeverTheory"
    assert channel.tagline == "Find the hidden lever."


def test_landscape_prompt_names_the_channel(config):
    prompt = json.dumps(
        package.generation_messages(
            LONG_SCRIPT,
            {},
            None,
            config,
            fmt=package.formats.LANDSCAPE,
            minutes=6.6,
        )
    )
    assert "Lever Theory" in prompt
    assert "Find the hidden lever." in prompt
    assert "What If" not in prompt


def test_dashes_are_cleaned_from_every_generated_field():
    payload = canned_draft(
        titles=["Odds — and the lever", "The wall – and the door", *CANNED_TITLES[2:]],
        description="Two dollars — longer odds.\nThe ticket still costs the same.",
        tags=["odds — lottery", *canned_draft()["tags"][:9]],
        pinned_comment="Who pays for the bigger pot — you or the store?",
    )
    draft = PackageDraft.model_validate(payload)
    assert "\u2013" not in json.dumps(draft.model_dump())
    assert "\u2014" not in json.dumps(draft.model_dump())
    assert draft.titles[:2] == ["Odds, and the lever", "The wall, and the door"]
    assert draft.description.startswith("Two dollars, longer odds.")
    assert draft.tags[0] == "odds, lottery"
    assert draft.pinned_comment == "Who pays for the bigger pot, you or the store?"


def test_chapter_title_with_a_dash_is_rejected():
    script = json.loads(json.dumps(LONG_SCRIPT))
    script["structure"]["chapters"][0]["title"] = "The wall — and the door"
    with pytest.raises(ValueError, match="en dash or em dash"):
        package.build_chapters(script, LONG_TIMING, 50.0)


def test_rendered_description_has_no_dashes_in_sources():
    draft = PackageDraft.model_validate(canned_draft())
    description = package.render_description(
        draft,
        [{"publisher": "NOAA", "title": "Light — in the sea", "url": "https://example.test/a"}],
    )
    assert "\u2013" not in description
    assert "\u2014" not in description


FILM_STORYBOARD = {
    "music_plan": {
        "tracks": {
            "main": "assets/music/tuesday-vibraphone/tuesday_vibraphone.mp3",
            "lift": "assets/music/cozy-puzzle-1/cozy_puzzle_1_bpm118.mp3",
            "calm": "assets/music/cozy-puzzle-2/cozy_puzzle_2_bpm90.mp3",
        }
    }
}


def film_catalog() -> list[dict]:
    return [
        {
            "file": f"assets/music/{name}",
            "licence": "CC0 1.0 (public domain dedication)",
            "credit_line": f'Music: "{name}" CC0 (no credit required; given anyway).',
        }
        for name in (
            "tuesday-vibraphone/tuesday_vibraphone.mp3",
            "cozy-puzzle-1/cozy_puzzle_1_bpm118.mp3",
            "cozy-puzzle-2/cozy_puzzle_2_bpm90.mp3",
        )
    ]


def test_film_production_packages_without_a_timeline(sandbox, monkeypatch, niche_file):
    production = sandbox / "productions" / "film"
    (production / "film" / "out").mkdir(parents=True)
    (production / "film" / "brief").mkdir(parents=True)
    script = json.loads(json.dumps(LONG_SCRIPT))
    script["packaging"] = {
        "title": "The Wall",
        "description_footer": "Gambling problem? Call 1-800-GAMBLER (US).",
    }
    (production / "03_script.json").write_text(json.dumps(script))
    (production / "film" / "out" / "film.mp4").write_bytes(b"fake")
    srt = (
        "1\n00:00:00,000 --> 00:00:06,000\nWater gets in.\n\n"
        "2\n00:00:06,000 --> 00:00:12,000\nThe wall is thin and wet.\n"
    )
    (production / "film" / "out" / "captions.srt").write_text(srt)
    (production / "05_storyboard.json").write_text(json.dumps(FILM_STORYBOARD))
    (production / "06_audio").mkdir()
    (production / "06_audio" / "timing.json").write_text(json.dumps(LONG_TIMING))
    (production / "sources.json").write_text(
        json.dumps([{"id": "S1", "url": "https://example.test/a", "title": "The wall"}])
    )
    music = sandbox / "assets" / "music"
    music.mkdir(parents=True)
    (music / "catalog.json").write_text(json.dumps(film_catalog()))
    monkeypatch.setattr(paths, "ASSETS_DIR", sandbox / "assets")
    monkeypatch.setattr(
        package,
        "probe_video",
        lambda path: {"width": 1920, "height": 1080, "duration": 50.0},
    )

    transport = make_transport(landscape_draft(), landscape_draft()["titles"])
    result = package.package_production("film", niche_data=niche_file, transport=transport)

    out = production / "10_package"
    assert result["format"] == "landscape"
    assert (out / "captions.srt").read_text() == srt
    assert [chapter["time"] for chapter in result["chapters"]] == ["0:00", "0:12", "0:30"]
    assert len(result["credits"]) == 3
    description = (out / "description.md").read_text()
    assert "Gambling problem? Call 1-800-GAMBLER (US)." in description
    assert "Chapters:\n0:00 The wall" in description
    assert "#Shorts" not in description


def test_film_brief_alone_is_landscape(sandbox):
    directory = sandbox / "briefonly"
    (directory / "film" / "brief").mkdir(parents=True)
    parts = package.film_stage(directory)
    assert (parts["width"], parts["height"]) == (1920, 1080)


def test_production_without_timeline_or_film_fails(sandbox):
    production = sandbox / "productions" / "empty"
    production.mkdir(parents=True)
    (production / "03_script.json").write_text("{}")
    with pytest.raises(FileNotFoundError, match="no 07_timeline.json"):
        package.package_production("empty", no_llm=True)


def test_script_vs_srt_tolerates_apostrophes():
    script = {"lines": [{"id": "L01", "text": "The operators' pitch was true."}]}
    timeline = {
        "captions": [
            {"text": "The operators' pitch", "start": 0.0, "end": 1.0},
            {"text": "was true.", "start": 1.0, "end": 2.0},
        ]
    }
    assert build_srt_from_script(timeline, script) == []


def test_clean_source_title_strips_nested_aside():
    title = "The Peculiar Scale Economies of Lotto (Cook & Clotfelter, AER 83(3):634-643, 1993)"
    assert clean_source_title(title, "American Economic Association / RePEc") == (
        "The Peculiar Scale Economies of Lotto"
    )

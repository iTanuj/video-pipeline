"""Gate-0 scout checks: schema, templates, titles, budgets, blind read, shortlist.

Every fixture lives under `tmp_path`: the render registry, the cast kits and the
niche-scan report are parameterised, so nothing reads the real workspace.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

from studio import paths, scout

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_scout as cs  # noqa: E402

REPORT = """# YouTube niche scan — 2026-11-21

## Topics by median views

| topic | videos | channels | median | p90 | top-channel share |
|---|---|---|---|---|---|
| black holes / relativity | 3 | 3 | 420k | 1.6M | 31% |
| evolution & animals | 4 | 3 | 221k | 1.1M | 59% |
"""

REGISTRY = """import { HookCloseup } from "./HookCloseup";

export const templates: Record<string, React.FC<any>> = {
  hook_closeup: HookCloseup,
  lens_closeup: LensCloseup,
  through_their_eyes: ThroughTheirEyes,
  eyes_reveal: EyesReveal,
  box_topdown: BoxTopdown,
  gauge_pair: GaugePair,
  diagram_plate: DiagramPlate,
  wide_diver: WideDiver,
  end_card: EndCard,
  fresh_plate: FreshPlate,
};
"""

CATALOG = """# Fixture TEMPLATE & KIT CATALOG

## Templates
| Template | Purpose | Props | Use when | Class |
|---|---|---|---|---|
| `hook_closeup` (was `lens_closeup`) | hook | `title:string[]` | first scene | R (pluggable hero) |
| `through_their_eyes` | audience | `preset:string` | audience scenes | R |
| `eyes_reveal` | the reveal | none | the reveal | R-ish |
| `box_topdown` | box from above | `hue=0` | a box | T |
| `gauge_pair` | two gauges | none | gauges | T |
| `diagram_plate` | flat plate | none | plates | T |
| `wide_diver` | wide shot | none | loneliness | G (fish skin) |
| `end_card` | the button | `stars=1` | the button | G |

## Kit
| Component | Props | Notes | Class |
|---|---|---|---|
| `tokens.ts` | colours | palette | G |
| `palette` system | `kit/palettes` | per topic | R |
"""

EVIDENCE = {
    "kind": "breakout",
    "video_id": "DmOZBdUvXCY",
    "channel": "Curious Facts HQ",
    "views": 302000,
    "multiple": 629,
    "title": "What Happens If You Pour Boiling Water on an Ant Hole?",
}

CLEAN_TEMPLATES = (
    "hook_closeup",
    "through_their_eyes",
    "eyes_reveal",
    "hook_closeup",
    "through_their_eyes",
    "eyes_reveal",
)


def premise(pid, title, *, subject="a chameleon", change="its colour",
            topic="evolution & animals", family="second-person",
            templates=CLEAN_TEMPLATES,
            evidence=None, still="A green chameleon mid-step on a cream lid."):
    return {
        "id": pid,
        "title": title,
        "topic": topic,
        "family": family,
        "evidence": [dict(evidence or EVIDENCE)],
        "subject": subject,
        "change": change,
        "mechanism_claim": "Adult chameleons reorganise pigment and crystal layers to change colour.",
        "scenes": [{"beat": f"beat {i + 1}", "template": t} for i, t in enumerate(templates)],
        "one_still": still,
    }


def document(*premises):
    return {
        "date": "2026-11-24",
        "source_digest": "productions/_scout/2026-11-24/00_digest.md",
        "premises": list(premises),
    }


CLEAN_SUBJECTS = (
    "a chameleon", "a bee", "a wasp", "a termite", "a moth",
    "a butterfly", "a beetle", "a dragonfly", "a cricket", "a spider",
)


def clean_document():
    """Ten premises that pass every deterministic rule."""
    return document(
        *(
            premise(f"clean-{index}", f"What If a {subject.split()[-1].title()} Saw Its Own Shadow",
                    subject=subject)
            for index, subject in enumerate(CLEAN_SUBJECTS, start=1)
        )
    )


def defects():
    """Ten premises: one clean, nine each carrying one named defect."""
    return document(
        premise("chameleon-copy", "What Happens When a Chameleon Meets Its Copy"),
        premise("bee-three", "What If You Lost 3 Bees", subject="a bee"),
        premise("wasp-unknown", "What If a Wasp Saw Its Own Shadow",
                subject="a wasp", templates=("hook_closeup", "mystery_shot", "end_card",
                                             "box_topdown", "diagram_plate", "end_card")),
        premise("termite-dup", "What If a Termite Ate Its Own Tunnel", subject="a termite"),
        premise("moth-topic", "What If a Moth Circled One Lamp Forever",
                subject="a moth", topic="animals & pets"),
        premise("octopus-budget", "What If an Octopus Grew a Second Skin", subject="an octopus",
                templates=("hook_closeup", "NEW:skin_peel", "NEW:arm_count",
                           "NEW:water_line", "diagram_plate", "end_card")),
        premise("butterfly-copy", "What Happens If You Pour Boiling Water on an Ant Hole?",
                subject="a butterfly"),
        premise("beetle-banned", "What If This Beetle Shell Is Insane", subject="a beetle"),
        premise("dragonfly-hedge", "What If You Imagine a Dragonfly", subject="a dragonfly"),
        premise("bee-binomial", "What If Apis ceranae Vanished", subject="a bee"),
    )


@pytest.fixture(autouse=True)
def offline_usage_log(tmp_path, monkeypatch):
    """`llm.complete` must never append to the repo's own usage log."""
    monkeypatch.setattr(paths, "PRODUCTIONS_DIR", tmp_path / "productions")
    monkeypatch.setattr(paths, "ROOT", tmp_path)
    monkeypatch.setattr(cs, "HARVEST_DIR", tmp_path / "no-harvest")
    return tmp_path


@pytest.fixture()
def workspace(tmp_path):
    render = tmp_path / "render"
    (render / "src/templates").mkdir(parents=True)
    (render / "src/templates/index.ts").write_text(REGISTRY, encoding="utf-8")
    catalog = render / "TEMPLATE_CATALOG.md"
    catalog.write_text(CATALOG, encoding="utf-8")
    for name in ("chameleon", "deep-sea"):
        (render / "src/kit/cast" / name).mkdir(parents=True)
    report = tmp_path / "report.md"
    report.write_text(REPORT, encoding="utf-8")
    return {"render": render, "catalog": catalog, "report": report, "tmp": tmp_path}


def check(document, workspace):
    ranked = cs.ranked_topics(workspace["report"])
    return cs.check_document(
        document,
        ranked,
        cs.registry_templates(workspace["render"]),
        cs.cast_dirs(workspace["render"]),
        cs.banned_phrases(),
        classes=cs.template_classes(workspace["catalog"]),
    )


def rows_by_id(rows):
    return {row["id"]: row for row in rows}


def write_scout_dir(tmp_path, document, blind=None):
    scout_dir = tmp_path / "scout"
    scout_dir.mkdir()
    (scout_dir / "00_premises.json").write_text(json.dumps(document), encoding="utf-8")
    if blind is not None:
        (scout_dir / "00_blind.json").write_text(json.dumps(blind), encoding="utf-8")
    return scout_dir


# --- deterministic check ---------------------------------------------------


def test_clean_premise_passes_with_no_new_templates(workspace):
    _, rows = check(clean_document(), workspace)
    assert all(row["ok"] for row in rows)
    assert rows[0]["new_templates"] == []
    assert rows[0]["topic_specific_templates"] == []
    assert rows[0]["refactor_templates"] == []
    assert rows[0]["effective_new_templates"] == 0
    assert rows[0]["flags"] == []
    assert rows[0]["needs_new_cast"] is False


def test_clean_document_exits_zero(workspace, tmp_path):
    scout_dir = write_scout_dir(tmp_path, clean_document())
    code = cs.main([str(scout_dir), "--report", str(workspace["report"]),
                    "--render-dir", str(workspace["render"])])
    assert code == 0
    payload = json.loads((scout_dir / "00_check.json").read_text())
    assert payload["ok"] is True and payload["document_errors"] == []


def test_digit_in_title_fails(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["bee-three"]
    assert not row["ok"]
    assert any("digit" in error for error in row["errors"])


def test_unknown_template_fails(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["wasp-unknown"]
    assert any("mystery_shot" in error for error in row["errors"])


def test_duplicate_id_fails_and_is_named(workspace):
    doc = document(
        premise("chameleon-copy", "What Happens When a Chameleon Meets Its Copy"),
        premise("chameleon-copy", "What If a Bee Counted Its Own Steps", subject="a bee"),
    )
    doc["premises"].extend(
        premise(f"filler-{i}", f"What If a Wasp Waited at Gate {['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight'][i - 2]}",
                subject=f"a wasp {i}")
        for i in range(2, 10)
    )
    _, rows = check(doc, workspace)
    assert any("duplicate id" in error for error in rows[1]["errors"])


def test_bad_topic_fails(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["moth-topic"]
    assert any("not a ranked topic" in error for error in row["errors"])


def test_more_than_two_new_templates_is_a_flag_not_a_failure(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["octopus-budget"]
    assert row["ok"]
    assert row["new_templates"] == ["skin_peel", "arm_count", "water_line"]
    assert row["topic_specific_templates"] == ["diagram_plate"]
    assert row["refactor_templates"] == ["end_card"]
    assert row["effective_new_templates"] == 4  # 3 NEW + 1 class-T template
    assert row["needs_new_cast"] is True  # no `octopus` cast kit
    assert any("4 effective new templates" in flag for flag in row["flags"])
    assert any("new cast kit" in flag for flag in row["flags"])


def test_template_classes_parse_rows_and_aliases(workspace):
    classes = cs.template_classes(workspace["catalog"])
    assert classes["hook_closeup"] == "R"
    assert classes["lens_closeup"] == "R"  # the "was `lens_closeup`" alias shares the row
    assert classes["eyes_reveal"] == "R"  # "R-ish" counts as R
    assert classes["box_topdown"] == "T"
    assert classes["wide_diver"] == "G"
    assert "fresh_plate" not in classes  # registry-only, no catalog row


def test_two_topic_specific_templates_are_two_effective_and_factor_07(workspace):
    doc = document(
        premise(
            "frog-freeze",
            "What Happens When a Frog Freezes Solid",
            templates=("hook_closeup", "box_topdown", "gauge_pair", "through_their_eyes",
                       "eyes_reveal", "box_topdown"),
        )
    )
    _, rows = check(doc, workspace)
    row = rows[0]
    assert row["ok"]
    assert row["new_templates"] == []
    assert row["topic_specific_templates"] == ["box_topdown", "gauge_pair"]
    assert row["effective_new_templates"] == 2
    assert not any("effective new templates" in flag for flag in row["flags"])  # 2 is the budget
    ranked = cs.ranked_topics(workspace["report"])
    breakdown = cs.score_premise(doc["premises"][0], row, {r["topic"]: r for r in ranked})
    assert breakdown["reuse"] == 0.7
    assert breakdown["effective_new_template_count"] == 2


def test_one_new_plus_two_topic_specific_flags_gate_and_factor_04(workspace):
    doc = document(
        premise(
            "frog-freeze",
            "What Happens When a Frog Freezes Solid",
            templates=("NEW:freeze_front", "box_topdown", "gauge_pair", "hook_closeup",
                       "through_their_eyes", "eyes_reveal"),
        )
    )
    _, rows = check(doc, workspace)
    row = rows[0]
    assert row["ok"]  # an over-budget premise is flagged, never rejected
    assert row["effective_new_templates"] == 3
    assert any("3 effective new templates" in flag for flag in row["flags"])
    ranked = cs.ranked_topics(workspace["report"])
    breakdown = cs.score_premise(doc["premises"][0], row, {r["topic"]: r for r in ranked})
    assert breakdown["reuse"] == 0.4


def test_class_g_only_warns_and_is_never_counted(workspace):
    doc = document(
        premise(
            "frog-freeze",
            "What Happens When a Frog Freezes Solid",
            templates=("wide_diver", "end_card", "hook_closeup", "through_their_eyes",
                       "eyes_reveal", "hook_closeup"),
        )
    )
    _, rows = check(doc, workspace)
    row = rows[0]
    assert row["ok"]
    assert row["refactor_templates"] == ["wide_diver", "end_card"]
    assert row["effective_new_templates"] == 0
    assert any("needs refactor: wide_diver, end_card" in warning for warning in row["warnings"])
    assert row["flags"] == []


def test_alias_name_takes_the_class_of_its_catalog_row(workspace):
    doc = document(
        premise(
            "frog-freeze",
            "What Happens When a Frog Freezes Solid",
            templates=("lens_closeup", "through_their_eyes", "eyes_reveal", "hook_closeup",
                       "through_their_eyes", "eyes_reveal"),
        )
    )
    _, rows = check(doc, workspace)
    row = rows[0]
    assert row["ok"]
    assert row["topic_specific_templates"] == []
    assert row["effective_new_templates"] == 0
    assert row["warnings"] == []


def test_unclassified_registry_template_counts_as_t_with_a_warning(workspace):
    doc = document(
        premise(
            "frog-freeze",
            "What Happens When a Frog Freezes Solid",
            templates=("fresh_plate", "hook_closeup", "through_their_eyes", "eyes_reveal",
                       "hook_closeup", "through_their_eyes"),
        )
    )
    _, rows = check(doc, workspace)
    row = rows[0]
    assert row["ok"]
    assert row["topic_specific_templates"] == ["fresh_plate"]
    assert row["effective_new_templates"] == 1
    assert any("unclassified template" in warning for warning in row["warnings"])


def test_new_cast_alone_is_not_a_flag(workspace):
    _, rows = check(document(premise("bee-one", "What If a Bee Lost Its Wings",
                                     subject="a bee")), workspace)
    assert rows[0]["needs_new_cast"] is True and rows[0]["flags"] == []


def test_copied_evidence_title_fails(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["butterfly-copy"]
    assert any("copies an evidence title" in error for error in row["errors"])


def test_banned_phrase_and_hedge_fail(workspace):
    _, rows = check(defects(), workspace)
    banned = rows_by_id(rows)["beetle-banned"]
    hedge = rows_by_id(rows)["dragonfly-hedge"]
    assert any("insane" in error for error in banned["errors"])
    assert any("imagine" in error for error in hedge["errors"])


def test_title_warnings_binomial_and_missing_prefix(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["bee-binomial"]
    assert any("binomial" in warning for warning in row["warnings"])


def test_title_prefix_and_length_warnings(workspace):
    errors, warnings = cs.check_title("A Chameleon Copies Itself Completely", [], [])
    assert errors == []
    assert any("does not open" in warning for warning in warnings)
    too_long = "What Happens When a Chameleon Copies Each Step of Its Own Long Walk Home"
    errors, _ = cs.check_title(too_long, [], [])
    assert any("max 60" in error for error in errors)


def test_duplicate_subject_fails(workspace):
    _, rows = check(defects(), workspace)
    row = rows_by_id(rows)["bee-binomial"]
    assert any("already used by premise" in error for error in row["errors"])


def test_schema_rejects_a_non_kebab_id_and_an_extra_field(workspace):
    bad = premise("Chameleon Copy", "What If a Chameleon Met Itself")
    bad["extra"] = "surprise"
    _, rows = check(document(bad), workspace)
    messages = " ".join(rows[0]["errors"]).lower()
    assert "does not match" in messages and "additional properties" in messages


def test_needs_new_cast_matches_cast_dir_words():
    casts = ["chameleon", "deep-sea"]
    assert cs.needs_new_cast("a chameleon", casts) is False
    assert cs.needs_new_cast("a deep sea anglerfish", casts) is False
    assert cs.needs_new_cast("a tropical fish", casts) is True
    assert cs.needs_new_cast("a chameleon", []) is True


def test_schema_requires_a_family(workspace):
    doc = clean_document()
    del doc["premises"][0]["family"]
    _, rows = check(doc, workspace)
    assert "'family' is a required property" in " ".join(rows[0]["errors"])


def test_viewer_subjects_need_no_new_cast():
    casts = ["chameleon", "deep-sea"]
    for subject in (
        "you at the moment it starts",
        "the viewer",
        "a person",
        "a human",
        "people",
        "everyone",
    ):
        assert cs.needs_new_cast(subject, casts) is False
    assert cs.needs_new_cast("a tropical fish", casts) is True


def test_other_family_warns_but_does_not_fail(workspace):
    ranked = cs.ranked_topics(workspace["report"])
    row = cs.check_premise(
        premise(
            "chameleon-other",
            "What Happens When a Chameleon Meets Its Copy",
            family="other",
        ),
        cs.registry_templates(workspace["render"]),
        cs.cast_dirs(workspace["render"]),
        {item["topic"] for item in ranked},
        cs.banned_phrases(),
        classes=cs.template_classes(workspace["catalog"]),
    )
    assert row["ok"] is True
    assert any("family is 'other'" in warning for warning in row["warnings"])
    assert not any("family" in error for error in row["errors"])


def test_title_copies_pattern_from_an_evidence_title():
    evidence = "What Happens If You Spray Vinegar on an Ant Colony?"
    assert evidence.startswith(cs.TITLE_PREFIXES)


# --- blind reviewer --------------------------------------------------------


def blind_premises():
    return [
        premise("chameleon-copy", "What Happens When a Chameleon Meets Its Copy",
                still="CHAMELEON-STILL: a chameleon on a mirror lid"),
        premise("octopus-skin", "What If an Octopus Changed Colour Twice",
                subject="an octopus", change="its skin",
                still="OCTOPUS-STILL: an octopus over a white rock"),
        premise("bee-wings", "What If a Bee Lost Its Wings",
                subject="a bee", change="its wings",
                still="BEE-STILL: a bee on a leaf"),
    ]


def fake_transport(replies):
    """A transport keyed by a distinct marker in the prompt (opencode and openai shapes)."""

    def transport(spec, payload):
        prompt = payload.get("prompt") or json.dumps(payload.get("messages"))
        for marker, reply in replies.items():
            if marker in prompt:
                return reply, {"total_tokens": 5}
        raise AssertionError(f"unexpected prompt: {prompt[:200]}")

    return transport


def test_blind_marks_correct_wrong_and_garbled(workspace):
    premises = blind_premises()
    _, checked = check(document(*premises), workspace)
    replies = {
        "CHAMELEON-STILL": 'Here you go: ```json\n{"subject": "a chameleon", "change": "its colour", '
                          '"what_happens": "It turns pale against the lid."}\n```',
        "OCTOPUS-STILL": '{"subject": "a rock", "change": "nothing", "what_happens": "It sits still."}',
        "BEE-STILL": "I cannot see this clearly.",
    }
    blind = cs.run_blind(premises, checked, transport=fake_transport(replies))
    rows = {row["id"]: row for row in blind["premises"]}

    assert rows["chameleon-copy"]["passed"] is True
    assert rows["chameleon-copy"]["answer"]["subject"] == "a chameleon"
    assert rows["chameleon-copy"]["matched_change"] == ["colou"]

    assert rows["octopus-skin"]["passed"] is False
    assert rows["octopus-skin"]["answer"]["subject"] == "a rock"

    assert rows["bee-wings"]["passed"] is False
    assert rows["bee-wings"]["answer"] is None
    assert rows["bee-wings"]["raw"] == "I cannot see this clearly."


def test_blind_skips_premises_that_failed_the_deterministic_check(workspace):
    good = premise("chameleon-copy", "What Happens When a Chameleon Meets Its Copy",
                   still="CHAMELEON-STILL")
    broken = premise("bee-three", "What If You Lost 3 Bees", subject="a bee", still="BEE-STILL")
    _, checked = check(document(good, broken), workspace)
    calls = []

    def transport(spec, payload):
        calls.append(payload.get("prompt"))
        return '{"subject": "a chameleon", "change": "its colour", "what_happens": "It copies."}', {}

    cs.run_blind([good, broken], checked, transport=transport)
    assert len(calls) == 1 and "CHAMELEON-STILL" in calls[0]


def test_blind_never_sees_the_title_subject_or_template_names(workspace):
    premises = blind_premises()[:1]
    _, checked = check(document(*premises), workspace)
    seen = {}

    def transport(spec, payload):
        seen["prompt"] = payload.get("prompt", "")
        return '{"subject": "a chameleon", "change": "its colour", "what_happens": "x"}', {}

    cs.run_blind(premises, checked, transport=transport)
    prompt = seen["prompt"]
    assert "What Happens When" not in prompt  # no title
    assert "hook_closeup" not in prompt and "box_topdown" not in prompt  # no template names
    assert "mechanism" not in prompt.lower()


def test_lexical_pass_needs_one_subject_word_and_one_change_prefix():
    ok = cs.lexical_pass("The chameleon starts changing colours.", "a chameleon", "its colour")
    assert ok["pass"] and ok["matched_subject"] == ["chameleon"]
    assert ok["matched_change"] == ["colou"]

    no_change = cs.lexical_pass("The chameleon sits still.", "a chameleon", "its colour")
    assert not no_change["pass"]

    # a 3-letter subject counts now, but a premise still needs a change hit too
    short = cs.lexical_pass("A bee.", "a bee", "its wings")
    assert short["matched_subject"] == ["bee"] and not short["pass"]


def test_lexical_pass_matches_short_nouns_and_compounds_but_not_another_subject():
    owl = cs.lexical_pass(
        "An owl locating sound in the dark. The owl's head turns and snaps to the bearing.",
        "an owl",
        "where its head snaps",
    )
    assert owl["pass"] and owl["matched_subject"] == ["owl"]

    fly = cs.lexical_pass(
        "A fly on the rim of a cup, seen close up with its faceted eye, while a hand swings down.",
        "a housefly",
        "your hand stuttering into stills",
    )
    assert fly["pass"] and fly["matched_subject"] == ["housefly"]
    assert fly["matched_change"] == ["hand"]  # the change words really are named

    rat = cs.lexical_pass(
        "A kangaroo rat sniffs a dish of water in the dark.",
        "a kangaroo rat",
        "water beading inside its nose",
    )
    assert rat["pass"] and rat["matched_subject"] == ["kangaroo", "rat"]

    hawk = cs.lexical_pass(  # the same change, a different animal: still a fail
        "A hawk circling in the dark, its head turning.",
        "an owl",
        "where its head snaps",
    )
    assert hawk["matched_subject"] == [] and not hawk["pass"]

    stopwords = cs.lexical_pass("The and its", "the owl", "where its head snaps")
    assert stopwords["matched_subject"] == [] and stopwords["matched_change"] == []
    assert not stopwords["pass"]


def test_parse_answer_finds_the_first_object_and_gives_up_on_none():
    assert cs.parse_answer('noise {"subject": "a bee"} tail')["subject"] == "a bee"
    assert cs.parse_answer("no json here") is None
    assert cs.parse_answer('```json\n{"subject": broken}\n```') is None


# --- scoring and shortlist -------------------------------------------------


def test_reuse_tiers():
    assert [cs.reuse_factor(n) for n in (0, 1, 2, 3, 6)] == [1.0, 1.0, 0.7, 0.4, 0.4]


def test_score_is_median_times_winnability_times_reuse(workspace):
    ranked = cs.ranked_topics(workspace["report"])
    by_topic = {row["topic"]: row for row in ranked}
    premise_row = premise("chameleon-copy", "What Happens When a Chameleon Meets Its Copy")
    two_new = {"new_templates": ["a", "b"]}
    breakdown = cs.score_premise(premise_row, two_new, by_topic)
    topic = by_topic["evolution & animals"]
    assert breakdown["median_views"] == topic["median_views"] == 221000
    assert breakdown["reuse"] == 0.7
    assert breakdown["score"] == pytest.approx(221000 * topic["winnability"] * 0.7)


def test_family_factor_multiplies_the_score(workspace):
    ranked = cs.ranked_topics(workspace["report"])
    by_topic = {row["topic"]: row for row in ranked}
    premise_row = premise("chameleon-copy", "What If You Woke Up in a Cave")
    premise_row["family"] = "do-x-to-thing"
    breakdown = cs.score_premise(
        premise_row, {"new_templates": []}, by_topic, {"do-x-to-thing": 2}
    )
    topic = by_topic["evolution & animals"]
    assert breakdown["family"] == "do-x-to-thing"
    assert breakdown["family_factor"] == pytest.approx(1.5)
    assert breakdown["score"] == pytest.approx(
        221000 * topic["winnability"] * 1.0 * 1.5
    )


def test_family_factor_ignores_other_and_caps_at_four():
    assert cs.family_factor("other", {"other": 5}) == 1.0
    assert cs.family_factor("do-x-to-thing", None) == 1.0
    assert cs.family_factor("do-x-to-thing", {}) == 1.0
    assert cs.family_factor("do-x-to-thing", {"do-x-to-thing": 1}) == pytest.approx(1.25)
    assert cs.family_factor("do-x-to-thing", {"do-x-to-thing": 9}) == pytest.approx(2.0)


def test_shortlist_refuses_without_the_blind_file(workspace, tmp_path):
    scout_dir = write_scout_dir(tmp_path, defects())
    code = cs.main([str(scout_dir), "--shortlist", "--report", str(workspace["report"]),
                    "--render-dir", str(workspace["render"])])
    assert code == 1
    assert not (scout_dir / "shortlist.md").exists()


def test_cli_writes_check_json_and_fails_the_defective_document(workspace, tmp_path):
    scout_dir = write_scout_dir(tmp_path, defects())
    code = cs.main([str(scout_dir), "--report", str(workspace["report"]),
                    "--render-dir", str(workspace["render"])])
    assert code == 1
    payload = json.loads((scout_dir / "00_check.json").read_text())
    assert payload["ok"] is False
    assert len(payload["premises"]) == 10
    assert payload["source_report"].endswith("report.md")


def test_shortlist_top_three_from_a_clean_document(workspace, tmp_path):
    doc = clean_document()
    blind = {
        "premises": [
            {
                "id": row["id"],
                "answer": {"subject": "a creature", "change": "its look", "what_happens": "It changes."},
                "raw": "",
                "passed": True,
                "matched_subject": ["creature"],
                "matched_change": ["looks"],
            }
            for row in doc["premises"][:4]
        ]
    }
    scout_dir = write_scout_dir(tmp_path, doc, blind=blind)
    code = cs.main([str(scout_dir), "--shortlist", "--report", str(workspace["report"]),
                    "--render-dir", str(workspace["render"])])
    assert code == 0
    text = (scout_dir / "shortlist.md").read_text()
    assert len(re.findall(r"^## \d\.", text, re.M)) == 3  # the top three, never more
    assert "Only" not in text.split("## Rejected")[0]
    assert "## Eligible, below the cut" in text and "`clean-4`" in text


def test_shortlist_file_contents(workspace, tmp_path):
    clean = premise("chameleon-copy", "What Happens When a Chameleon Meets Its Copy")
    budget = premise("octopus-budget", "What If an Octopus Grew a Second Skin",
                     subject="an octopus", change="its skin",
                     templates=("hook_closeup", "NEW:skin_peel", "NEW:arm_count",
                                "NEW:water_line", "diagram_plate", "end_card"))
    rejected = premise("bee-three", "What If You Lost 3 Bees", subject="a bee")
    doc = document(clean, budget, rejected)
    doc["premises"].extend(
        premise(f"filler-{i}", f"What If a Wasp Waited at Gate {['one', 'two', 'three', 'four', 'five', 'six', 'seven'][i - 3]}",
                subject=f"a wasp {i}")
        for i in range(3, 10)
    )
    blind = {"premises": [
        {"id": "chameleon-copy", "answer": {"subject": "a chameleon", "change": "its colour",
                                            "what_happens": "It copies itself on the lid."},
         "raw": "", "passed": True, "matched_subject": ["chameleon"], "matched_change": ["colou"]},
        {"id": "octopus-budget", "answer": {"subject": "an octopus", "change": "its skin",
                                            "what_happens": "A second skin grows."},
         "raw": "", "passed": True, "matched_subject": ["octopus"], "matched_change": ["skin"]},
    ]}
    scout_dir = write_scout_dir(tmp_path, doc, blind=blind)
    code = cs.main([str(scout_dir), "--shortlist", "--report", str(workspace["report"]),
                    "--render-dir", str(workspace["render"])])
    assert code == 1  # `bee-three` failed the deterministic check, so the run is not clean

    text = (scout_dir / "shortlist.md").read_text()
    assert "## 1. What Happens When a Chameleon Meets Its Copy  (`chameleon-copy`)" in text
    assert "221k median views" in text
    assert "x 1.0 reuse" in text
    assert "Curious Facts HQ" in text and "629x subs" in text and "`DmOZBdUvXCY`" in text
    assert "`NEW:skin_peel`" in text
    assert "- New templates: 3 (`NEW:skin_peel`, `NEW:arm_count`, `NEW:water_line`)" in text
    assert "- Topic-specific templates: 1 (`diagram_plate`)" in text
    assert "- Refactor templates: 1 (`end_card`)" in text
    assert "- Effective new templates: 4" in text
    assert "4 effective new templates (3 NEW + 1 topic-specific" in text  # the flag
    assert "Blind answer: subject 'a chameleon'" in text
    assert "Only 2 premise(s)" in text
    assert "`bee-three`" in text  # rejected premises are listed with a reason
    # the clean premise outranks the 3-NEW one
    assert text.index("chameleon-copy") < text.index("octopus-budget")
    assert text.rstrip().endswith(
        "Gate 0: pick one premise (reply with its id). "
        "No premise enters stage 1 without a passing scout check."
    )

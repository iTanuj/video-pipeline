"""Stage-prompt evals, OFFLINE: a fake transport stands in for every model call.

The fake returns a prepared generator output for the generator and prepared grader
answers for the grader; no network, no API key, and the repo's usage log is redirected
to `tmp_path` by patching `studio.paths`.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

from studio import paths

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import run_stage_evals as ev  # noqa: E402

SCORE_KEYS = (
    "curiosity",
    "originality",
    "story_potential",
    "visual_potential",
    "emotional_engagement",
    "feasibility",
)

EVIDENCE = {
    "kind": "breakout",
    "video_id": "4gbXPSrve2k",
    "channel": "AreYouInterested",
    "views": 473000,
    "multiple": 657,
    "title": "What Happens If You Spray Vinegar on an Ant Colony?",
}

SUBJECTS = (
    "a chameleon",
    "a bee",
    "a wasp",
    "a termite",
    "a moth",
    "a butterfly",
    "a beetle",
    "a dragonfly",
    "a cricket",
    "a spider",
)


@pytest.fixture(autouse=True)
def offline_usage_log(tmp_path, monkeypatch):
    """`llm.complete` must append to a temp usage log, never the repo's."""
    monkeypatch.setattr(paths, "ROOT", tmp_path)
    monkeypatch.setattr(paths, "PRODUCTIONS_DIR", tmp_path / "productions")
    return tmp_path


# --- fixtures held as data ----------------------------------------------------
def stage0_document() -> dict:
    """Ten premises that pass every deterministic scout rule against the real repo."""
    premises = []
    for index, subject in enumerate(SUBJECTS, start=1):
        noun = subject.split()[-1].title()
        premises.append(
            {
                "id": f"eval-{index}",
                "title": f"What If a {noun} Saw Its Own Shadow",
                "topic": "evolution & animals",
                "family": "second-person",
                "evidence": [dict(EVIDENCE)],
                "subject": subject,
                "change": "its own outline",
                "mechanism_claim": (
                    f"A {noun.lower()} reads a moving outline as another animal."
                ),
                "scenes": [
                    {"beat": f"beat {position}", "template": template}
                    for position, template in enumerate(
                        (
                            "hook_closeup",
                            "creature_view",
                            "through_their_eyes",
                            "eyes_reveal",
                            "hook_closeup",
                            "creature_view",
                        ),
                        start=1,
                    )
                ],
                "one_still": f"A {noun.lower()} waits on a cream lid, one eye toward the lens.",
            }
        )
    return {
        "date": "2026-11-24",
        "source_digest": "productions/_scout/2026-11-24/00_digest.md",
        "premises": premises,
    }


def stage2_document() -> dict:
    concepts = []
    for index, (cid, signature) in enumerate(
        (
            ("borrowed-eyes", "Four eyes lit from inside a dark tube."),
            ("review-cards", "A card stack floating over a still frame."),
            ("descent", "A ladder into a black column of water."),
        ),
        start=1,
    ):
        scores = {
            key: {"score": 7, "why": f"Solid {key} for this framing device."}
            for key in SCORE_KEYS
        }
        concepts.append(
            {
                "id": cid,
                "title": f"Concept {index}: The Chameleon and the Mirror",
                "hook_line": "What colour are mirrors?",
                "premise": (
                    "A chameleon is sealed in a mirror box. Its colour rises from "
                    "green to red while the walls copy every step."
                ),
                "story_arc": [f"beat {beat}" for beat in range(1, 6)],
                "ending_payoff": "The box fills with copies of his red.",
                "character": "The keeper watches through the lid.",
                "signature_visual": signature,
                "visual_world": "Graphite room, one warm animal.",
                "feasibility_notes": "One interpolated colour ramp, no new engine.",
                "scores": scores,
                "total": sum(entry["score"] for entry in scores.values()),
            }
        )
    return {
        "concepts": concepts,
        "recommended": concepts[0]["id"],
        "why": "Borrowed eyes keeps the colour ramp on screen in every beat.",
    }


def stage3_document() -> dict:
    """The full script that `check_script.py` accepts on the frozen research."""
    rows = [
        ("A chameleon.", "POV", "A chameleon on a mirrored floor.", ["C31"], "A1", "green"),
        ("The walls run edge to edge, with no seam to rest on.", "POV",
         "Walls of mirror meeting at a hard edge.", ["C1"], "A1", "green"),
        ("He reads the nearest wall as a rival.", "REVERSE:the copy",
         "A reflected chameleon filling the frame.", ["C31"], "A1", "green"),
        ("His skin floods green against the glass.", "POV",
         "The flank going from pale to deep green.", ["C31"], "A2", "green"),
        ("No silver comes back from the surface.", "POV",
         "A flat pane with the animal's own hue on it.", ["C21"], "A2", "green"),
        ("The mirror hands him his own green instead.", "POV",
         "The reflected flank matching the live flank.", ["C21"], "A2", "green"),
        ("His skin warms to yellow.", "POV",
         "Skin patches shifting toward yellow.", ["C28"], "B1", "yellow"),
        ("A yellow copy blooms on the wall beside him.", "REVERSE:the copy",
         "A yellow shape spreading across the pane.", ["C21"], "B1", "yellow"),
        ("He brightens toward orange, then deeper.", "POV",
         "The flank stepping orange, then darker.", ["C28"], "B1", "orange"),
        ("The copy brightens with him, on the same beat.", "REVERSE:the copy",
         "Two flanks brightening in step.", ["C21"], "B2", "orange"),
        ("He pushes the display to red.", "POV",
         "The flank going signal red.", ["C44"], "B2", "red"),
        ("A red rival answers from the far wall.", "REVERSE:the copy",
         "A red copy level with the live animal.", ["C21"], "B2", "red"),
        ("It holds its ground and offers no rank.", "REVERSE:the copy",
         "The copy holding its position.", ["C21"], "B2", "red"),
        ("The box fills with his red, repeated.", "POV",
         "Red walls in every direction.", ["C9"], "C1", "red"),
        ("Further back, another copy, a shade weaker.", "POV",
         "Receding copies, each dimmer.", ["C9"], "C1", "red"),
        ("The contest stays open.", "POV",
         "Two red shapes facing across glass.", ["C21"], "C1", "red"),
        ("He keeps brightening against a rival that mirrors each step.", "POV",
         "The flank brightening again.", ["C44"], "C2", "red"),
        ("The box is his red, wall after wall.", "POV",
         "Red planes stacked to the edge of frame.", ["C9"], "C2", "red"),
    ]
    lines = [
        {
            "id": f"L{index:02d}",
            "text": text,
            "shot": shot,
            "visual_intent": intent,
            "claim_ids": claims,
            "block": block,
            "state": {"color": color},
        }
        for index, (text, shot, intent, claims, block, color) in enumerate(rows, start=1)
    ]
    return {
        "title": "What Happens If You Put a Chameleon Inside a Mirror Box?",
        "target_seconds": 55,
        "word_count": sum(len(line["text"].split()) for line in lines),
        "voice": {"provider": "kokoro", "voice": "af_heart"},
        "subject": "chameleon",
        "lines": lines,
        "self_check": {
            "weak_claims": ["C31 rests on comparative work, not one measurement."],
            "absolutes": [],
            "added_beats": [],
            "whole_script": {"continuity": "L18 names the last state, red."},
        },
    }


GOOD_OUTPUTS = {
    "stage0": stage0_document,
    "stage2": stage2_document,
    "stage3": stage3_document,
}

GOOD_QUOTES = {
    "stage0": {
        "SC0-6": "A chameleon waits on a cream lid, one eye toward the lens.",
        "SC0-7": "reads a moving outline as another animal",
    },
    "stage2": {"SC2-6": "Four eyes lit from inside a dark tube."},
    "stage3": {
        "SC3-4": "The box is his red, wall after wall.",
        "SC3-5": "The contest stays open.",
    },
}


# --- fake transport -----------------------------------------------------------
def fake_transport(generator_text: str, grader_answers):
    """Return (text, usage) per call; the grader prompt is told apart by its header."""
    if isinstance(grader_answers, dict):
        answers = [
            {"id": key, "pass": True, "quote": value}
            for key, value in grader_answers.items()
        ]
    else:
        answers = grader_answers or []
    grader_text = json.dumps(answers)

    def transport(spec, payload):
        prompt = payload.get("prompt") or json.dumps(payload.get("messages"))
        if "# Assertions to judge" in prompt:
            return grader_text, {"total_tokens": 7}
        return generator_text, {"total_tokens": 11, "prompt_tokens": 9}

    return transport


def wrapped(document: dict) -> str:
    """A generator answer with a code fence and prose around it (lenient parsing)."""
    body = json.dumps(document, indent=2)
    return f"Here is the file.\n```json\n{body}\n```\nThat is all."


def by_id(payload: dict) -> dict:
    return {item["id"]: item for item in payload["assertions"]}


def run_stage(stage: str, document: dict, *, grader=None, tmp_path=None, **kwargs) -> dict:
    transport = fake_transport(
        wrapped(document), GOOD_QUOTES[stage] if grader is None else grader
    )
    return ev.evaluate(
        stage,
        transport=transport,
        out_dir=(tmp_path or Path("/tmp")) / "results",
        **kwargs,
    )


# --- deterministic pass -------------------------------------------------------
@pytest.mark.parametrize("stage", ["stage0", "stage2", "stage3"])
def test_good_output_passes_every_deterministic_assertion(stage, tmp_path):
    payload = run_stage(stage, GOOD_OUTPUTS[stage](), tmp_path=tmp_path)
    deterministic = [item for item in payload["assertions"] if item["kind"] == "D"]
    assert deterministic and all(item["pass"] for item in deterministic)
    assert payload["deterministic_all_pass"] is True
    assert payload["generation_error"] is None
    assert payload["grader_same_model"] is False


def test_stage0_duplicate_subject_fails_sc0_2(tmp_path):
    document = stage0_document()
    document["premises"][1]["subject"] = "a chameleon"
    payload = run_stage("stage0", document, tmp_path=tmp_path)
    verdict = by_id(payload)["SC0-2"]
    assert verdict["pass"] is False
    assert "already used by premise" in verdict["evidence"]
    assert payload["deterministic_all_pass"] is False


def test_stage0_digit_in_title_fails_sc0_4(tmp_path):
    document = stage0_document()
    document["premises"][0]["title"] = "What If 3 Chameleons Shared One Mirror"
    verdict = by_id(run_stage("stage0", document, tmp_path=tmp_path))["SC0-4"]
    assert verdict["pass"] is False
    assert "digit" in verdict["evidence"]


def test_stage2_totals_not_equal_fails_sc2_3(tmp_path):
    document = stage2_document()
    document["concepts"][1]["total"] -= 1
    verdict = by_id(run_stage("stage2", document, tmp_path=tmp_path))["SC2-3"]
    assert verdict["pass"] is False
    assert "!=" in verdict["evidence"]


def test_stage3_hook_of_five_words_fails_sc3_2(tmp_path):
    document = stage3_document()
    document["lines"][0]["text"] = "A chameleon steps inside now."
    payload = run_stage("stage3", document, tmp_path=tmp_path)
    verdict = by_id(payload)["SC3-2"]
    assert verdict["pass"] is False
    assert "5 words" in verdict["evidence"]


# --- parsing and grader honesty -----------------------------------------------
def test_lenient_json_parsing_tolerates_fences_and_prose():
    body = '{"premises": [{"id": "a-1"}], "note": "brace } inside a string"}'
    assert ev.parse_json_object(f"prose before\n```json\n{body}\n```\nprose after") == {
        "premises": [{"id": "a-1"}],
        "note": "brace } inside a string",
    }
    assert ev.parse_json_object("no json at all") is None
    assert ev.parse_json_array('answer: [{"id": "SC0-1", "pass": true}] done')[0][
        "id"
    ] == "SC0-1"


def test_fabricated_quote_is_recorded_fail_unquoted(tmp_path):
    quote = "A sentence that the model never wrote."
    payload = run_stage(
        "stage3",
        stage3_document(),
        grader=[{"id": "SC3-4", "pass": True, "quote": quote}],
        tmp_path=tmp_path,
    )
    verdict = by_id(payload)["SC3-4"]
    assert verdict["pass"] is False
    assert verdict["verdict"] == "FAIL: unquoted"
    assert verdict["quote"] == quote


def test_missing_quote_also_fails_unquoted(tmp_path):
    payload = run_stage(
        "stage3",
        stage3_document(),
        grader=[{"id": "SC3-5", "pass": True, "quote": ""}],
        tmp_path=tmp_path,
    )
    assert by_id(payload)["SC3-5"]["verdict"] == "FAIL: unquoted"


def test_same_model_grader_sets_the_flag(tmp_path, capsys):
    document = stage0_document()
    transport = fake_transport(wrapped(document), GOOD_QUOTES["stage0"])
    payload = ev.evaluate(
        "stage0",
        generator_role="fact_checker",
        grader_role="fact_checker",
        transport=transport,
        out_dir=tmp_path / "results",
    )
    assert payload["grader_same_model"] is True
    assert "not independent" in capsys.readouterr().err


# --- results file and frozen fixtures ------------------------------------------
def test_results_file_schema(tmp_path):
    payload = run_stage("stage0", stage0_document(), tmp_path=tmp_path)
    path = Path(payload["results_path"])
    assert path.is_file()
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    for key in (
        "stage",
        "utc_date",
        "stage_file",
        "scenario",
        "output_name",
        "generator",
        "grader",
        "grader_same_model",
        "output_raw",
        "output_json",
        "assertions",
        "counts",
        "deterministic_all_pass",
        "summary",
    ):
        assert key in on_disk
    assert on_disk["counts"]["D"] == {"pass": 5, "total": 5}
    assert on_disk["counts"]["J"] == {"pass": 2, "total": 2}
    assert all(
        set(item) == {"id", "kind", "statement", "pass", "verdict", "evidence", "quote"}
        for item in on_disk["assertions"]
    )
    assert on_disk["generator"]["model_key"] == "deepseek-flash-ocgo"
    assert on_disk["grader"]["model_key"] == "glm-flash-ocgo"


def test_frozen_fixtures_match_their_recorded_hashes():
    for stage in ev.STAGES:
        scenario = ev.load_scenario(stage)
        for rel in scenario["inputs"]:
            assert rel.startswith("harness/evals/scenarios/fixtures/")
            path = ROOT / rel
            assert path.is_file() and not path.is_symlink()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            assert digest == scenario["fixture_sha256"][rel]

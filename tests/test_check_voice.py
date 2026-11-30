"""Listener read of a script: quote verification, the FAIL rules, the panel.

Every model call goes through `studio.llm.complete` with an injected transport,
so the tests exercise the real router (role -> model) with no network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_voice as cv  # noqa: E402

from studio import llm  # noqa: E402

TEXTS = [
    "One number.",
    "The government's economists put the cost at about seventy dollars a month.",
    "Four percent of rent, in the buildings that used it.",
    "How one model reading rivals' leases reached your renewal letter.",
    "It saw what your neighbor really pays after discounts.",
    "The model had a floor, too, and it never went below the lowest rival lease.",
    "So your lease and your neighbor's end up in the same archive, side by side.",
    "That July, the lottery's president put it plainly.",
    "After a win on November fourth, nineteen drawings in a row went by empty.",
    "Same two dollars. Longer odds. A sign built to grow.",
]

SCRIPT = {
    "title": "A title",
    "voice": {"provider": "kokoro", "voice": "af_heart"},
    "packaging": {"title": "A title", "thumbnail_text": "ONE NUMBER", "promise": "the cost of a number"},
    "subject": "rent",
    "lines": [{"id": f"L{index:02d}", "text": text} for index, text in enumerate(TEXTS, start=1)],
}
LINES = cv.script_lines(SCRIPT)


@pytest.fixture(autouse=True)
def no_usage_log(monkeypatch):
    """`production` names a real repo folder; keep the usage log out of the tests."""
    monkeypatch.setattr(llm, "_append_log", lambda entry, production: None)


def transport(replies: list[str], seen: list | None = None):
    """Serve canned replies in order (the last one repeats)."""
    queue = list(replies)

    def _transport(spec, payload):
        if seen is not None:
            seen.append(spec)
        return (queue.pop(0) if len(queue) > 1 else queue[0]), {}

    return _transport


def answer(**overrides) -> dict:
    base = {
        "protagonist": "a renter holding a renewal letter",
        "stop_listening": None,
        "robotic": [
            {"line": "L06", "quote": "The model had a floor, too", "why": "one idea, two clauses"}
        ],
        "strongest": [{"line": "L01", "quote": "One number.", "why": "short and concrete"}],
        "verdict": "PASS",
        "summary": "It follows one renter. The middle chapter sags.",
    }
    base.update(overrides)
    return base


def make_prod(tmp_path: Path) -> Path:
    prod = tmp_path / "prod"
    prod.mkdir()
    (prod / "03_script.json").write_text(json.dumps(SCRIPT), encoding="utf-8")
    return prod


def run(prod: Path, reply, *flags: str, replies=None):
    return cv.main(
        [str(prod), *flags],
        transport=transport(replies or [reply if isinstance(reply, str) else json.dumps(reply)]),
        guide="GUIDE",
    )


# --- 1. quote verification ----------------------------------------------------
def test_a_quote_is_matched_case_and_whitespace_insensitively():
    assert cv.quote_verified("the  model had a FLOOR, too", TEXTS[5])
    assert not cv.quote_verified("the model had a ceiling", TEXTS[5])


def test_an_exact_quote_is_kept():
    result = cv.validate(answer(), LINES)
    assert [row["line"] for row in result["robotic"]] == ["L06"]
    assert result["warnings"] == []


def test_a_fabricated_quote_is_dropped_with_a_warning():
    bad = answer(
        robotic=[
            {"line": "L06", "quote": "the model had a ceiling", "why": "invented"},
            {"line": "L01", "quote": "One number.", "why": "clipped fragment"},
        ]
    )
    result = cv.validate(bad, LINES)
    assert [row["line"] for row in result["robotic"]] == ["L01"]
    assert any("unverified quote L06" in warning for warning in result["warnings"])


def test_a_quote_for_a_line_that_does_not_exist_is_dropped():
    bad = answer(stop_listening={"line": "L99", "quote": "nothing", "why": "invented"})
    result = cv.validate(bad, LINES)
    assert result["stop_listening"] is None
    assert any("unverified quote L99" in warning for warning in result["warnings"])


# --- 2. the FAIL rules --------------------------------------------------------
def test_verdict_fail_fails():
    result = cv.validate(answer(verdict="FAIL"), LINES)
    assert not result["passed"]
    assert any("verdict is FAIL" in reason for reason in result["fails"])


def test_no_protagonist_fails():
    result = cv.validate(answer(protagonist=None), LINES)
    assert not result["passed"]
    assert any("no protagonist" in reason for reason in result["fails"])


def test_three_verified_robotic_lines_fail():
    robotic = [
        {"line": "L01", "quote": "One number.", "why": "fragment"},
        {"line": "L02", "quote": "put the cost", "why": "source tag"},
        {"line": "L03", "quote": "in the buildings that used it", "why": "abstract"},
    ]
    result = cv.validate(answer(robotic=robotic), LINES)
    assert not result["passed"]
    assert any("3 robotic lines" in reason for reason in result["fails"])


def test_two_robotic_lines_do_not_fail():
    robotic = [
        {"line": "L01", "quote": "One number.", "why": "fragment"},
        {"line": "L02", "quote": "put the cost", "why": "source tag"},
    ]
    assert cv.validate(answer(robotic=robotic), LINES)["passed"]


def test_a_stop_point_in_the_first_60_percent_fails():
    early = answer(stop_listening={"line": "L03", "quote": "Four percent of rent", "why": "lost"})
    result = cv.validate(early, LINES)
    assert not result["passed"]
    assert any("stops at L03" in reason for reason in result["fails"])


def test_a_stop_point_after_60_percent_does_not_fail():
    late = answer(stop_listening={"line": "L09", "quote": "nineteen drawings", "why": "long"})
    assert cv.validate(late, LINES)["passed"]


# --- 3. the CLI ---------------------------------------------------------------
def test_pass_prints_voice_ok_and_writes_the_json(tmp_path, capsys):
    prod = make_prod(tmp_path)
    assert run(prod, answer()) == 0
    assert "VOICE_OK" in capsys.readouterr().out
    written = json.loads((prod / "03_voicecheck.json").read_text())
    assert written["passed"] is True
    assert written["role"] == "fact_checker"
    assert written["model"] == llm.resolve("fact_checker")[0].key


def test_fail_prints_the_correction_lines_and_exits_1(tmp_path, capsys):
    prod = make_prod(tmp_path)
    reply = answer(
        verdict="FAIL",
        protagonist=None,
        robotic=[
            {"line": "L01", "quote": "One number.", "why": "clipped fragment"},
            {"line": "L03", "quote": "Four percent of rent", "why": "no person"},
            {"line": "L05", "quote": "It saw what your neighbor", "why": "abstract"},
        ],
    )
    assert run(prod, reply) == 1
    out = capsys.readouterr().out
    assert "FAIL voice: the listener's verdict is FAIL" in out
    assert 'L01 "One number.": clipped fragment' in out


def test_fenced_json_is_parsed(tmp_path, capsys):
    prod = make_prod(tmp_path)
    fenced = "Here you go.\n```json\n" + json.dumps(answer()) + "\n```\nThat is all."
    assert run(prod, fenced) == 0
    assert "VOICE_OK" in capsys.readouterr().out


def test_no_json_twice_exits_2_and_says_so(tmp_path, capsys):
    prod = make_prod(tmp_path)
    seen: list = []
    code = cv.main(
        [str(prod)],
        transport=transport(["not json at all"], seen),
        guide="GUIDE",
    )
    assert code == 2
    assert "checker gave no JSON" in capsys.readouterr().err
    assert len(seen) == 2  # exactly one retry


def test_a_parse_failure_is_retried_once_then_accepted(tmp_path, capsys):
    prod = make_prod(tmp_path)
    code = cv.main(
        [str(prod)],
        transport=transport(["no json here", json.dumps(answer())]),
        guide="GUIDE",
    )
    assert code == 0
    assert "VOICE_OK" in capsys.readouterr().out


def test_json_out_redirects_the_voicecheck_file(tmp_path):
    prod = make_prod(tmp_path)
    out = tmp_path / "elsewhere" / "rent_voice.json"
    assert run(prod, answer(), "--json-out", str(out)) == 0
    assert out.is_file()
    assert not (prod / "03_voicecheck.json").exists()


def test_the_checker_role_is_not_the_scriptwriter_model():
    writer = llm.resolve("scriptwriter")[0].key
    checker = llm.resolve("fact_checker")[0].key
    assert checker != writer


# --- 4. the panel -------------------------------------------------------------
def panel_reply(hook: int) -> dict:
    return {
        "scores": {
            "hook_vs_promise": hook,
            "story_and_protagonist": 4,
            "clarity_first_hearing": 4,
            "angle_novelty": 3,
            "factual_risk": 5,
        },
        "evidence": {
            "hook_vs_promise": "One number.",
            "story_and_protagonist": "reached your renewal letter",
            "clarity_first_hearing": "Same two dollars.",
            "angle_novelty": "One number.",
            "factual_risk": "about seventy dollars a month",
        },
        "biggest_problem": "the middle repeats itself",
        "fix": "cut lines six and seven into one",
    }


def test_panel_writes_reviewers_and_disagreements(tmp_path):
    prod = make_prod(tmp_path)
    out = tmp_path / "out" / "voice.json"
    code = cv.main(
        [str(prod), "--panel", "--json-out", str(out)],
        transport=transport([json.dumps(answer()), json.dumps(panel_reply(5)), json.dumps(panel_reply(2))]),
        guide="GUIDE",
    )
    assert code == 0
    panel = json.loads((tmp_path / "out" / "03_panel.json").read_text())
    assert [row["role"] for row in panel["reviewers"]] == ["reviewer", "fact_checker"]
    assert panel["disagreements"] == ["hook_vs_promise"]
    assert panel["reviewers"][0]["model"] == llm.resolve("reviewer")[0].key


def test_panel_never_changes_the_exit_code(tmp_path, capsys):
    prod = make_prod(tmp_path)
    harsh = panel_reply(1)
    harsh["biggest_problem"] = "a summary of filings, nothing to follow"
    code = cv.main(
        [str(prod), "--panel"],
        transport=transport([json.dumps(answer()), json.dumps(harsh), json.dumps(harsh)]),
        guide="GUIDE",
    )
    assert code == 0
    assert "VOICE_OK" in capsys.readouterr().out


def test_panel_unverified_evidence_is_flagged_but_the_score_is_kept(tmp_path):
    prod = make_prod(tmp_path)
    reply = panel_reply(4)
    reply["scores"]["angle_novelty"] = 4
    reply["evidence"]["angle_novelty"] = "a quote that is not in the script"
    cv.main(
        [str(prod), "--panel"],
        transport=transport([json.dumps(answer()), json.dumps(reply), json.dumps(reply)]),
        guide="GUIDE",
    )
    panel = json.loads((prod / "03_panel.json").read_text())
    reviewer = panel["reviewers"][0]
    assert reviewer["scores"]["angle_novelty"] == 4
    assert reviewer["unverified_evidence"] == ["angle_novelty"]

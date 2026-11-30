"""Whole-script integrity rules W1-W4 (knowledge/STORYTELLING_RULES.md §9).

Each case is a miniature of a real defect from the video #2 replay, kept topic-neutral.
"""
import copy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_script as cs  # noqa: E402

RESEARCH = """
**C1. The mirror returns the same colour it receives.** Sources: S1. Confidence H.

**C2. The main job of colour change is signalling.** Sources: S2. Confidence H.

**C3. A copy that never backs down is never beaten.** Sources: S3. Confidence M — synthesis of display work with optics; untested.

**C4. Every bounce dims the copy.** Kind: derived. Sources: S4. Confidence H.
"""
CLAIMS = cs.parse_claims(RESEARCH)


def line(i, text, state=None, claims=("C1",)):
    l = {"id": f"L{i:02d}", "text": text, "claim_ids": list(claims)}
    if state is not None:
        l["state"] = state
    return l


def run(lines, subject="lizard", absolutes=(), added_beats=()):
    script = {"subject": subject, "lines": lines,
              "self_check": {"absolutes": list(absolutes), "added_beats": list(added_beats)}}
    errs, warns = [], []
    cs.whole_script_checks(script, CLAIMS, errs, warns)
    return errs, warns


def test_parse_claims_marks_synthesis_and_kind_as_derived():
    assert CLAIMS["C3"]["derived"] and CLAIMS["C3"]["conf"] == "M"
    assert CLAIMS["C4"]["derived"]
    assert not CLAIMS["C1"]["derived"]


def test_w1_final_line_names_a_state_no_line_reached():
    # replay v1: red -> dark -> green, then "All red." as the last line
    lines = [line(1, "The lizard goes red.", {"color": "red"}),
             line(2, "He goes dark.", {"color": "dark"}),
             line(3, "He climbs back to green.", {"color": "green"}),
             line(4, "All red.", {"color": "green"})]
    errs, _ = run(lines)
    assert any("W1 L04" in e and "'red'" in e for e in errs)


def test_w1_passes_when_the_named_state_is_current():
    lines = [line(1, "The lizard is green.", {"color": "green"}),
             line(2, "Then red.", {"color": "red"}),
             line(3, "Still red.", {"color": "red"})]
    assert not [e for e in run(lines)[0] if e.startswith("W1")]


def test_w1_missing_ledger_fails():
    errs, _ = run([line(1, "The lizard waits.")])
    assert any("missing `state`" in e for e in errs)


def test_w2_absolute_on_synthesis_claim_fails_even_if_listed():
    # replay: "Neither gives way." / "He cannot drive his rival away." on C72 (synthesis)
    lines = [line(1, "The lizard cannot win.", {"c": "x"}, claims=("C3",))]
    errs, _ = run(lines, absolutes=[{"line": "L01", "word": "cannot", "licence": "C3"}])
    assert any("rests only on M/derived" in e for e in errs)


def test_w2_absolute_on_measured_h_claim_passes_when_listed():
    lines = [line(1, "Every wall shows only the lizard.", {"c": "x"}, claims=("C1",))]
    errs, _ = run(lines, absolutes=[{"line": "L01", "word": "only", "licence": "C1 optics"}])
    assert not [e for e in errs if e.startswith("W2")]


def test_w2_unlisted_absolute_fails():
    errs, _ = run([line(1, "The lizard never stops.", {"c": "x"})])
    assert any("not listed in self_check.absolutes" in e for e in errs)


def test_w2_dropped_hedge_warns():
    # replay: claim says "main job"; line said "That color isn't camouflage."
    _, warns = run([line(1, "The lizard's color isn't camouflage.", {"c": "x"}, claims=("C2",))])
    assert any("hedged" in w for w in warns)


def test_w3_pronoun_before_subject_is_spoken_fails():
    # replay: "Seal him in..." with the noun only in the on-screen title
    lines = [line(1, "What color are mirrors?", {"c": "x"}, claims=()),
             line(2, "Seal him in.", {"c": "x"}, claims=())]
    errs, _ = run(lines, subject="chameleon")
    assert any(e.startswith("W3 L02") for e in errs)


def test_w3_subject_first_then_pronoun_passes():
    lines = [line(1, "Seal a chameleon in.", {"c": "x"}, claims=()),
             line(2, "He stays green.", {"c": "x"}, claims=())]
    assert not [e for e in run(lines, subject="chameleon")[0] if e.startswith("W3")]


def test_w4_added_beats_must_be_declared():
    script = {"subject": "lizard", "lines": [line(1, "The lizard waits.", {"c": "x"})], "self_check": {}}
    errs = []
    cs.whole_script_checks(script, CLAIMS, errs, [])
    assert any(e.startswith("W4") for e in errs)


def test_pilot_still_passes_in_legacy_mode():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/check_script.py"),
                        str(ROOT / "productions/flashlight-ocean"), "--ban", "X", "--legacy"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


# --- Long-form retention rules R1-R7 (target_seconds >= 180) -----------------

FILLER = "stone river salt blood gill wall current pressure sand water".split()
NEUTRAL = "granite ledge spiral column clay brick iron steel brass glass wood grit".split()


def text_of(n, lead=""):
    """Exactly n words: the lead first, then filler, so line lengths are exact."""
    out = lead.split()
    assert len(out) <= n
    i = 0
    while len(out) < n:
        out.append(FILLER[i % len(FILLER)])
        i += 1
    return " ".join(out)


def longform():
    """240 s, 4 chapters x 8 lines x 15 words = 480 words; promise, loops and re-hooks set."""
    lines = [{"id": f"L{i:02d}", "text": text_of(15, "Salty blood hides a shark" if i == 1 else "")}
             for i in range(1, 33)]
    chapters = []
    for c, start in zip("ABCD", (1, 9, 17, 25)):
        ids = [f"L{j:02d}" for j in range(start, start + 8)]
        ch = {"chapter": c, "lines": ", ".join(ids)}
        if c != "D":
            ch["rehook"] = ids[-1]
        chapters.append(ch)
    return {"target_seconds": 240, "lines": lines, "niche": "science",
            "packaging": {"title": "The Shark That Swims in Fresh Water",
                          "thumbnail_text": "Salt in the blood",
                          "promise": "how a salty blood shark survives fresh river water"},
            "structure": {"chapters": chapters,
                          "loops": [{"id": "Q1", "question": "how the blood stays salty",
                                     "planted": "L02", "paid": "L29"},
                                    {"id": "Q2", "question": "where the salt comes from",
                                     "planted": "L05", "paid": "L30"}]}}


def retention(script):
    errs, warns = [], []
    cs.retention_checks(script, errs, warns)
    return errs, warns


def test_longform_fixture_passes_retention():
    errs, warns = retention(longform())
    assert errs == [] and warns == [], (errs, warns)


def test_r1_hook_must_speak_a_promise_word():
    s = longform()
    for l in s["lines"][:3]:
        l["text"] = " ".join((NEUTRAL * 2)[:15])  # neutral words only, none promised
    errs, _ = retention(s)
    assert any(e.startswith("R1 hook") for e in errs), errs


def test_r2_no_throat_clearing_in_the_hook():
    s = longform()
    s["lines"][0]["text"] = text_of(15, "Welcome back salty shark")
    errs, _ = retention(s)
    assert any(e.startswith("R2 throat-clearing") and "welcome" in e for e in errs), errs


def test_r3_loop_must_be_planted_before_it_is_paid():
    s = longform()
    s["structure"]["loops"][1]["planted"], s["structure"]["loops"][1]["paid"] = "L20", "L10"
    errs, _ = retention(s)
    assert any(e.startswith("R3 loops Q2") and "not before" in e for e in errs), errs


def test_r4_rehook_must_sit_at_the_chapter_boundary():
    s = longform()
    s["structure"]["chapters"][0]["rehook"] = "L03"
    errs, _ = retention(s)
    assert any(e.startswith("R4 rehook") and "neither" in e for e in errs), errs


def test_r5_ending_must_close_soon_after_the_last_payoff():
    s = longform()
    s["structure"]["loops"][1]["paid"] = "L28"
    errs, _ = retention(s)
    assert any(e.startswith("R5 ending") for e in errs), errs


def test_r6_packaging_limits():
    s = longform()
    s["packaging"]["thumbnail_text"] = "Salt in the shark blood"
    s["packaging"]["title"] = "The Shark That Swims in Fresh Water " + "x" * 40
    errs, _ = retention(s)
    assert any("thumbnail_text" in e and "5 words" in e for e in errs), errs
    assert any("title is" in e and "chars" in e for e in errs), errs


def test_r7_health_hype_names_the_line():
    s = longform()
    s["niche"] = "health"
    s["lines"][6]["text"] = text_of(15, "This one trick fixes it")
    errs, _ = retention(s)
    assert any(e.startswith("R7 health: L07") and "this one trick" in e.lower() for e in errs), errs


def test_shorts_skip_retention_checks():
    s = copy.deepcopy(longform())
    s["target_seconds"] = 56
    for k in ("packaging", "structure", "niche"):
        s.pop(k)
    assert retention(s) == ([], [])



def test_missing_retention_keys_fail_unless_legacy():
    s = longform()
    del s["packaging"]
    errs, warns = [], []
    cs.retention_checks(s, errs, warns)
    assert any("packaging" in e for e in errs)
    errs, warns = [], []
    cs.retention_checks(s, errs, warns, legacy=True)
    assert not any("packaging" in e for e in errs)
    assert any("packaging" in w for w in warns)


def test_em_and_en_dash_in_line_text_fail(tmp_path):
    import json, shutil
    src = Path(__file__).resolve().parent.parent / "productions" / "lottery-harder-on-purpose"
    if not (src / "03_script.json").exists():
        return
    prod = tmp_path / "p"
    prod.mkdir()
    for f in ("03_script.json", "01_research.md"):
        shutil.copy(src / f, prod / f)
    s = json.loads((prod / "03_script.json").read_text())
    s["lines"][1]["text"] = s["lines"][1]["text"].rstrip(".") + " — and more."
    (prod / "03_script.json").write_text(json.dumps(s))
    out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent.parent / "scripts" / "check_script.py"),
                          str(prod), "--words", "900-1100"], capture_output=True, text=True)
    assert "em/en dash" in out.stdout + out.stderr

"""Tests for studio.timeline: anchor grammar, emph validation, contiguity, and
the flashlight-ocean regression (v2 storyboard must rebuild the pilot timeline)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from studio.timeline import (
    TimelineError,
    _resolve_one,
    _set_path,
    build_timeline,
    build_timeline_from_paths,
    validate_emph,
)

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "productions" / "flashlight-ocean"

# Both schemas floor at 8 scenes and the timeline at 20 s total, so the shared
# fixture carries 8 script lines / scenes spanning 20 s; each test customises
# S01/S02 (and sometimes S08) and pads the rest.
_SCRIPT_LINES = [
    ("L01", "One fish bolts.", "A"),
    ("L02", "Then nothing.", "B"),
    ("L03", "The deep hums.", "C"),
    ("L04", "Light returns.", "C"),
    ("L05", "Eyes open wide.", "D"),
    ("L06", "Snow falls down.", "D"),
    ("L07", "Red fades out.", "E"),
    ("L08", "One star bright.", "E"),
]
_SPANS = {
    "L01": (0.0, 1.0), "L02": (1.5, 3.0), "L03": (3.5, 4.5), "L04": (5.0, 6.0),
    "L05": (6.5, 7.5), "L06": (8.0, 9.0), "L07": (9.5, 10.5), "L08": (19.0, 20.0),
}
_WORDS = [
    ("One", 0.0, 0.2), ("fish", 0.2, 0.4), ("bolts.", 0.4, 0.8),
    ("Then", 1.5, 1.7), ("nothing.", 1.7, 2.4),
    ("The", 3.5, 3.6), ("deep", 3.6, 3.9), ("hums.", 3.9, 4.5),
    ("Light", 5.0, 5.3), ("returns.", 5.3, 6.0),
    ("Eyes", 6.5, 6.7), ("open", 6.7, 6.9), ("wide.", 6.9, 7.5),
    ("Snow", 8.0, 8.2), ("falls", 8.2, 8.4), ("down.", 8.4, 9.0),
    ("Red", 9.5, 9.7), ("fades", 9.7, 9.9), ("out.", 9.9, 10.5),
    ("One", 19.0, 19.2), ("star", 19.2, 19.4), ("bright.", 19.4, 20.0),
]

SCRIPT = {
    "title": "t",
    "voice": {"provider": "kokoro", "voice": "af_heart"},
    "lines": [
        {"id": lid, "text": text, "block": blk} for lid, text, blk in _SCRIPT_LINES
    ],
}
TIMING = {
    "duration": 20.0,
    "segment_times": {lid: list(span) for lid, span in _SPANS.items()},
    "words": [{"w": w, "s": s, "e": e} for w, s, e in _WORDS],
    "blocks": [
        {"id": "A", "start": 0.0, "end": 1.0},
        {"id": "B", "start": 1.5, "end": 3.0},
        {"id": "C", "start": 3.5, "end": 6.0},
        {"id": "D", "start": 6.5, "end": 9.0},
        {"id": "E", "start": 9.5, "end": 20.0},
    ],
}


def scene(sid: str, lines: list[str], **extra) -> dict:
    base = {
        "id": sid,
        "line_ids": lines,
        "template": "creature_view",
        "caption": "low",
        "qa": {"subject_rect": [10, 10, 100, 100]},
    }
    base.update(extra)
    return base


PAD = [scene(f"S0{i}", [f"L0{i}"]) for i in range(3, 9)]  # S03..S08


def eight(s01: dict, s02: dict, s08: dict | None = None) -> list[dict]:
    tail = copy.deepcopy(PAD)
    if s08 is not None:
        tail[-1] = s08
    return [s01, s02, *tail]


# --- anchor resolution -----------------------------------------------------


def test_word_anchor_dotted_and_nested():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene(
                "S01",
                ["L01"],
                props={"subject": "fish_flee", "reaction": {"mood": "shocked"}},
                anchors={
                    "startleAt": {"line": "L01", "word": "bolts"},
                    "reaction.at": {"line": "L01", "word": "bolts", "offset": 0.4},
                },
            ),
            scene("S02", ["L02"]),
        ),
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    props = tl["scenes"][0]["props"]
    assert props["startleAt"] == 0.4  # 0.4 - start 0.0
    assert props["reaction"]["at"] == 0.8
    assert tl["scenes"][0]["start"] == 0.0
    assert tl["scenes"][1]["start"] == 1.5  # contiguous with S01 end


def test_word_anchor_scene_local():
    """Anchors resolve relative to their own scene, not to zero."""
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene("S01", ["L01"]),
            scene(
                "S02",
                ["L02"],
                props={},
                anchors={"hitAt": {"line": "L02", "word": "nothing"}},
            ),
        ),
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert tl["scenes"][1]["props"]["hitAt"] == pytest.approx(0.2, abs=0.001)  # 1.7 - 1.5


def test_derived_anchor_chain():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene(
                "S01",
                ["L01"],
                props={},
                anchors={
                    "headlineAt": {"line": "L01", "word": "bolts", "offset": -0.1},
                    "offAt": {"from": "headlineAt", "offset": 1.6},
                },
            ),
            scene("S02", ["L02"]),
        ),
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    props = tl["scenes"][0]["props"]
    assert props["headlineAt"] == pytest.approx(0.3, abs=0.001)
    assert props["offAt"] == pytest.approx(1.9, abs=0.001)


def test_scene_edge_anchor_end():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene(
                "S01",
                ["L01"],
                props={"zoomKeys": [[0, 1.0], [0, 1.05]]},
                anchors={"zoomKeys.1.0": {"scene": "S01", "edge": "end"}},
            ),
            scene("S02", ["L02"]),
        ),
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert tl["scenes"][0]["props"]["zoomKeys"][1][0] == pytest.approx(1.5, abs=0.001)


def test_end_anchor_drives_duration():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene("S01", ["L01"]),
            scene("S02", ["L02"]),
            s08=scene(
                "S08",
                ["L08"],
                props={},
                anchors={
                    "headlineAt": {"line": "L08", "word": "bright", "offset": -0.1},
                    "offAt": {"from": "headlineAt", "offset": 1.6},
                },
                end={"anchor": {"from": "offAt"}, "hold": 0.4},
            ),
        ),
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    # headlineAt = 19.4 - 0.1 - 19.0 = 0.3; offAt = 1.9; end = 19.0 + 1.9 + 0.4
    assert tl["durationSeconds"] == pytest.approx(21.3, abs=0.001)
    assert tl["scenes"][-1]["end"] == pytest.approx(21.3, abs=0.001)


def test_missing_word_lists_nearest():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene("S01", ["L01"], anchors={"hitAt": {"line": "L01", "word": "boltz"}}),
            scene("S02", ["L02"]),
        ),
    }
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    message = str(exc.value)
    assert "boltz" in message
    assert "nearest" in message and "bolts" in message


def test_set_path_rejects_missing_list():
    with pytest.raises(TimelineError):
        _set_path({"a": {}}, "a.0.at", 1.0)


# --- emph validation --------------------------------------------------------


def test_emph_at_most_one_per_line():
    script = copy.deepcopy(SCRIPT)
    script["lines"][0]["emph"] = ["fish", "bolts"]
    errors = validate_emph(script)
    assert any("at most 1" in e for e in errors)


def test_emph_word_must_exist():
    script = copy.deepcopy(SCRIPT)
    script["lines"][0]["emph"] = ["boltz"]
    errors = validate_emph(script)
    assert any("not in line text" in e for e in errors)
    assert any("bolts" in e for e in errors)  # nearest candidate


def test_valid_emph_passes():
    script = copy.deepcopy(SCRIPT)
    script["lines"][0]["emph"] = ["bolts"]
    assert validate_emph(script) == []


# --- contiguity / duration gates --------------------------------------------


def test_short_scene_fails_loudly():
    timing = copy.deepcopy(TIMING)
    # S07 = L07 (9.5..10.5) to L08 (19.0) would be 9.5 s; shortening L08's
    # start makes it 0.7 s and the >= 1.0 s gate must fail loudly.
    timing["segment_times"]["L08"] = [11.2, 12.0]
    timing["words"] = [w for w in timing["words"] if w["s"] < 11.0] + [
        {"w": "One", "s": 11.2, "e": 11.4},
        {"w": "star", "s": 11.4, "e": 11.6},
        {"w": "bright.", "s": 11.6, "e": 12.0},
    ]
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(scene("S01", ["L01"]), scene("S02", ["L02"])),
    }
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, timing)
    assert "1.0 s" in str(exc.value)


def test_music_plan_anchors_resolve_absolute():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(scene("S01", ["L01"]), scene("S02", ["L02"])),
        "music_plan": {
            "tracks": {"main": "assets/music/x.flac"},
            "sections": [
                {
                    "id": "open",
                    "track": "main",
                    "from": 0.0,
                    "to": {"scene": "S02", "edge": "start", "offset": -0.2},
                }
            ],
            "accents": [{"at": {"line": "L02", "edge": "start", "offset": -0.35}, "type": "drop", "dur": 0.5}],
        },
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert tl["music_plan"]["sections"][0]["to"] == pytest.approx(1.3, abs=0.001)
    assert tl["music_plan"]["accents"][0]["at"] == pytest.approx(1.15, abs=0.001)
    assert tl["music"]["src"] == "music/stem.wav"


def test_sfx_repeat_and_clip():
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(
            scene(
                "S01",
                ["L01"],
                sfx=[{"src": "tick", "at": 18.9, "volume": 0.35, "repeat": {"count": 3, "every": 0.5}}],
            ),
            scene("S02", ["L02"]),
        ),
    }
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    ticks = [c for c in tl["sfx"] if c["src"] == "sfx/tick.wav"]
    # scene start 0: 18.9, 19.4 kept; 19.9 kept; total 20.0 -> 20.4 clipped
    assert [c["at"] for c in ticks] == [pytest.approx(18.9), pytest.approx(19.4), pytest.approx(19.9)]


# --- flashlight-ocean regression ---------------------------------------------


def _walk_issues(a, b, path, tol=0.01):
    issues = []
    if isinstance(a, bool) or isinstance(b, bool):
        if a != b:
            issues.append(f"{path}: {a!r} vs {b!r}")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(float(a) - float(b)) > tol:
            issues.append(f"{path}: {a} vs {b}")
    elif isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            issues.append(f"{path}: keys {sorted(a)} vs {sorted(b)}")
        for key in set(a) & set(b):
            issues += _walk_issues(a[key], b[key], f"{path}.{key}", tol)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            issues.append(f"{path}: len {len(a)} vs {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                issues += _walk_issues(x, y, f"{path}[{i}]", tol)
    elif a != b:
        issues.append(f"{path}: {a!r} vs {b!r}")
    return issues


@pytest.mark.skipif(
    not (PILOT / "07_timeline.json").is_file()
    or not (PILOT / "05_storyboard.v2.json").is_file()
    or not (PILOT / "03_script.emph.json").is_file()
    or not (PILOT / "06_audio" / "timing_p2.json").is_file(),
    reason="flashlight-ocean pilot fixtures not present",
)
def test_regen_matches_pilot_timeline(tmp_path):
    pilot = json.loads((PILOT / "07_timeline.json").read_text())
    out = tmp_path / "07_timeline.regen.json"
    build_timeline_from_paths(
        "flashlight-ocean",
        PILOT / "03_script.emph.json",
        PILOT / "05_storyboard.v2.json",
        PILOT / "06_audio" / "timing_p2.json",
        out,
    )
    regen = json.loads(out.read_text())

    issues = []
    if pilot["durationSeconds"] != pytest.approx(regen["durationSeconds"], abs=0.01):
        issues.append(f"duration {pilot['durationSeconds']} vs {regen['durationSeconds']}")
    ps = {s["id"]: s for s in pilot["scenes"]}
    rs = {s["id"]: s for s in regen["scenes"]}
    assert list(ps) == list(rs), "scene ids/order differ"
    for sid in ps:
        issues += _walk_issues(ps[sid], rs[sid], sid)

    # The committed pilot timeline is the frozen chunking of the OLD chunker. The chunker
    # is allowed to improve (issue 43: a line never ends on a determiner, and a 21-char
    # line is charged instead of forbidden), which repartitions lines without changing a
    # single word time. Compare the caption WORD stream in order, not the line breaks.
    def _caption_words(caps):
        return [(w["w"], w["s"], w["e"], bool(w.get("emph"))) for c in caps for w in c["words"]]

    issues += _walk_issues(
        _caption_words(pilot["captions"]), _caption_words(regen["captions"]), "captions.words"
    )

    assert len(pilot["sfx"]) == len(regen["sfx"]), "sfx count differs"
    for i, (a, b) in enumerate(zip(pilot["sfx"], regen["sfx"])):
        if a["src"] != b["src"] or abs(a["at"] - b["at"]) > 0.01:
            issues.append(f"sfx[{i}]: {a} vs {b}")

    issues += _walk_issues(pilot["music_plan"], regen["music_plan"], "music_plan")

    assert not issues, f"{len(issues)} differences:\n" + "\n".join(issues[:20])


def test_palette_passes_through_to_timeline():
    # video #2: the render supports per-topic palettes but the builder dropped the field
    sb = {"version": 2, "title": "t", "palette": "mirror-box",
          "scenes": eight(scene("S01", ["L01"]), scene("S02", ["L02"]))}
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert tl["palette"] == "mirror-box"
    sb.pop("palette")
    assert "palette" not in build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))


# --- caption look + callouts -------------------------------------------------
# Absolute-time pill labels (landscape callouts). Anchors resolve against the
# whole programme, not a scene; timing/placement rules are TimelineError.

def _callout_sb(callouts, style="none"):
    sb = {
        "version": 2,
        "title": "t",
        "scenes": eight(scene("S01", ["L01"]), scene("S02", ["L02"])),
    }
    if style is not None:
        sb["captionStyle"] = style
    sb["callouts"] = callouts
    return sb


def _tag(word="fades", line="L07", **extra):
    """A callout pill inside S07 (9.5-19.0 s), default frame position."""
    spec = {"at": {"line": line, "word": word, "edge": "s"}, "dur": 2.2,
            "text": "UREA", "x": 540, "y": 400}
    spec.update(extra)
    return spec


def test_no_callouts_leaves_timeline_unchanged():
    sb = {"version": 2, "title": "t",
          "scenes": eight(scene("S01", ["L01"]), scene("S02", ["L02"]))}
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert "captionStyle" not in tl and "callouts" not in tl


def test_callout_resolves_absolute_word_anchor():
    sb = _callout_sb([_tag()])
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert tl["captionStyle"] == "none"
    assert tl["callouts"] == [
        {"start": 9.7, "end": 11.9, "text": "UREA", "x": 540, "y": 400, "anim": "slide"}
    ]


def test_callout_anim_passes_through():
    sb = _callout_sb([_tag(anim="type")])
    tl = build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert tl["callouts"][0]["anim"] == "type"


def test_callout_text_length_limits():
    for text in ("", "   ", "x" * 23):
        sb = _callout_sb([_tag(text=text)])
        with pytest.raises(TimelineError):
            build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))


def test_callout_dur_limits():
    for dur in (1.0, 4.0):
        sb = _callout_sb([_tag(dur=dur)])
        with pytest.raises(TimelineError) as exc:
            build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
        assert "dur" in str(exc.value)


def test_callout_must_end_inside_its_scene():
    # "bolts" starts at 0.4 s inside S01 (0.0-1.5 s): 0.4 + 2.2 overruns it.
    sb = _callout_sb([_tag(word="bolts", line="L01")])
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert "S01" in str(exc.value)


def test_callouts_may_not_overlap():
    first = _tag(text="UREA")
    second = _tag(text="LIVER", at={"line": "L07", "edge": "start", "offset": 1.8})
    sb = _callout_sb([first, second])
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert "overlap" in str(exc.value)


def test_callouts_need_two_seconds_between():
    first = _tag(text="UREA")                      # 9.7 -> 11.9
    second = _tag(text="LIVER", at={"line": "L07", "edge": "start", "offset": 2.5})  # 12.0
    sb = _callout_sb([first, second])
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert "2.0 s" in str(exc.value)


def test_callout_pill_must_stay_inside_the_margin():
    sb = _callout_sb([_tag(x=40)])                 # pill centre too close to the left edge
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert "margin" in str(exc.value)
    sb = _callout_sb([_tag(text="COLD, NOT SALT", x=1000)])  # 814 px wide inside 1080
    with pytest.raises(TimelineError):
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))


def test_callout_rejects_unknown_keys_and_anim():
    sb = _callout_sb([_tag(dur_min=2.0)])
    with pytest.raises(TimelineError) as exc:
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))
    assert "unknown keys" in str(exc.value)
    sb = _callout_sb([_tag(anim="pop")])
    with pytest.raises(TimelineError):
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))


def test_caption_style_rejects_unknown_value():
    sb = _callout_sb([], style="fancy")
    with pytest.raises(TimelineError):
        build_timeline("test", copy.deepcopy(SCRIPT), sb, copy.deepcopy(TIMING))

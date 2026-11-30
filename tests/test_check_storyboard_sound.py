"""Sound-plan checks in scripts/check_storyboard.py (rules in knowledge/SOUND_DESIGN.md).

FAIL: a cue `sfx_id` that is not in the catalog, a scene with both `bed` and `silence`, a scene whose
3+ cues are all `foreground`. WARN, opt-in only: cues with no `role`, a scene with no cue/bed/silence,
a `foley` cue with no `purpose`. A film that never declares a `role` keeps its pre-sound-plan result.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts" / "check_storyboard.py"
TEMPLATE = "diagram_plate"  # a real name in render/src/templates/index.ts
SRC = "pop"  # a real file in render/public/sfx


@pytest.fixture(scope="module", autouse=True)
def _sfx_on_disk() -> None:
    """`render/public/sfx` is gitignored build output; a clean clone has no sound files.

    The checks resolve every cue `src` against that folder, so make the one file they
    use: a short silent 44.1 kHz mono wav, written only when it is missing.
    """
    folder = ROOT / "render" / "public" / "sfx"
    target = folder / f"{SRC}.wav"
    if target.exists():
        return
    import wave

    folder.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(44100)
        handle.writeframes(b"\x00\x00" * 4410)  # 0.1 s of silence
LINES = [f"L{i:02d}" for i in range(1, 9)]
TEXTS = ["One fish bolts.", "Then nothing.", "The deep hums.", "A light swings.",
         "Two eyes open.", "The box shuts.", "It copies once.", "So we leave."]


def cue(**extra) -> dict:
    return {"src": SRC, "at": 0.5, **extra}


def scene(i: int, **extra) -> dict:
    return {"id": f"S{i + 1:02d}", "line_ids": [LINES[i]], "template": TEMPLATE,
            "props": {}, "caption": "low", "qa": {"subject_rect": [0, 40 * i, 700, 400]}, **extra}


def film(scenes: list[dict] | None = None) -> dict:
    scenes = scenes if scenes is not None else [scene(i) for i in range(len(LINES))]
    scenes[-1].setdefault("end", {"anchor": {"line": LINES[-1], "word": "leave"}, "hold": 0.4})
    return {"title": "sound fixture", "version": 2, "scenes": scenes}


def run(tmp_path: Path, storyboard: dict, catalog: Path | None = None) -> tuple[int, str]:
    prod = tmp_path / "prod"
    prod.mkdir(exist_ok=True)
    (prod / "05_storyboard.json").write_text(json.dumps(storyboard))
    (prod / "03_script.json").write_text(
        json.dumps({"lines": [{"id": lid, "text": t} for lid, t in zip(LINES, TEXTS)]}))
    cmd = [sys.executable, str(CHECK), str(prod)]
    if catalog is not None:
        cmd += ["--sfx-catalog", str(catalog)]
    done = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return done.returncode, done.stdout


def test_unknown_sfx_id_fails(tmp_path):
    scenes = [scene(0, sfx=[cue(sfx_id="kenney-impact-not-a-file-999")])] + [scene(i) for i in range(1, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 1
    assert "FAIL sfx_catalog S01 sfx[0]: sfx_id 'kenney-impact-not-a-file-999'" in out


def test_scene_with_bed_and_silence_fails(tmp_path):
    scenes = [scene(0, bed={"src": "sfx/ambience.mp3"}, silence={"reason": "nothing to say"})] \
        + [scene(i) for i in range(1, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 1
    assert "FAIL scene_bed S01" in out


def test_all_foreground_cues_fail(tmp_path):
    cues = [cue(priority="foreground") for _ in range(3)]
    scenes = [scene(0, sfx=cues)] + [scene(i) for i in range(1, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 1
    assert "FAIL cue_hierarchy S01" in out


def test_film_without_any_role_keeps_the_old_result(tmp_path):
    scenes = [scene(0, sfx=[cue(volume=0.4)]), scene(1, sfx=[cue(volume=0.3)])] \
        + [scene(i) for i in range(2, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 0
    assert "ACCEPT_OK" in out
    assert "sfx_role" not in out and "scene_sound" not in out


def test_cues_without_role_warn_once_the_film_opts_in(tmp_path):
    scenes = [scene(0, sfx=[cue(role="ambience")]), scene(1, sfx=[cue(volume=0.3)])] \
        + [scene(i) for i in range(2, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 0
    assert "WARN sfx_role S02:" in out
    assert "WARN sfx_role S01" not in out


def test_silent_scene_warns_once_the_film_opts_in(tmp_path):
    scenes = [scene(0, sfx=[cue(role="punctuation")])] + [scene(i) for i in range(1, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 0
    assert "WARN scene_sound S03:" in out
    assert "WARN scene_sound S01" not in out


def test_bed_or_silence_satisfies_a_scene(tmp_path):
    scenes = [scene(0, sfx=[cue(role="ambience")]),
              scene(1, bed={"src": "sfx/ambience.mp3", "volume": 0.08}),
              scene(2, silence={"reason": "the room empties before the turn"})] \
        + [scene(i) for i in range(3, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 0
    for sid in ("S02", "S03"):
        assert f"WARN scene_sound {sid}" not in out


def test_foley_without_purpose_warns(tmp_path):
    scenes = [scene(0, sfx=[cue(role="foley"), cue(role="foley", purpose="lens meets glass")])] \
        + [scene(i) for i in range(1, 8)]
    code, out = run(tmp_path, film(scenes))
    assert code == 0
    assert "WARN foley_purpose S01 sfx[0]" in out
    assert "WARN foley_purpose S01 sfx[1]" not in out


@pytest.mark.parametrize("sfx_id,accepted", [
    ("fixture-bell", True),
    ("kenney-impact-impact-bell-heavy-000", False),  # real repo id, absent from the fixture catalog
])
def test_sfx_id_resolves_against_the_given_catalog(tmp_path, sfx_id, accepted):
    catalog = tmp_path / "catalog.json"
    catalog.write_text(json.dumps([{"id": "fixture-bell", "file": "bell.wav", "category": "impact"}]))
    scenes = [scene(0, sfx=[cue(sfx_id=sfx_id)])] + [scene(i) for i in range(1, 8)]
    code, out = run(tmp_path, film(scenes), catalog=catalog)
    assert ("FAIL sfx_catalog" not in out) is accepted
    assert code == (0 if accepted else 1)

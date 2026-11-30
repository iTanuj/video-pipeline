"""Long-form (landscape) rules in scripts/check_storyboard.py: each rule fails once and passes once,
and a portrait storyboard keeps the short-form result."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECK = ROOT / "scripts/check_storyboard.py"
TEXT = "one two three four"


def lines_for(n: int) -> list[str]:
    return [f"L{i:02d}" for i in range(1, n + 1)]


def timing_of(ids: list[str], starts: list[float] | None = None, dur: float = 3.0) -> dict:
    seg, words = {}, []
    for i, lid in enumerate(ids):
        t = starts[i] if starts else i * dur
        seg[lid] = [round(t, 3), round(t + dur, 3)]
        for j, w in enumerate(TEXT.split()):
            words.append({"w": w, "s": round(t + j * 0.7, 3), "e": round(t + j * 0.7, 3) + 0.3})
    return {"duration": round(seg[ids[-1]][1], 3), "segment_times": seg, "words": words}


def scene(i: int, lid: str, **over) -> dict:
    s = {
        "id": f"S{i + 1:02d}",
        "line_ids": [lid],
        "template": "diagram_plate",
        "props": {"setup": ("wide_a", "wide_b", "wide_c")[i % 3], "state": i},
        "caption": "low",
        "qa": {"subject_rect": [100 + 20 * i, 300, 500, 400]},
    }
    s.update(over)
    return s


def film(n: int = 40, scenes: list[dict] | None = None, **top) -> dict:
    ids = lines_for(n)
    if scenes is None:
        scenes = [scene(i, lid) for i, lid in enumerate(ids)]
    scenes[-1]["end"] = {"anchor": {"line": ids[-1], "word": "four", "edge": "e"}, "hold": 0.4}
    sb = {"title": "longform", "version": 2, "format": "landscape", "scenes": scenes}
    sb.update(top)
    return sb


def run(tmp_path: Path, sb: dict, starts: list[float] | None = None) -> tuple[int, str]:
    prod = tmp_path / "prod"
    (prod / "06_audio").mkdir(parents=True, exist_ok=True)
    ids = [s["line_ids"][0] for s in sb["scenes"]]
    (prod / "05_storyboard.json").write_text(json.dumps(sb))
    (prod / "03_script.json").write_text(json.dumps({"lines": [{"id": i, "text": TEXT} for i in ids]}))
    (prod / "06_audio" / "timing.json").write_text(json.dumps(timing_of(ids, starts)))
    p = subprocess.run([sys.executable, str(CHECK), str(prod)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def test_landscape_film_passes(tmp_path):
    code, out = run(tmp_path, film())
    assert code == 0, out
    assert "ACCEPT_OK" in out
    assert "FAIL" not in out


def test_setup_prop_required(tmp_path):
    sb = film()
    del sb["scenes"][2]["props"]["setup"]
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL setup_prop S03" in out

    sb = film()
    sb["scenes"][4]["props"]["setup"] = ["wide_a"]
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL setup_prop S05" in out


def test_scene_over_nine_seconds_fails(tmp_path):
    starts = [0.0, 9.5] + [12.5 + 3.0 * k for k in range(38)]
    code, out = run(tmp_path, film(), starts=starts)
    assert code == 1 and "FAIL scene_long S01: 9.50 s" in out


def test_repeated_composition_fails(tmp_path):
    sb = film()
    sb["scenes"][19]["props"] = dict(sb["scenes"][5]["props"])
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL composition_dup S20" in out
    assert "S06" in out.split("FAIL composition_dup S20")[1].splitlines()[0]


def test_adjacent_same_setup_fails(tmp_path):
    sb = film()
    sb["scenes"][8]["props"] = dict(sb["scenes"][7]["props"])
    sb["scenes"][8]["qa"] = {"subject_rect": [120, 320, 480, 380]}
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL composition_adjacent S09" in out
    assert "S08" in out.split("FAIL composition_adjacent S09")[1].splitlines()[0]


def test_one_template_needs_three_setups(tmp_path):
    sb = film()
    for i, s in enumerate(sb["scenes"]):
        s["props"] = {"setup": "rack" if i % 2 else "split", "state": i}
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL setup_spread diagram_plate" in out
    assert "s on 2 setup(s), needs >= 3" in out

    sb = film()
    for i, s in enumerate(sb["scenes"]):
        s["props"] = {"setup": ("rack", "split", "wall")[i % 3], "state": i}
    code, out = run(tmp_path, sb)
    assert code == 0, out


def test_scene_count_warns_outside_36_55(tmp_path):
    code, out = run(tmp_path, film(n=20))
    assert code == 0 and "WARN scene_count: 20 scenes (landscape 36-55)" in out
    code, out = run(tmp_path, film(n=60))
    assert code == 0 and "WARN scene_count: 60 scenes (landscape 36-55)" in out
    code, out = run(tmp_path, film())
    assert "scene_count" not in out


def test_subject_rect_inside_frame(tmp_path):
    sb = film()
    sb["scenes"][6]["qa"] = {"subject_rect": [1800, 900, 400, 300]}
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL subject_rect S07" in out and "not inside 1920x1080" in out


def test_subject_rect_above_low_caption_band(tmp_path):
    sb = film()
    sb["scenes"][3]["qa"] = {"subject_rect": [200, 700, 300, 300]}
    code, out = run(tmp_path, sb)
    assert code == 1 and "FAIL subject_rect S04" in out and "under the low caption band" in out

    sb = film()
    sb["scenes"][3]["qa"] = {"subject_rect": [200, 700, 300, 300]}
    sb["scenes"][3]["caption"] = "high"
    code, out = run(tmp_path, sb)
    assert code == 0, out


def test_caption_zone_switch_limit(tmp_path):
    sb = film()
    for i, s in enumerate(sb["scenes"][:14]):
        s["caption"] = "high" if i % 2 else "low"
    code, out = run(tmp_path, sb)
    assert code == 1 and "caption zone switches (> 8)" in out


def test_portrait_keeps_short_form_rules(tmp_path):
    sb = film(n=16)
    del sb["format"]
    for s in sb["scenes"]:
        s["props"] = {}
    code, out = run(tmp_path, sb)
    assert code == 0, out
    assert "WARN 16 scenes (usual 17-24)" in out
    assert "setup_prop" not in out and "scene_count" not in out

    sb = film(n=16, format="portrait")
    for i, s in enumerate(sb["scenes"][:6]):
        s["caption"] = "high" if i % 2 else "low"
    code, out = run(tmp_path, sb)
    assert code == 1 and "caption zone switches (> 3)" in out

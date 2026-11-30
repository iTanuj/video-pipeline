"""Intent text handed to the image reviewer (scripts/contact_sheet.py, OPEN_ISSUES #39).

Why: the reviewer flagged deliberate storyboard overlays (a keeper bubble, a swatch, gauges)
as "unexplained" because `qa/sheet_intent.md` only repeated the script's visual_intent.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import contact_sheet as cs  # noqa: E402

LINES = {
    "L16": {"id": "L16", "text": "Mira steps close.", "state": {"hue": 3},
            "visual_intent": "the copy walks up to the mirror tile"},
}

SCENE = {"id": "S14", "template": "diagram_plate", "start": 30.53, "end": 33.14,
         "props": {"stepAt": 1.34}}


def test_deliberate_overlays_from_storyboard_props():
    sb = {"id": "S14", "template": "diagram_plate", "line_ids": ["L16"],
          "props": {"stepAt": 0, "keeper": "bubble", "keeperMood": "worried", "overlay": "swatch",
                    "ruler": True, "gaugeTo": 0.86, "band": "none", "crossAt": None}}
    text = cs.scene_intent(SCENE, sb, LINES)
    deliberate = next(l for l in text.splitlines() if "deliberate:" in l)
    assert "keeper=bubble" in deliberate
    assert "overlay=swatch" in deliberate
    assert "ruler=True" in deliberate
    assert "gaugeTo=0.86" in deliberate
    assert "band" not in deliberate  # only keys naming an overlay
    assert "crossAt" not in deliberate  # None is off


def test_script_intent_and_state_stay_in_the_block():
    sb = {"id": "S14", "template": "diagram_plate", "line_ids": ["L16"], "props": {}}
    text = cs.scene_intent(SCENE, sb, LINES)
    assert "Mira steps close." in text
    assert "state: hue=3" in text
    assert "intent: the copy walks up to the mirror tile" in text
    assert text.startswith("- **S14** `diagram_plate` deliberate: -")


def test_no_storyboard_scene_falls_back_to_timeline_props():
    text = cs.scene_intent(SCENE, None, LINES)
    assert "deliberate: -" in text
    assert "L16" not in text  # no line ids without the storyboard scene


def test_off_values_are_not_called_deliberate():
    assert cs.deliberate_props({"keeper": "none", "overlay": 0, "title": [], "swatch": "green"}) \
        == ["swatch=green"]

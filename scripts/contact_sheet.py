#!/usr/bin/env python3
"""Animatic contact sheet labelled by SCENE ID + template, plus the intent file a reviewer needs.

Usage: contact_sheet.py <production-dir> [--stills DIR] [--out PNG]
Writes <prod>/qa/animatic_contact_sheet.png and <prod>/qa/sheet_intent.md.

Why (video #2): an unlabelled ffmpeg tile grid numbered tiles 0..21, the orchestrator mapped
tile numbers to scene ids by hand and swapped two templates in a worker prompt; and the image
reviewer, shown pictures without intent, flagged deliberate elements (a swatch, a keeper
bubble) as "unexplained". Label tiles with scene ids, and always send sheet_intent.md with it.

The intent is built per scene by `scene_intent`: the storyboard props that switch on a
deliberate overlay (keeper, bubble, swatch, gauge, ruler, title, ...) plus the script's
text/state/visual_intent for that scene's lines.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FFMPEG = shutil.which("ffmpeg", path="/opt/homebrew/opt/ffmpeg-full/bin") or "ffmpeg"

# A prop whose key mentions one of these is an overlay the storyboard means to show.
DELIBERATE_KEYWORDS = ("keeper", "reaction", "bubble", "mascot", "swatch", "gauge", "ruler",
                       "title", "overlay", "label")
OFF_VALUES = {"", "none", "false", "null", "0"}
VALUE_CHARS = 40


def esc(text: str) -> str:
    """Escape text for ffmpeg drawtext."""
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")


def _on(value) -> bool:
    """Truthy prop, treating the storyboard's off switches ("none", false, 0) as off."""
    if not value:
        return False
    return str(value).strip().lower() not in OFF_VALUES


def _short(value) -> str:
    text = str(value)
    return text if len(text) <= VALUE_CHARS else text[:VALUE_CHARS - 1] + "…"


def deliberate_props(props: dict) -> list[str]:
    """`key=value` for every overlay prop the scene switches on, values capped for readability."""
    return [f"{k}={_short(v)}" for k, v in (props or {}).items()
            if any(word in k.lower() for word in DELIBERATE_KEYWORDS) and _on(v)]


def scene_intent(scene: dict, storyboard_scene: dict | None, script_lines: dict[str, dict]) -> str:
    """One scene block: deliberate overlays first, then each line's text, state and intent."""
    sb = storyboard_scene or {}
    deliberate = deliberate_props(sb.get("props") or scene.get("props") or {})
    head = (f"- **{scene['id']}** `{sb.get('template') or scene.get('template', '')}` "
            f"deliberate: {', '.join(deliberate) or '-'}")
    out = [head]
    for lid in sb.get("line_ids", []):
        ln = script_lines.get(lid, {})
        state = ", ".join(f"{k}={v}" for k, v in (ln.get("state") or {}).items())
        out.append(f"  - {lid} \"{ln.get('text', '')}\" | state: {state} | "
                   f"intent: {ln.get('visual_intent', '')}")
    return "\n".join(out)


def main() -> int:
    args = sys.argv[1:]
    prod = Path(args[0])
    stills = Path(args[args.index("--stills") + 1]) if "--stills" in args else prod / "stills"
    out = Path(args[args.index("--out") + 1]) if "--out" in args else prod / "qa" / "animatic_contact_sheet.png"
    out.parent.mkdir(parents=True, exist_ok=True)

    timeline = json.loads((prod / "07_timeline.json").read_text())
    storyboard = json.loads((prod / "05_storyboard.json").read_text())
    script = json.loads((prod / "03_script.json").read_text())
    lines = {l["id"]: l for l in script["lines"]}
    sb_scenes = {s["id"]: s for s in storyboard["scenes"]}

    intent = ["# Contact sheet intent (send this WITH the sheet to any image reviewer)", "",
              "Tiles are labelled with the scene id. Judge each tile against ITS intent below; "
              "elements named in the intent are deliberate.", ""]
    with tempfile.TemporaryDirectory() as tmp:
        tiles = []
        for i, scene in enumerate(timeline["scenes"]):
            sid, tpl = scene["id"], scene["template"]
            src = stills / f"{sid}.png"
            if not src.exists():
                print(f"missing still {src}", file=sys.stderr)
                return 1
            tile = Path(tmp) / f"{i:03d}.png"
            label = esc(f"{sid}  {tpl}")
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src), "-vf",
                            f"scale=270:480,drawtext=text='{label}':x=6:y=6:fontsize=20:"
                            "fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=4",
                            "-frames:v", "1", str(tile)], check=True)
            tiles.append(tile)
            intent.append(scene_intent(scene, sb_scenes.get(sid), lines))
        cols = 6
        rows = -(-len(tiles) // cols)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate", "1", "-i",
                        str(Path(tmp) / "%03d.png"), "-vf",
                        f"tile={cols}x{rows}:padding=6:color=0x0F1317", "-frames:v", "1", str(out)],
                       check=True)
    (out.parent / "sheet_intent.md").write_text("\n".join(intent) + "\n")
    print(f"wrote {out} ({len(tiles)} tiles) and {out.parent / 'sheet_intent.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

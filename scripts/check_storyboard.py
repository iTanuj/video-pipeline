#!/usr/bin/env python3
"""Deterministic stage-5 acceptance for productions/<slug>/05_storyboard.json (format v2).

Usage: check_storyboard.py <production-dir> [--storyboard PATH] [--script PATH]
       [--sfx-catalog PATH]
Checks: schema v2; templates exist (or are declared in needs_new[]); every script line in exactly one
scene, in order; only the last scene has `end`; anchor/sfx words are spoken in their line;
sfx files exist; caption zone switches <= 3; no two adjacent scenes share template+subject_rect.
Each check prints its id. A deliberate still hold (`qa.hold_reason`) is allowed on a long-form film: at
most 2 held scenes, each <= 5.0 s, landscape only - otherwise it fails.
Long-form (`"format": "landscape"`) adds the rules from harness/stages/05_storyboard.md: a string
props.setup on every scene, measured scene time <= 9.0 s, no repeated composition and no adjacent
scene on the same setup, >= 3 setups per template that carries > 20 s, 36-55 scenes, a subject_rect
inside 1920x1080 and above the low caption band, and <= 8 caption zone switches.
Sound plan (knowledge/SOUND_DESIGN.md): sfx_id resolves in assets/sfx/catalog.json; a scene carries
`bed` or `silence`, never both; a scene's cues are not all foreground; and, once the film uses `role`
(opt-in), every scene with cues declares roles and every scene carries a cue, bed or silence.
If <prod>/06_audio/timing.json exists (run `studio voice <slug>` BEFORE stage 5) scene lengths are
measured: < 1.0 s FAILS (the timeline build rejects it), < 1.3 s warns. The last scene is exempt
(its length comes from `end`).
Each check prints its id. Exit 0 = ACCEPT_OK.
"""
import json
import re
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
SFX_CATALOG = ROOT / "assets/sfx/catalog.json"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from studio import formats  # noqa: E402


def norm(w: str) -> str:
    return re.sub(r"[^a-z']", "", w.lower())


def anchors_in(scene: dict):
    for k, a in (scene.get("anchors") or {}).items():
        yield f"anchors.{k}", a
    for i, c in enumerate(scene.get("sfx") or []):
        if isinstance(c.get("at"), dict):
            yield f"sfx[{i}].at", c["at"]


def caption_zone(zone, low_threshold: int) -> str:
    """Band for a caption zone: a string stays as-is, a numeric y maps by threshold."""
    if isinstance(zone, str):
        return zone
    return "low" if zone >= low_threshold else "high"


LANDSCAPE_MAX_SCENE = 9.0
LANDSCAPE_SCENES = (36, 55)
LANDSCAPE_ZONE_SWITCHES = 8
SUBJECT_CAPTION_FLOOR = 910

# Deliberate still holds (studio/qa.py `still_hold_*`): only a long-form film
# may freeze a few scenes on purpose, and only after the user approves them.
HOLD_MAX_SCENES = 5
HOLD_MAX_SECONDS = 8.5
HOLD_REASON_MIN_CHARS = 15


def static_props(scene: dict) -> dict:
    """Scene props without the keys an anchor writes: those are timing, not composition."""
    written = {(p or "").split(".")[0] for p in (scene.get("anchors") or {})}
    return {k: v for k, v in (scene.get("props") or {}).items() if k not in written}


def _word_seconds(words: list[dict], lo: float, hi: float, word: str, edge: str):
    target = norm(word)
    for w in words:
        if lo - 0.01 <= w["s"] <= hi + 0.01 and norm(w["w"]) == target:
            return float(w["e"] if edge == "e" else w["s"])
    return None


def _anchor_seconds(spec: dict, scene: dict, seg: dict, words: list[dict],
                    starts: dict, ends: dict, depth: int = 0):
    """Absolute second an anchor points at, or None when it cannot be resolved here.
    Mirrors studio.timeline._resolve_one for the shapes a stage-5 file may use."""
    offset = float(spec.get("offset") or 0.0)
    edge = str(spec.get("edge") or "s")
    if "word" in spec and spec.get("line") in seg:
        t = _word_seconds(words, *seg[spec["line"]], spec["word"], edge)
        return None if t is None else t + offset
    if "line" in spec and spec["line"] in seg:
        return (seg[spec["line"]][0] if edge in ("s", "start") else seg[spec["line"]][1]) + offset
    if "scene" in spec and spec["scene"] in starts:
        t = starts[spec["scene"]] if edge in ("s", "start") else ends.get(spec["scene"])
        return None if t is None else t + offset
    if "from" in spec and depth < 4:
        inner = (scene.get("anchors") or {}).get(spec["from"])
        if isinstance(inner, dict):
            t = _anchor_seconds(inner, scene, seg, words, starts, ends, depth + 1)
            return None if t is None else t + offset
    return None


def measured_seconds(scenes: list[dict], timing: dict) -> dict[str, float]:
    """Screen time per scene id, measured from the voice timing (the timeline's own rule)."""
    seg = {k: (float(v[0]), float(v[1])) for k, v in timing["segment_times"].items()}
    words = timing.get("words") or []
    starts: dict[str, float] = {}
    for i, s in enumerate(scenes):
        first = (s.get("line_ids") or [None])[0]
        if i == 0:
            starts[s["id"]] = 0.0
        elif first in seg:
            starts[s["id"]] = seg[first][0]
    ends: dict[str, float] = {}
    for i, s in enumerate(scenes[:-1]):
        nxt = scenes[i + 1]["id"]
        if nxt in starts:
            ends[s["id"]] = starts[nxt]
    last = scenes[-1] if scenes else None
    if last and last["id"] in starts:
        end_spec = last.get("end") or {}
        anchor = end_spec.get("anchor")
        t = _anchor_seconds(anchor, last, seg, words, starts, ends) if isinstance(anchor, dict) else None
        if t is None:
            tail = [l for l in (last.get("line_ids") or []) if l in seg]
            t = seg[tail[-1]][1] if tail else None
        if t is not None:
            ends[last["id"]] = t + float(end_spec.get("hold") or 0.0)
    return {sid: ends[sid] - starts[sid] for sid in starts if sid in ends}


def sound_checks(scenes: list[dict], catalog_path: Path) -> tuple[list[str], list[str]]:
    """Sound-design checks (knowledge/SOUND_DESIGN.md). WARNs are opt-in: a film that never
    declares a cue `role` keeps exactly the pre-sound-plan result."""
    errs, warns = [], []
    ids: set[str] = set()
    if not catalog_path.is_file():
        errs.append(f"sfx_catalog: {catalog_path} not found")
    else:
        ids = {r["id"] for r in json.loads(catalog_path.read_text())}

    def cues_of(scene: dict) -> list[dict]:
        return [c for c in (scene.get("sfx") or []) if isinstance(c, dict)]

    opted_in = any(c.get("role") for s in scenes for c in cues_of(s))
    for s in scenes:
        cues = cues_of(s)
        bed, silence = s.get("bed") is not None, s.get("silence") is not None
        if bed and silence:
            errs.append(f"scene_bed {s['id']}: has both `bed` and `silence`; declare one")
        if len(cues) >= 3 and all(c.get("priority") == "foreground" for c in cues):
            errs.append(f"cue_hierarchy {s['id']}: {len(cues)} cues all foreground; "
                        "keep the story-carrying cue on top and mark the rest support/background")
        for i, c in enumerate(cues):
            sid = c.get("sfx_id")
            if sid is not None and catalog_path.is_file() and sid not in ids:
                errs.append(f"sfx_catalog {s['id']} sfx[{i}]: sfx_id {sid!r} is not in {catalog_path.name}")
            if c.get("role") == "foley" and not c.get("purpose"):
                warns.append(f"foley_purpose {s['id']} sfx[{i}]: foley without `purpose` (what moved, what it touched)")
        if opted_in and cues and not any(c.get("role") for c in cues):
            warns.append(f"sfx_role {s['id']}: it has cues and none declares a `role`")
        if opted_in and not cues and not bed and not silence:
            warns.append(f"scene_sound {s['id']}: no cue, no `bed`, no `silence`")
    return errs, warns


def gate_warnings(prod: Path) -> None:
    """One stderr line per changed/missing gate approval; silent when there is no gates.json."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from studio import gates

    gates.emit_warnings(ROOT, prod.name)


def main() -> int:
    args = sys.argv[1:]
    prod = Path(args[0])
    sb_path = Path(args[args.index("--storyboard") + 1]) if "--storyboard" in args else prod / "05_storyboard.json"
    sc_path = Path(args[args.index("--script") + 1]) if "--script" in args else prod / "03_script.json"
    cat_path = Path(args[args.index("--sfx-catalog") + 1]) if "--sfx-catalog" in args else SFX_CATALOG
    sb, script = json.loads(sb_path.read_text()), json.loads(sc_path.read_text())
    schema = json.loads((ROOT / "harness/schemas/storyboard.schema.json").read_text())
    errs, warns = [], []

    v2 = {"$ref": "#/definitions/v2", "definitions": schema["definitions"]}
    for e in jsonschema.Draft7Validator(v2).iter_errors(sb):
        errs.append(f"schema: {'/'.join(map(str, e.path))}: {e.message}")
    if sb.get("version") != 2:
        errs.append("version must be 2")

    registry = (ROOT / "render/src/templates/index.ts").read_text()
    known = set(re.findall(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:", registry, re.M))
    declared = {n.get("template") if isinstance(n, dict) else n for n in sb.get("needs_new", [])}
    scenes = sb.get("scenes", [])
    lines = {l["id"]: l for l in script["lines"]}
    order = [l["id"] for l in script["lines"]]

    seen: list[str] = []
    warned_new: set[str] = set()
    prev_zone, switches = None, 0
    is_landscape = sb.get("format") == "landscape"
    low_threshold = formats.for_storyboard(sb).caption_low_threshold
    for i, s in enumerate(scenes):
        t = s.get("template")
        if t not in known:
            if t in declared:
                if t not in warned_new:  # once per template, not once per scene
                    warned_new.add(t)
                    warns.append(f"needs_new {t}: template declared, stage 6 must build it")
            else:
                errs.append(f"{s['id']}: template {t!r} does not exist and is not in needs_new[]")
        for lid in s.get("line_ids", []):
            if lid not in lines:
                errs.append(f"{s['id']}: line {lid} not in script")
            seen.append(lid)
        if ("end" in s) != (i == len(scenes) - 1):
            errs.append(f"{s['id']}: `end` must be on the last scene only")
        for where, a in anchors_in(s):
            if "line" in a and "word" in a:
                ln = lines.get(a["line"])
                words = [norm(w) for w in (ln["text"].split() if ln else [])]
                if norm(a["word"]) not in words:
                    errs.append(f"{s['id']} {where}: word {a['word']!r} is not spoken in {a['line']} {words}")
                if ln and a["line"] not in s.get("line_ids", []):
                    warns.append(f"{s['id']} {where}: anchor on {a['line']} outside this scene's lines")
        for c in s.get("sfx") or []:
            if not any((ROOT / "render/public/sfx" / f"{c['src']}{x}").exists() for x in (".wav", ".mp3", ".ogg")):
                errs.append(f"{s['id']}: sfx {c['src']!r} not found in render/public/sfx")
        z = s.get("caption")
        zone = caption_zone(z, low_threshold)  # numeric y offsets map to a band
        if zone != "none":  # a caption-free scene is not a zone switch
            if prev_zone is not None and zone != prev_zone:
                switches += 1
            prev_zone = zone
        if i and scenes[i - 1].get("template") == t and \
                scenes[i - 1].get("qa", {}).get("subject_rect") == s.get("qa", {}).get("subject_rect"):
            errs.append(f"{s['id']}: same template and subject_rect as {scenes[i-1]['id']} (hard rule 2)")
        if not s.get("qa", {}).get("subject_rect"):
            errs.append(f"{s['id']}: no qa.subject_rect")
    s_errs, s_warns = sound_checks(scenes, cat_path)
    errs, warns = errs + s_errs, warns + s_warns
    timing = prod / "06_audio" / "timing.json"
    lengths: dict[str, float] = {}
    if timing.exists():
        st = json.loads(timing.read_text())
        starts = {k: v[0] for k, v in st["segment_times"].items()}
        lengths = measured_seconds(scenes, st)
        for i, s in enumerate(scenes[:-1]):
            if not s.get("line_ids") or not scenes[i + 1].get("line_ids"):
                continue
            a, b = starts.get(s["line_ids"][0]), starts.get(scenes[i + 1]["line_ids"][0])
            if a is None or b is None:
                continue
            d = b - a
            if d < 1.0:
                errs.append(f"{s['id']}: {d:.2f} s measured (< 1.0 s): merge with a neighbour")
            elif d < 1.3:
                warns.append(f"{s['id']}: {d:.2f} s measured (< 1.3 s): consider merging")
    else:
        warns.append("no 06_audio/timing.json: scene lengths unchecked (run `studio voice` first)")
    held = [s for s in scenes if isinstance((s.get("qa") or {}).get("hold_reason"), str)]
    if held:
        if not is_landscape:
            errs.append(f"still_hold: {len(held)} scene(s) carry qa.hold_reason on a portrait storyboard "
                        f"(holds are long-form only)")
        if len(held) > HOLD_MAX_SCENES:
            errs.append(f"still_hold: {len(held)} scenes held (max {HOLD_MAX_SCENES})")
        for s in held:
            reason = s["qa"]["hold_reason"].strip()
            if len(reason) < HOLD_REASON_MIN_CHARS:
                errs.append(f"still_hold {s['id']}: hold_reason is {len(reason)} chars "
                            f"(min {HOLD_REASON_MIN_CHARS}): say what the hold is for")
            d = lengths.get(s["id"])
            if d is not None and d > HOLD_MAX_SECONDS:
                errs.append(f"still_hold {s['id']}: {d:.2f} s measured (> {HOLD_MAX_SECONDS:.1f} s held)")
    if seen != order:
        missing = [l for l in order if l not in seen]
        dup = sorted({l for l in seen if seen.count(l) > 1})
        errs.append(f"line coverage/order wrong: missing {missing}, duplicated {dup}")
    if is_landscape:
        fmt = formats.for_storyboard(sb)
        # Long-form (harness/stages/05_storyboard.md): a setup is a real change of framing or scale.
        for s in scenes:
            setup = (s.get("props") or {}).get("setup")
            if not isinstance(setup, str) or not setup.strip():
                errs.append(f"setup_prop {s['id']}: landscape scenes need a string props.setup")
        for s in scenes:
            d = lengths.get(s["id"])
            if d is not None and d > LANDSCAPE_MAX_SCENE:
                errs.append(f"scene_long {s['id']}: {d:.2f} s measured (> {LANDSCAPE_MAX_SCENE:.1f} s)")
        seen_sig: dict[str, str] = {}
        for i, s in enumerate(scenes):
            setup = (s.get("props") or {}).get("setup")
            sig = json.dumps([s.get("template"), setup, static_props(s)], sort_keys=True)
            if sig in seen_sig:
                errs.append(f"composition_dup {s['id']}: same template+setup+state as {seen_sig[sig]}")
            else:
                seen_sig[sig] = s["id"]
            if i:
                prev = scenes[i - 1].get("props") or {}
                if scenes[i - 1].get("template") == s.get("template") and prev.get("setup") == setup:
                    errs.append(f"composition_adjacent {s['id']}: same template+setup as {scenes[i-1]['id']}")
        totals: dict[str, list] = {}
        for s in scenes:
            row = totals.setdefault(s.get("template"), [0.0, set()])
            row[0] += lengths.get(s["id"], 0.0)
            row[1].add(json.dumps((s.get("props") or {}).get("setup")))
        for tpl, (total, setups) in totals.items():
            if total > 20.0 and len(setups) < 3:
                errs.append(f"setup_spread {tpl}: {total:.1f} s on {len(setups)} setup(s), needs >= 3")
        carried, zones = "low", []
        for s in scenes:
            zone = caption_zone(s.get("caption", carried), fmt.caption_low_threshold)
            if zone != "none":  # a caption-free scene inherits the band around it
                carried = zone
            zones.append(carried)
        for s, zone in zip(scenes, zones):
            rect = (s.get("qa") or {}).get("subject_rect")
            if not isinstance(rect, list) or len(rect) != 4:
                continue
            x, y, w, h = rect
            if x < 0 or y < 0 or x + w > fmt.width or y + h > fmt.height:
                errs.append(f"subject_rect {s['id']}: {rect} not inside {fmt.width}x{fmt.height}")
            elif zone == "low" and y + h > SUBJECT_CAPTION_FLOOR:
                errs.append(f"subject_rect {s['id']}: bottom {y + h:.0f} under the low caption band "
                            f"(<= {SUBJECT_CAPTION_FLOOR})")
        if switches > LANDSCAPE_ZONE_SWITCHES:
            errs.append(f"{switches} caption zone switches (> {LANDSCAPE_ZONE_SWITCHES})")
        if not LANDSCAPE_SCENES[0] <= len(scenes) <= LANDSCAPE_SCENES[1]:
            warns.append(f"scene_count: {len(scenes)} scenes (landscape {LANDSCAPE_SCENES[0]}-{LANDSCAPE_SCENES[1]})")
    elif switches > 3:
        errs.append(f"{switches} caption zone switches (> 3)")
    if not is_landscape and not 17 <= len(scenes) <= 26:
        warns.append(f"{len(scenes)} scenes (usual 17-24)")

    print(f"{len(scenes)} scenes, {len(declared)} needs_new, {switches} zone switches")
    for w in warns:
        print("WARN", w)
    for e in errs:
        print("FAIL", e)
    gate_warnings(prod)
    if not errs:
        print("ACCEPT_OK")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())

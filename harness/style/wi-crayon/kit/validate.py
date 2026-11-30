#!/usr/bin/env python3
"""Check a wi-crayon kit scene list before it is rendered.

Usage: validate.py <scenes.json> [--callouts OUT.json] [--quiet]

Every name is checked against kit/catalog.json (the renderer reads the same file).
ERROR lines make it exit 1; render.sh refuses to render until they are gone.
WARN lines are printed for a human and do not fail.

What it catches: unknown names or keys, beats that do not tile the timeline,
the missing signature opener, a face or prop reaching into the caption band
(moves, expressions and camera zooms included), Stub in a Short (he is not
used), a callout without a target (or a target not in the beat), comedy doodles
covering the callout target, a reaction that does not match the line's feeling,
too long without a funny reaction, captions too long or too short to read,
labels over 3 words, and any em or en dash in on-screen text.

--callouts writes callouts.json in the film contract (harness/stages/05L_film.md):
a list of {"line", "text", "start", "end"}, one per callout ("line" only when the
beat names its narration line).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
CAT = json.loads((KIT / "catalog.json").read_text(encoding="utf-8"))
FR = CAT["frame"]
W, H = FR["w"], FR["h"]
BAND_TOP, BAND_BOT = FR["band"]
TITLE_BOTTOM = FR["title_bottom"]
HEAD_R = CAT["you_size"]["head_r"] * H  # px at scale 1
DASHES = {"–": "en dash", "—": "em dash", "‒": "figure dash", "―": "horizontal bar", "−": "minus sign"}
CAP_CHARS = 30  # a caption line at 76 px fits about 30 characters across 960 px

names = lambda d: [k for k in d if k != "_"]
EXPR, MOVES, SETTINGS, PROPS = CAT["expressions"], CAT["moves"], CAT["settings"], CAT["props"]
TARGETS, CAMERA, TRANS = CAT["targets"], CAT["camera"], CAT["transitions"]

BEAT_KEYS = {"t_start", "t_end", "setting", "variant", "feeling", "you", "sidekick", "props", "callout", "caption", "camera", "transition", "line", "note"}
YOU_KEYS = {"expression", "move", "move_at", "x", "y", "scale", "facing", "mods"}
PROP_KEYS = {"name", "x", "y", "scale", "anim"}
TOP_KEYS = {"title", "cover", "beats", "note"}
COVER_KEYS = {"lead", "words", "expression", "in_video"}


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warns: list[str] = []

    def err(self, where: str, msg: str):
        self.errors.append(f"ERROR {where}: {msg}")

    def warn(self, where: str, msg: str):
        self.warns.append(f"WARN  {where}: {msg}")


def suggest(name, options):
    import difflib
    close = difflib.get_close_matches(str(name), list(options), n=2)
    return f' (did you mean "{close[0]}"?)' if close else f" (choose from: {', '.join(options)})"


def dash_check(rep, where, label, text):
    for ch, nm in DASHES.items():
        if ch in str(text):
            rep.err(where, f'{label} "{text}" contains an {nm}; use a comma, a colon or a full stop')


def num(rep, where, obj, key, lo, hi, default=None, required=True):
    v = obj.get(key, default)
    if v is None:
        if required:
            rep.err(where, f'"{key}" is missing')
        return None
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not (lo <= v <= hi):
        rep.err(where, f'"{key}" must be a number from {lo} to {hi}, got {v!r}')
        return None
    return float(v)


def wrap_caption(c):
    """The caption as the renderer prints it: a list of one or two lines."""
    if isinstance(c, list):
        return [str(s) for s in c]
    c = str(c)
    if len(c) <= CAP_CHARS:
        return [c]
    w = c.split()
    best = None
    for i in range(1, len(w)):
        a, b = " ".join(w[:i]), " ".join(w[i:])
        m = max(len(a), len(b))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1] if best else [c]


def you_geom(b):
    """Head centre, radius and the box the head (with its move, expression and camera) can reach, in px."""
    y = b["you"]
    s = y.get("scale", 1)
    r = HEAD_R * s
    cx, cy = y["x"] * W, y["y"] * H
    mv = MOVES.get(y.get("move", "idle"), MOVES["idle"])
    ex = EXPR.get(y.get("expression"), EXPR["neutral"])
    box = [cx - r * (1.25 + mv["spread"]), cy - r * (1.5 + mv["rise"]), cx + r * (1.25 + mv["spread"]), cy + r * (1 + ex["below"] + mv["drop"])]
    return cx, cy, r, box


def cam_points(b, pts, anchor):
    """Each point at the start and end of the beat's camera move (zoom about the anchor, or a slide)."""
    mv = (b.get("camera") or {}).get("move", "hold")
    c = CAMERA.get(mv, CAMERA["hold"])
    out = []
    for (x, y) in pts:
        out.append((x, y))
        if mv in ("push-in", "pull-out"):
            z = c["zoom"]
            out.append((anchor[0] + (x - anchor[0]) * z, anchor[1] + (y - anchor[1]) * z))
        elif mv == "rise":
            out.append((x, y + c["shift_y"] * H))
        elif mv in ("truck-left", "truck-right"):
            out.append((x + (1 if mv == "truck-left" else -1) * c["shift_x"] * W, y))
    return out


def box_band(box):
    return box[3] > BAND_TOP and box[1] < BAND_BOT


def inside(pt, box):
    return box[0] <= pt[0] <= box[2] and box[1] <= pt[1] <= box[3]


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def check(scenes, rep: Report):
    if not isinstance(scenes, dict):
        rep.err("file", "the scene list must be a JSON object with \"cover\" and \"beats\"")
        return
    for k in scenes:
        if k not in TOP_KEYS:
            rep.err("file", f'unknown top-level key "{k}"{suggest(k, TOP_KEYS)}')
    cover = scenes.get("cover")
    if not isinstance(cover, dict) or not str(cover.get("words", "")).strip():
        rep.err("cover", 'needs {"words": "the subject words, e.g. BREATHE UNDERWATER?", "expression": "..."}: the cover must name the subject')
        cover = cover if isinstance(cover, dict) else {}
    for k in cover:
        if k not in COVER_KEYS:
            rep.err("cover", f'unknown key "{k}"{suggest(k, COVER_KEYS)}')
    if cover.get("expression") not in EXPR:
        rep.err("cover", f'"expression" {cover.get("expression")!r} is not a kit expression{suggest(cover.get("expression"), EXPR)}')
    for key in ("lead", "words"):
        if key in cover:
            dash_check(rep, "cover", key, cover[key])
    if len(str(cover.get("words", "")).split()) > 4:
        rep.warn("cover", "more than 4 subject words will not read at 180 px wide; keep it to the subject")
    if "title" in scenes:
        dash_check(rep, "title", "title", scenes["title"])

    beats = scenes.get("beats")
    if not isinstance(beats, list) or not beats:
        rep.err("beats", "needs a non-empty list of beats")
        return

    prev_end = 0.0
    events = []  # times of funny reactions
    last_expr = last_move = None
    cap_runs = []  # [caption text, start, end]
    low = []       # beats whose feet reach past the band's top edge (allowed, reported once)
    for i, b in enumerate(beats):
        ts, te = b.get("t_start"), b.get("t_end")
        where = f"beat {i + 1}" + (f" ({ts}-{te} s)" if isinstance(ts, (int, float)) and isinstance(te, (int, float)) else "")
        if not isinstance(b, dict):
            rep.err(where, "a beat must be an object")
            continue
        for k in b:
            if k not in BEAT_KEYS:
                rep.err(where, f'unknown key "{k}"{suggest(k, BEAT_KEYS)}')
        if not isinstance(ts, (int, float)) or not isinstance(te, (int, float)) or te <= ts:
            rep.err(where, '"t_start" and "t_end" must be numbers with t_end > t_start')
            continue
        if abs(ts - prev_end) > 1e-3:
            rep.err(where, f"starts at {ts} s but the beat before ends at {prev_end} s; beats must tile the timeline with no gap or overlap" + (" (the first beat starts at 0)" if i == 0 else ""))
        prev_end = te
        dur = te - ts
        if dur < 0.8:
            rep.warn(where, f"only {dur:.2f} s long; a beat under 0.8 s flickers")

        st = b.get("setting")
        if st not in SETTINGS:
            rep.err(where, f'"setting" {st!r} is not a kit setting{suggest(st, SETTINGS)}')
            floating = True
        else:
            floating = SETTINGS[st]["floating"]
            if b.get("variant") not in SETTINGS[st]["variants"]:
                rep.err(where, f'"variant" {b.get("variant")!r} is not a variant of {st}{suggest(b.get("variant"), SETTINGS[st]["variants"])}')
        tr = b.get("transition", "cut")
        if tr not in TRANS:
            rep.err(where, f'"transition" {tr!r} is not a kit transition{suggest(tr, names(TRANS))}')
        elif i == 0 and tr != "cut":
            rep.err(where, "the first beat cannot have a transition into it")
        cam = b.get("camera", {"move": "hold"})
        if not isinstance(cam, dict) or cam.get("move", "hold") not in CAMERA or set(cam) - {"move"}:
            rep.err(where, f'"camera" must be {{"move": one of {", ".join(names(CAMERA))}}}')
            b["camera"] = {"move": "hold"}
        if "line" in b and not isinstance(b["line"], str):
            rep.err(where, '"line" is the narration line id, a string such as "L4"')

        # you
        y = b.get("you")
        if not isinstance(y, dict):
            rep.err(where, '"you" is missing: you are in every beat (place yourself off-screen only by choosing another shot)')
            continue
        for k in y:
            if k not in YOU_KEYS:
                rep.err(where, f'unknown key "you.{k}"{suggest(k, YOU_KEYS)}')
        ex, mv = y.get("expression"), y.get("move", "idle")
        if ex not in EXPR:
            rep.err(where, f'"you.expression" {ex!r} is not a kit expression{suggest(ex, EXPR)}')
        if mv not in MOVES or mv == "_":
            rep.err(where, f'"you.move" {mv!r} is not a kit move{suggest(mv, names(MOVES))}')
            mv = "idle"
        x_ok = num(rep, where, y, "x", 0, 1)
        y_ok = num(rep, where, y, "y", 0, 1)
        sc = num(rep, where, y, "scale", CAT["you_size"]["scale_min"], CAT["you_size"]["scale_max"], default=1)
        ma = num(rep, where, y, "move_at", 0, dur, default=0, required=False) or 0
        if y.get("facing", "front") not in ("front", "left", "right"):
            rep.err(where, f'"you.facing" must be front, left or right, got {y.get("facing")!r}')
        mods = y.get("mods", [])
        if not isinstance(mods, list) or any(m not in CAT["mods"] for m in mods):
            rep.err(where, f'"you.mods" must be a list from: {", ".join(names(CAT["mods"]))}')
            mods = []
        if mv == "swim" and not floating:
            rep.warn(where, f"swim in {st} (a grounded setting); use walk or sneaky-tiptoe there")
        if mv == CAT["opener"] and i > 0:
            rep.err(where, f"{CAT['opener']} is the signature opener: only the first beat, at 0 s")
        if i == 0:
            if mv != CAT["opener"] or ma > 0:
                rep.err(where, f'the first beat must open with you.move "{CAT["opener"]}" at 0 s (the channel\'s signature, in the first second)')
            if dur < MOVES[CAT["opener"]]["dur"]:
                rep.err(where, f"the opener needs {MOVES[CAT['opener']]['dur']} s; make the first beat at least that long")

        # feeling must match the expression
        fe = b.get("feeling")
        if fe not in CAT["feelings"]:
            rep.err(where, f'"feeling" {fe!r} must name the line\'s feeling, one of: {", ".join(CAT["feelings"])}')
        elif ex in EXPR and fe not in EXPR[ex]["feelings"]:
            fits = [k for k, v in EXPR.items() if fe in v["feelings"]]
            rep.err(where, f'expression "{ex}" does not match the feeling "{fe}"; for {fe} use {", ".join(fits)}')

        # funny reaction events (a new funny face, a funny move)
        t_move = ts + ma
        if ex in EXPR and EXPR[ex]["funny"] and ex != last_expr:
            events.append(ts)
        if MOVES[mv]["funny"] and (mv != last_move or not MOVES[mv]["loop"]):
            events.append(t_move)
        last_expr, last_move = ex, mv

        if x_ok is None or y_ok is None or sc is None or ex not in EXPR:
            continue
        cx, cy, r, hbox = you_geom(b)
        side = -1 if y.get("facing") == "left" else 1

        # callout target point
        co = b.get("callout")
        tgt = None
        tname = None
        props = b.get("props", []) or []
        if co is not None:
            if not isinstance(co, dict) or set(co) - {"target", "label"}:
                rep.err(where, '"callout" must be {"target": ..., "label": ...}')
                co = {}
            tname = co.get("target")
            label = str(co.get("label", "")).strip()
            if not tname:
                rep.err(where, "a callout without a target: name the exact part (you.gills, prop:clock ...)")
            elif tname.startswith("prop:"):
                pn = tname[5:]
                match = [p for p in props if isinstance(p, dict) and p.get("name") == pn]
                if not match:
                    rep.err(where, f'callout target "{tname}" is not among this beat\'s props; add {{"name": "{pn}", ...}} to props')
                elif pn in PROPS:
                    tgt = (match[0].get("x", 0.5) * W, match[0].get("y", 0.5) * H)
            elif tname == "sidekick":
                rep.err(where, "callout target sidekick: Stub is not used in Shorts")
            elif tname in TARGETS and tname != "_":
                need = TARGETS[tname].get("needs_mod")
                if need and need not in mods:
                    rep.err(where, f'callout target {tname} needs "{need}" in you.mods')
                tgt = (cx + side * TARGETS[tname]["dx"] * r, cy + TARGETS[tname]["dy"] * r)
            else:
                rep.err(where, f'callout target {tname!r} is unknown{suggest(tname, [t for t in TARGETS if t != "_"] + ["prop:<name>"])}')
            if not label:
                rep.err(where, 'the callout needs a "label" (1 to 3 words)')
            elif len(label.split()) > 3:
                rep.err(where, f'callout label "{label}" has {len(label.split())} words; at most 3')
            dash_check(rep, where, "callout label", label)
            if dur < 1.5:
                rep.warn(where, "a callout needs about 1.5 s to draw its ring and write its label")
            cap_words = " ".join(wrap_caption(b.get("caption", ""))).lower()
            prev_c = " ".join(wrap_caption(beats[i - 1].get("caption", ""))).lower() if i else ""
            stop = {"your", "the", "a", "an", "of", "you"}
            miss = [w for w in label.lower().split() if w not in stop and w.strip("?!.,") not in (cap_words + " " + prev_c)]
            if miss and b.get("caption"):
                rep.warn(where, f'label words not in the caption here or just before: {", ".join(miss)} (a label must repeat words the narration says)')

        anchor = tgt if (tgt and (b.get("camera") or {}).get("move") in ("push-in", "pull-out")) else (cx, cy)
        # your head and face never enter the band, at any moment of the move or the camera move
        hpts = cam_points(b, [(hbox[0], hbox[1]), (hbox[2], hbox[3]), (hbox[0], hbox[3]), (hbox[2], hbox[1])], anchor)
        lowest = max(p[1] for p in hpts)
        if lowest > BAND_TOP:
            what = f'with "{mv}" and "{ex}"' + (f' and camera {b["camera"]["move"]}' if b.get("camera", {}).get("move", "hold") != "hold" else "")
            rep.err(where, f"your face reaches y={lowest:.0f} px, into the caption band (starts {BAND_TOP}) {what}; raise you.y or lower you.scale")
        top = min(p[1] for p in hpts)
        reach = max(1.5 + MOVES[mv]["rise"], MOVES[mv].get("fx_up", 0))  # the opener's flying eyebrow needs paper above your head
        if i == 0 and cover.get("in_video", True) and cy - r * reach < TITLE_BOTTOM:
            rep.err(where, f"in the first beat the title fills the top paper down to y={TITLE_BOTTOM}; your hair (or the opener's flying eyebrow) reaches y={cy - r * reach:.0f}. Set you.y to at least {(TITLE_BOTTOM + r * reach) / H:.2f} or lower you.scale")
        elif top < 0:
            rep.warn(where, "the top of your head leaves the frame at some point")
        if min(p[0] for p in hpts) < -r or max(p[0] for p in hpts) > W + r:
            rep.warn(where, "your head leaves the side of the frame at some point")
        # feet cut by the band's top edge: allowed (you may stand low or fall), but say so
        feet = cy + CAT["you_size"]["feet"] * H * sc
        if feet > BAND_TOP - 20:
            low.append((where, feet))

        # the callout target must be visible, above the band, not under comedy
        if tgt:
            for (px, py) in cam_points(b, [tgt], anchor):
                if py > BAND_TOP - 60:
                    rep.err(where, f"callout target {tname} sits at y={py:.0f} px, in or too near the caption band; frame it higher")
                    break
                if not (40 <= px <= W - 40) or py < 40:
                    rep.err(where, f"callout target {tname} is off the frame at ({px:.0f}, {py:.0f})")
                    break
            fx = max(EXPR[ex]["fx"], MOVES[mv]["fx"])
            head_parts = {"you.head", "you.eyes", "you.ears", "you.mouth", "you.hair"}
            if tname in head_parts and fx >= 0.5:
                rep.err(where, f'comedy covers the callout target: "{ex}" / "{mv}" draws doodles round your head while the callout points at {tname}; use a calmer face or move for the callout beat')
            if tname in ("you.neck", "you.gills", "you.mouth") and EXPR[ex]["below"] > 0.5:
                rep.err(where, f'"{ex}" drops your jaw over {tname}; pick another expression for this callout')
            if tname and not tname.startswith("you.") and fx > 0 and math.hypot(tgt[0] - cx, tgt[1] - cy) < r * (1.3 + fx):
                rep.err(where, f"comedy doodles round your head ({ex} / {mv}) reach the callout target {tname}; move it further from you")

        # Stub is not used in Shorts (the rule is in KIT.md; the code is kept in catalog.json for long-form)
        if b.get("sidekick") is not None:
            rep.err(where, "Stub is not used in Shorts.")

        # props
        if not isinstance(props, list):
            rep.err(where, '"props" must be a list')
            props = []
        if len(props) > 3:
            rep.warn(where, f"{len(props)} props in one beat; one or two read better")
        for j, p in enumerate(props):
            pw = f"{where} prop {j + 1}"
            if not isinstance(p, dict):
                rep.err(pw, "must be an object")
                continue
            for k in p:
                if k not in PROP_KEYS:
                    rep.err(pw, f'unknown key "{k}"{suggest(k, PROP_KEYS)}')
            pn = p.get("name")
            if pn not in PROPS or pn == "_":
                rep.err(pw, f'"name" {pn!r} is not a kit prop{suggest(pn, names(PROPS))}')
                continue
            if p.get("anim", "none") not in CAT["prop_anims"]:
                rep.err(pw, f'"anim" {p.get("anim")!r} is unknown{suggest(p.get("anim"), CAT["prop_anims"])}')
            px, py = num(rep, pw, p, "x", 0, 1), num(rep, pw, p, "y", 0, 1)
            ps = num(rep, pw, p, "scale", 0.3, 4, default=1)
            if px is None or py is None or ps is None:
                continue
            ph = PROPS[pn]["h"] * H * ps
            pwid = ph * PROPS[pn]["aspect"]
            pb = [px * W - pwid / 2, py * H - ph / 2, px * W + pwid / 2, py * H + ph / 2]
            if any(q[1] > BAND_TOP for q in cam_points(b, [(pb[0], pb[3]), (pb[2], pb[3])], anchor)):
                rep.err(pw, f"{pn} reaches into the caption band (its bottom at y={pb[3]:.0f}); raise it or make it smaller")
            if tgt and tname != f"prop:{pn}" and inside(tgt, pb):
                rep.err(pw, f"{pn} covers the callout target {tname}")
            if overlap(pb, [cx - r, cy - r, cx + r, cy + r]):
                rep.warn(pw, f"{pn} overlaps your face")

        # caption
        cap = b.get("caption")
        if cap is not None:
            lines = wrap_caption(cap)
            if isinstance(cap, list) and not (1 <= len(cap) <= 2):
                rep.err(where, "a caption is one or two lines")
            for ln in lines:
                dash_check(rep, where, "caption", ln)
                if len(ln) > CAP_CHARS:
                    rep.err(where, f'caption line "{ln}" is {len(ln)} characters; at most {CAP_CHARS} per line, two lines (split it or shorten it)')
            if len(lines) > 2:
                rep.err(where, "a caption is at most two lines")
            text = " ".join(lines)
            if cap_runs and cap_runs[-1][0] == text and abs(cap_runs[-1][2] - ts) < 1e-3:
                cap_runs[-1][2] = te
            else:
                cap_runs.append([text, ts, te, where])
        else:
            cap_runs.append([None, ts, te, where])

    total = prev_end
    if total > 60.5:
        rep.err("timeline", f"{total:.1f} s is longer than a 60 s Short")
    elif total < 15:
        rep.err("timeline", f"{total:.1f} s is too short for a Short")
    elif not (45 <= total <= 60):
        rep.warn("timeline", f"{total:.1f} s; the lane's Shorts run 45-60 s")
    for text, a, bnd, where in cap_runs:
        if text is None:
            continue
        need = max(1.8, len(text.split()) / 3 + 0.6)
        if bnd - a + 1e-6 < need:
            rep.err(where, f'caption "{text}" shows for {bnd - a:.1f} s but needs {need:.1f} s to read ({len(text.split())} words); lengthen the beat or cut words')
    # funny reaction cadence
    marks = sorted(set([0.0] + [round(e, 3) for e in events] + [total]))
    for a, c in zip(marks, marks[1:]):
        gap = c - a
        if gap > 8.0 + 1e-6:
            rep.err("comedy", f"no funny reaction from {a:.1f} s to {c:.1f} s ({gap:.1f} s); add one at least every 6-8 s (a new funny expression or a funny move)")
        elif gap > 6.0 + 1e-6:
            rep.warn("comedy", f"{gap:.1f} s without a funny reaction ({a:.1f}-{c:.1f} s); 6 s or less keeps it alive")
    # feet cut by the band's top edge is allowed; one line says which beats, so it is a choice, not an accident
    if low:
        n = len(low)
        rep.warn("band", f"{n} beat{'' if n == 1 else 's'} stand low enough that the band's top edge cuts your feet (" + ", ".join(f"beat {w.split()[1]} at y={f:.0f}" for w, f in low) + f"); the band starts at {BAND_TOP}. Allowed: the paper below the band is blank anyway")


def callouts(scenes):
    out = []
    for b in scenes.get("beats", []):
        co = b.get("callout")
        if not co:
            continue
        item = {}
        if b.get("line"):
            item["line"] = b["line"]
        item.update({"text": co.get("label", ""), "start": round(b["t_start"] + 0.1, 3), "end": b["t_end"]})
        out.append(item)
    return out


def main(argv):
    args = list(argv)
    if not args or args[0].startswith("-"):
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    path = Path(args[0])
    rep = Report()
    try:
        scenes = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"ERROR file: {path} not found")
        return 1
    except ValueError as e:
        print(f"ERROR file: {path} is not valid JSON ({e})")
        return 1
    check(scenes, rep)
    for line in rep.errors + rep.warns:
        print(line)
    if rep.errors:
        print(f"SCENES_FAIL {len(rep.errors)} error(s), {len(rep.warns)} warning(s). Fix every ERROR; render.sh will not render this list.")
        return 1
    if "--callouts" in args:
        out = Path(args[args.index("--callouts") + 1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(callouts(scenes), indent=1) + "\n", encoding="utf-8")
    if "--quiet" not in args:
        n = len(scenes["beats"])
        print(f"SCENES_OK {n} beats, {scenes['beats'][-1]['t_end']:.1f} s" + (f", {len(rep.warns)} warning(s) to review" if rep.warns else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

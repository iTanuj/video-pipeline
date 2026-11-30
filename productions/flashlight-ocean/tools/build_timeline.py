"""Build 07_timeline.json from the paragraph-mode voice timing (06_audio/timing_p2.json), the script and the scene props.
Run from anywhere: python3 tools/build_timeline.py  (needs the repo .venv for studio.captions)."""
import json, re, shutil, subprocess, sys
from pathlib import Path
P = Path(__file__).resolve().parents[1]
ROOT = P.parents[1]
sys.path.insert(0, str(ROOT))
from studio.captions import caption_lines

T = json.load(open(P / "06_audio/timing_p2.json"))
script = json.load(open(P / "03_script.json"))
seg = {k: tuple(v) for k, v in T["segment_times"].items()}
words = T["words"]
ids = [l["id"] for l in script["lines"]]
HOLD_END = 0.4

# normalise the voice alone (Tier 0) and publish it for the render
A = P / "06_audio"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(A / "voice.wav"), "-af", "loudnorm=I=-16:TP=-1.5:LRA=7", "-ar", "48000", str(A / "voice_final.wav")], check=True)
shutil.copy(A / "voice_final.wav", ROOT / "render/public/flashlight-ocean/voice.wav")

def wt(lid, word, which="s"):
    s0, e0 = seg[lid]
    for w in words:
        if s0 - 0.01 <= w["s"] <= e0 + 0.01 and re.sub(r"[^a-z']", "", w["w"].lower()) == word:
            return w[which]
    raise KeyError((lid, word))

# scene -> lines (first line starts the scene; the scene ends where the next scene's first line starts)
scene_lines = [("S01", ["L01"]), ("S02", ["L02"]), ("S03", ["L03"]), ("S04", ["L04"]), ("S05", ["L05"]), ("S06", ["L06"]), ("S07", ["L07"]),
               ("S08", ["L08"]), ("S09", ["L09"]), ("S10", ["L10"]), ("S11", ["L11"]), ("S12", ["L12"]), ("S13", ["L13"]), ("S14", ["L14"]),
               ("S15", ["L15"]), ("S16", ["L16"]), ("S17", ["L17", "L18"]), ("S18", ["L19"]), ("S19", ["L20"])]
start = {sid: (0.0 if sid == "S01" else seg[ls[0]][0]) for sid, ls in scene_lines}
order = [s for s, _ in scene_lines]
l20 = "L20"
head_at = wt(l20, "bright") - start["S19"] - 0.1
off_at = head_at + 1.6
end_total = round(start["S19"] + off_at + HOLD_END, 3)
end = {sid: (start[order[i + 1]] if i + 1 < len(order) else end_total) for i, sid in enumerate(order)}
rel = lambda sid, lid, word: round(wt(lid, word) - start[sid], 3)
dur = lambda sid: end[sid] - start[sid]

props = {}
props["S01"] = {"igniteAt": 0.35, "mood": ["calm", "shocked"], "titleHold": min(1.7, dur("S01") - 0.2)}
t_snow = rel("S02", "L02", "snow"); t_not = rel("S02", "L02", "nothing")
props["S02"] = {"lens": [230, 1500], "spread": 22, "range": 1500, "zoom": [1, 1.05], "zoomAbout": [700, 800],
    "aimKeys": [[0, 38], [round(max(1, t_not - 2.0), 2), 32], [round(t_not - 0.2, 2), 30], [round(t_not + 0.5, 2), -14]],
    "zoomKeys": [[0, 1.0], [round(t_snow, 2), 1.35], [round(t_not - 0.2, 2), 1.35], [round(dur("S02"), 2), 1.05]],
    "snowSpeed": 90, "macro": {"dist": 900, "r": 170, "driftPerSecond": 22, "spin": 26, "sink": 40},
    "label": {"text": " ", "at": round(t_snow - 0.3, 2), "x": 540, "y": 0, "size": 1},
    "readout": {"unit": "M", "from": 0, "to": 3500, "over": 2.4}}
props["S03"] = {"scale": [0.62, 0.3], "mood": "calm"}
props["S04"] = {"lens": [800, 1500], "aim": [-20, -62], "spread": 17, "range": 1300, "zoom": [1.02, 1.12], "zoomAbout": [540, 900], "tremor": 2}
props["S05"] = {}
props["S06"] = {"subject": "sparks"}
props["S07"] = {"subject": "star_grows"}
st8 = rel("S08", "L08", "bolts")
props["S08"] = {"subject": "fish_flee", "startleAt": round(st8, 2), "reaction": {"mood": "shocked", "at": round(st8 + 0.4, 2), "dur": 1.3, "x": 200, "y": 420}}
bl9 = rel("S09", "L09", "flinch")
props["S09"] = {"subject": "grenadier", "blinkAt": round(bl9 - 0.15, 2), "reaction": {"mood": "offended", "at": round(bl9 + 0.1, 2), "dur": 1.3, "x": 200, "y": 330}}
props["S10"] = {"subject": "shrimp_swarm"}
props["S11"] = {"subject": "shrimp_vision", "flashAt": round(max(0.6, rel("S11", "L11", "blinded") - 0.05), 2)}
props["S12"] = {"mood": ["calm", "smug"], "filterAt": round(rel("S12", "L12", "red") - 0.1, 2), "scale": 1.4, "at": [440, 1180]}
props["S13"] = {"subject": "ghost_beam"}
props["S14"] = {"subject": "loosejaw_reveal", "reaction": {"mood": "worried", "at": 0.3, "dur": 1.2, "x": 880, "y": 560}}
props["S15"] = {"subject": "loosejaw_dual"}
sn = round(rel("S16", "L16", "coming") - 0.05, 2)
props["S16"] = {"subject": "loosejaw_strike", "snapAt": sn}
wh = round(rel("S17", "L17", "white") - 0.05, 2)
c0 = round(wt("L18", "you") - start["S17"] + 0.1, 2)
eyes = [(160, 420, 34, None), (420, 260, 28, None), (900, 820, 40, None), (930, 420, 30, "#FF3D52"), (110, 900, 48, None), (820, 260, 34, "#C8F59A"), (520, 210, 24, None), (960, 1180, 38, None)]
props["S17"] = {"lens": [250, 1520], "aimKeys": [[0, 18], [1.2, 30], [2.4, 16], [3.8, 28]], "spread": 16, "range": 1400, "zoom": [1.02, 1.2], "zoomAbout": [600, 800], "tremor": 6, "mode": "red", "filterOffAt": wh,
    "eyes": [dict({"x": x, "y": y, "size": s, "at": round(c0 + i * 0.22, 2)}, **({"color": col} if col else {})) for i, (x, y, s, col) in enumerate(eyes)]}
props["S18"] = {"zoomFrom": 6.5, "pullSeconds": round(min(1.6, dur("S18") - 0.4), 2), "mood": ["worried", "shocked"], "rings": 4}
props["S19"] = {"stars": 1, "headline": "Too bright.", "headlineAt": round(head_at, 2), "offAt": round(off_at, 2), "mood": "sheepish"}
RECT = {"S01": [100, 700, 880, 900], "S02": [380, 520, 500, 500], "S03": [380, 850, 320, 460], "S04": [0, 500, 820, 1000], "S05": [200, 500, 700, 800], "S06": [40, 480, 1000, 1000], "S07": [140, 500, 800, 800],
        "S08": [0, 1000, 700, 500], "S09": [100, 900, 800, 400], "S10": [100, 550, 900, 950], "S11": [0, 300, 1080, 1100], "S12": [200, 700, 500, 700], "S13": [120, 480, 840, 1000],
        "S14": [350, 1100, 730, 500], "S15": [0, 1050, 1080, 400], "S16": [100, 950, 900, 500], "S17": [150, 300, 900, 1200], "S18": [300, 800, 500, 700], "S19": [60, 200, 960, 1400]}
tpl = {"S01": "lens_closeup", "S02": "pov_beam", "S03": "wide_diver", "S04": "pov_beam", "S05": "flip_transition", "S12": "diver_moment", "S17": "pov_beam", "S18": "eyes_reveal", "S19": "end_card"}
zone = {"S02": 1180, "S04": "high", "S12": "high", "S13": "high", "S14": "high", "S15": "high", "S16": "high", "S17": "high", "S18": "high", "S19": "none"}
scenes = [{"id": sid, "template": tpl.get(sid, "creature_view" if sid not in tpl else tpl[sid]), "start": round(start[sid], 3), "end": round(end[sid], 3),
           "props": props[sid], "caption": zone.get(sid, "low"), "qa": {"subject_rect": RECT[sid]}} for sid in order]
S = {s["id"]: s for s in scenes}

# captions: script words snapped to Whisper timing, phrase-aware chunks, accent colour on one or two key words per line
EMPH = {"L02": ["snow"], "L03": ["sunlight"], "L05": ["eyes"], "L06": ["light"], "L07": ["blue"], "L08": ["bolts"], "L09": ["flinch"], "L10": ["faintest"], "L11": ["blinded"],
        "L12": ["red"], "L14": ["most"], "L15": ["searchlight"], "L16": ["never"], "L17": ["white"], "L19": ["saw"], "L20": ["bright"]}
cw = []
for w in words:
    lid = next((i for i in ids if seg[i][0] - 0.01 <= w["s"] <= seg[i][1] + 0.01), None)
    d = dict(w)
    if lid and re.sub(r"[^a-z']", "", w["w"].lower()) in EMPH.get(lid, []): d["emph"] = True
    cw.append(d)
caps = caption_lines(cw, segment_bounds=[seg[i] for i in ids])
# caption_lines rebuilds its words, so set the accent flags afterwards (about one per line)
for c in caps:
    for w in c["words"]:
        lid = next((i for i in ids if seg[i][0] - 0.01 <= w["s"] <= seg[i][1] + 0.01), None)
        if lid and re.sub(r"[^a-z']", "", w["w"].lower()) in EMPH.get(lid, []): w["emph"] = True

# SFX cues re-anchored to the new timings so they land on the visual hits
cues = []
def cue(src, at, vol=0.7): cues.append({"src": f"sfx/{src}.wav", "at": round(at, 3), "volume": vol})
st = lambda sid, off: start[sid] + off
n5 = dur("S05")
cue("click", st("S01", 0.35), 0.9); cue("boom", st("S01", 0.35), 0.5); cue("whoosh", st("S01", 0.02), 0.3)
for i in range(6): cue("tick", st("S02", 0.15 + i * 0.38), 0.35)
cue("plip", st("S02", t_snow - 0.3), 0.5); cue("whoosh", st("S02", t_not), 0.4)
cue("swell", st("S03", 0.0), 0.35); cue("whoosh", st("S04", 0.3), 0.35)
cue("glint", st("S05", 0.12 * n5), 0.6); cue("boom", st("S05", 0.52 * n5), 0.8); cue("iris", st("S05", 0.7 * n5), 0.6)
cue("plip", st("S06", 0.02), 0.6)
for i, t0 in enumerate([0.9, 1.6, 2.3, 3.0, 3.7]):
    if t0 < dur("S06") - 0.2: cue(f"blip_{1 + i % 4}", st("S06", t0), 0.45)
cue("plip", st("S06", 1.72), 0.4)
cue("swell", st("S07", 0.1), 0.5); cue("glint", st("S07", min(2.0, dur("S07") - 0.5)), 0.4)
cue("pop", st("S08", st8), 0.6); cue("tail_snap", st("S08", st8 + 0.05), 0.8); cue("pop", st("S08", st8 + 0.4), 0.4)
cue("plip", st("S09", bl9 - 0.15 + 0.05), 0.5); cue("pop", st("S09", bl9 + 0.1), 0.4); cue("tick", st("S09", bl9 + 0.6), 0.5)
cue("crackle", st("S10", 0.3), 0.55); cue("glint", st("S10", 1.3), 0.6)
cue("glint", st("S11", 0.95), 0.7); cue("thud", st("S11", 1.3), 0.7)
cue("tick", st("S12", 0.1), 0.5); cue("click", st("S12", props["S12"]["filterAt"]), 0.9); cue("plip", st("S12", props["S12"]["filterAt"] + 0.4), 0.4)
cue("tick", st("S13", 1.1), 0.3)
cue("click", st("S14", 0.1), 0.7); cue("hum", st("S14", 0.15), 0.4); cue("pop", st("S14", 0.3), 0.4)
cue("hum", st("S15", 0.4), 0.3); cue("plip", st("S15", 2.4), 0.3); cue("plip", st("S15", 3.6), 0.3)
cue("tail_snap", st("S16", max(0.2, sn - 1.1)), 0.4); cue("jaw_snap", st("S16", sn), 0.9); cue("thud", st("S16", sn + 0.02), 0.6)
cue("white_switch", st("S17", wh), 0.9)
for i, e in enumerate(props["S17"]["eyes"]): cue(f"bell_{1 + i % 6}", st("S17", e["at"]), 0.5); cue("pop", st("S17", e["at"]), 0.25)
cue("riser", start["S18"] - 2.0, 0.7); cue("swell", st("S18", 0.0), 0.5)
cue("thud", st("S19", 0.47), 0.9); cue("sting", st("S19", 0.5), 0.6); cue("ding", st("S19", head_at + 0.3), 0.8); cue("click_off", st("S19", off_at), 1.0)
cues = sorted((c for c in cues if 0 <= c["at"] < end_total), key=lambda c: c["at"])
# duck the bed and music under each voice block
duck = [[round(b["start"], 3), round(b["end"] - 0.1, 3)] for b in T["blocks"]]
l = lambda lid: seg[lid][0]
total = end_total
music_plan = {
    "tracks": {"main": "assets/music/eyes-of-the-ocean/eyes_of_the_ocean.flac", "dark": "assets/music/eyes-of-the-ocean/dark_eyes_of_the_ocean_alternate.flac"},
    "crossfade": 1.5,
    "duck": {"under_voice_db": -10, "attack": 0.12, "release": 0.4},
    "sections": [
        # lonely, sparse opening: the track's own entry swell (src 4.0 s) lands as the narration starts
        {"id": "open", "track": "main", "from": 0.0, "to": round(start["S05"] - 0.2, 2), "src_offset": 2.0, "level_db": -4, "fade_in": 0.8, "fade_out": 0.3},
        # creature act: re-enters on the track's own phrase start (src 15.5 s)
        {"id": "creatures", "track": "main", "from": round(start["S06"] - 0.8, 2), "to": round(start["S12"], 2), "src_offset": 15.5, "level_db": 0, "fade_in": 0.5, "fade_out": 1.5},
        # red act: the dark alternate from its phrase start (src 30.5 s), low-passed
        {"id": "red", "track": "dark", "from": round(start["S12"] - 1.2, 2), "to": round(start["S17"], 2), "src_offset": 30.5, "level_db": -2, "lowpass_hz": 600, "fade_in": 1.5, "fade_out": 0.6},
        # build into the eyes reveal: the MAIN track from a different phrase (src 33 s), not layered with anything else
        {"id": "build", "track": "main", "from": round(start["S17"] - 0.3, 2), "to": round(start["S18"] + 0.6, 2), "src_offset": 33.0, "level_db": -2, "fade_in": 0.6, "fade_out": 0.25},
        # end card: a low pad (main, low-passed) that resolves into the loop click
        {"id": "resolve", "track": "main", "from": round(start["S18"] + 0.7, 2), "to": round(total - 0.1, 2), "src_offset": 60.0, "level_db": -9, "lowpass_hz": 800, "fade_in": 0.6, "fade_out": 0.4},
    ],
    "accents": [
        {"at": round(l("L05") - 0.35, 2), "type": "drop", "dur": 0.5},
        {"at": round(l("L14") - 0.2, 2), "type": "drop", "dur": 0.6},
        {"at": round(start["S17"] + 1.3, 2), "type": "swell", "dur": 2.0},
        {"at": round(l("L20") - 0.2, 2), "type": "drop", "dur": 0.4},
    ],
}
tl = {"version": 1, "fps": 30, "width": 1080, "height": 1920, "durationSeconds": end_total, "audio": {"src": "flashlight-ocean/voice.wav"},
      "scenes": scenes, "captions": caps, "sfx": cues,
      "bed": {"src": "sfx/ambience.mp3", "volume": 0.08, "open": 0.14, "duck": duck},
      "music": {"src": "music/stem.wav", "volume": 1.0, "open": 1.0, "duck": []}, "music_plan": music_plan}
json.dump(tl, open(P / "07_timeline.json", "w"), indent=1)
# music: run `studio music flashlight-ocean` after this (see tools/make_all.sh); the legacy assets/music/build_music.py is retired
tt = [0.0] + [c["at"] for c in cues] + [end_total]
print("duration", end_total, "| scenes", [(s["id"], round(s["end"] - s["start"], 2)) for s in scenes])
print("captions", len(caps), "| cues", len(cues), "| max cue gap", round(max(b - a for a, b in zip(tt, tt[1:])), 2))
for c in caps: print(round(c["start"], 2), round(c["end"], 2), "|", c["text"], "|", [w["w"] for w in c["words"] if w.get("emph")])

"""Part 1 creative pass: patch the CURRENT timeline (old voice timing) with the new scene props, SFX layer and music wiring.
Run from productions/flashlight-ocean: python3 tools/patch_part1.py  (reads tools/07_timeline_before_part1.json)."""
import json, subprocess, sys
from pathlib import Path
P = Path(__file__).resolve().parents[1]
tl = json.load(open(P / "tools/07_timeline_before_part1.json"))
S = {s["id"]: s for s in tl["scenes"]}
def setp(sid, **kw): S[sid]["props"].update(kw)

setp("S01", igniteAt=0.35, mood=["calm", "shocked"])
setp("S02", lens=[230, 1500], aimKeys=[[0, 38], [3.0, 32], [4.9, 30], [5.6, -14]], zoomKeys=[[0, 1.0], [3.6, 1.35], [4.9, 1.35], [6.83, 1.05]],
     zoomAbout=[700, 800], spread=22, range=1500, zoom=[1, 1.05],
     macro={"dist": 900, "r": 170, "driftPerSecond": 14, "spin": 8, "sink": 12},
     label={"text": "", "at": 3.6, "x": 0, "y": 0}, readout={"unit": "M", "from": 0, "to": 3500, "over": 2.4})
S["S02"]["props"].pop("label", None); setp("S02", label={"text": " ", "at": 3.6, "x": 540, "y": 0, "size": 1})
setp("S03", scale=[0.62, 0.3]); S["S03"]["props"].pop("readout", None)
setp("S07", text="BLUE ONLY")
setp("S08", reaction={"mood": "shocked", "at": 0.9, "dur": 1.3, "x": 200, "y": 420})
setp("S09", reaction={"mood": "offended", "at": 1.5, "dur": 1.3, "x": 200, "y": 330})
setp("S10", text="RIMICARIS EXOCULATA")
setp("S11", text="NATURE, 1999")
setp("S14", reaction={"mood": "worried", "at": 0.35, "dur": 1.2, "x": 880, "y": 420})
setp("S15", text="MALACOSTEUS NIGER")
setp("S17", mode="red", filterOffAt=0.25, blinkIn=True)
for sid in ("S15",): S[sid]["caption"] = "high"
# ending: cut the dead tail, click the flashlight OFF to black (loops into the first frame's click-ON)
s19 = S["S19"]
s19["end"] = round(s19["start"] + 2.75, 3)
s19["props"]["offAt"] = 2.2
tl["durationSeconds"] = s19["end"]
tl["captions"] = [c for c in tl["captions"] if c["start"] < s19["end"]]

st = lambda sid, off: round(S[sid]["start"] + off, 3)
cues = []
def cue(src, at, vol=0.7): cues.append({"src": f"sfx/{src}.wav", "at": round(at, 3), "volume": vol})
# S01 hook
cue("click", st("S01", 0.35), 0.9); cue("boom", st("S01", 0.35), 0.5); cue("whoosh", st("S01", 0.02), 0.3)
# S02 depth readout ticks, flake label ring, beam swinging off
for i in range(6): cue("tick", st("S02", 0.15 + i * 0.38), 0.35)
cue("plip", st("S02", 3.6), 0.5); cue("whoosh", st("S02", 5.0), 0.4)
# S03 / S04
cue("swell", st("S03", 0.0), 0.35); cue("whoosh", st("S04", 0.3), 0.35)
# S05 flip: glint when the beam hits the eye, boom into the pupil, iris cut
cue("glint", st("S05", 0.05), 0.6); cue("boom", st("S05", 0.45), 0.8); cue("iris", st("S05", 0.55), 0.6)
# S06 eye opens, bioluminescence bursts on a pitch ladder
cue("plip", st("S06", 0.02), 0.6)
for i, t0 in enumerate([0.9, 1.6, 2.3, 3.0, 3.7]): cue(f"blip_{1 + i % 4}", st("S06", t0), 0.45)
cue("plip", st("S06", 1.72), 0.4)
# S07 blown open
cue("swell", st("S07", 0.1), 0.5); cue("glint", st("S07", 2.0), 0.4)
# S08 startle, bolt, shocked bubble
cue("pop", st("S08", 0.5), 0.6); cue("tail_snap", st("S08", 0.55), 0.8); cue("pop", st("S08", 0.9), 0.4)
# S09 blink, fin flick, offended bubble
cue("plip", st("S09", 1.35), 0.5); cue("tick", st("S09", 1.9), 0.5); cue("pop", st("S09", 1.5), 0.4)
# S10 crackle, flare glint
cue("crackle", st("S10", 0.3), 0.55); cue("glint", st("S10", 1.3), 0.6)
# S11 dazzle then eye damaged
cue("glint", st("S11", 0.95), 0.7); cue("thud", st("S11", 1.3), 0.7)
# S12 squint, red switch
cue("tick", st("S12", 0.1), 0.5); cue("click", st("S12", S["S12"]["props"].get("filterAt", 0.6)), 0.9); cue("plip", st("S12", 1.0), 0.4)
# S13 quiet, a tiny tick as the fish passes through the ghost beam
cue("tick", st("S13", 1.1), 0.3)
# S14 loosejaw appears
cue("click", st("S14", 0.1), 0.7); cue("hum", st("S14", 0.15), 0.4); cue("pop", st("S14", 0.35), 0.4)
# S15 hum continues; fish passes
cue("hum", st("S15", 0.4), 0.3); cue("plip", st("S15", 2.4), 0.3)
# S16 jaw opens, then snaps
cue("tail_snap", st("S16", 0.5), 0.4); cue("jaw_snap", st("S16", 2.0), 0.9); cue("thud", st("S16", 2.02), 0.6)
# S17 white switch-back and eyes opening on a pitch ladder
cue("white_switch", st("S17", 0.25), 0.9)
for i, e in enumerate(S["S17"]["props"]["eyes"]): cue(f"bell_{1 + i % 6}", st("S17", e["at"]), 0.5); cue("pop", st("S17", e["at"]), 0.25)
cue("riser", S["S18"]["start"] - 2.0, 0.7)
# S18 pull-back (music cuts to silence on 'saw'), eyes pop
cue("swell", st("S18", 0.0), 0.5)
# S19 punchline: slam, sting, ding, click-off
cue("thud", st("S19", 0.47), 0.9); cue("sting", st("S19", 0.5), 0.6)
cue("ding", st("S19", s19["props"].get("headlineAt", 0.7) + 0.3), 0.8)
cue("click_off", st("S19", 2.2), 1.0)
cues = [c for c in cues if c["at"] < tl["durationSeconds"]]
cues.sort(key=lambda c: c["at"])
tl["sfx"] = cues
duck = tl["bed"]["duck"]
tl["bed"] = {"src": "sfx/ambience.mp3", "volume": 0.2, "open": 0.45, "duck": duck}
tl["music"] = {"src": "music/stem.mp3", "volume": 0.3, "open": 0.75, "duck": duck}
json.dump(tl, open(P / "07_timeline.json", "w"), indent=1)
subprocess.run([sys.executable, str(P.parents[1] / "assets/music/build_music.py"), str(P / "07_timeline.json"), str(P.parents[1] / "render/public/music/stem.mp3")], check=True)
# report gaps between cues (no 5 s window without a cue)
t = [0.0] + [c["at"] for c in cues] + [tl["durationSeconds"]]
print("max gap between cues:", round(max(b - a for a, b in zip(t, t[1:])), 2), "s;", len(cues), "cues")

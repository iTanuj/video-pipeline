"""Re-voice in Kokoro paragraph mode from 03_script.json blocks/pauses and save the timing for build_timeline.py."""
import json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[3]))
from pathlib import Path
from studio.voice import get_provider
P = Path(__file__).resolve().parents[1]
script = json.load(open(P / "03_script.json"))
segs = []
for l in script["lines"]:
    d = {"id": l["id"], "text": l["text"], "block": l["block"]}
    for k in ("pause_before", "pause_after"):
        if k in l: d[k] = l[k]
    segs.append(d)
r = get_provider("kokoro", voice="af_heart", mode="paragraph").synthesize(segs, P / "06_audio")
json.dump({"duration": r.duration, "segment_times": {k: list(v) for k, v in r.segment_times.items()}, "words": r.words, "raw_words": r.raw_words, "blocks": r.blocks}, open(P / "06_audio/timing_p2.json", "w"), indent=1)
print("duration", round(r.duration, 2))
for b in r.blocks: print("block", b["id"], round(b["start"], 2), round(b["end"], 2))
bl = r.blocks
print("gaps between blocks:", [(bl[i]["id"] + ">" + bl[i + 1]["id"], round(bl[i + 1]["start"] - bl[i]["end"], 2)) for i in range(len(bl) - 1)])
for k, v in r.segment_times.items(): print(k, [round(x, 2) for x in v])

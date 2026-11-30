"""Build the music stem for a timeline with ffmpeg (Tier 0). Usage: python3 build_music.py <07_timeline.json> <out.mp3>
Structure follows the timeline's scenes: sparse lonely music in the POV opening, silence just before the flip, the main track
for the creature act, the dark alternate low-passed to 600 Hz for the red act, a build into the eyes reveal, a hard cut to
silence on 'saw', and a quiet end. Source tracks are CC0 (see catalog.json)."""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
tl = json.load(open(sys.argv[1]))
out = Path(sys.argv[2])
S = {s["id"]: s for s in tl["scenes"]}
total = tl["durationSeconds"]
flip0 = S["S05"]["start"]
flip1 = S["S05"]["end"]
red0 = S["S12"]["start"]
red1 = S["S17"]["start"]
eyes0 = S["S17"]["start"]
cut = S["S18"]["start"] + 0.6
main = HERE / "eyes-of-the-ocean/eyes_of_the_ocean.flac"
dark = HERE / "eyes-of-the-ocean/dark_eyes_of_the_ocean_alternate.flac"
# gain curves (linear) over the programme timeline
a_gain = f"if(lt(t,{flip0-0.3}),0.55,if(lt(t,{flip1}),0,if(lt(t,{red0-0.2}),1,0)))"
d_gain = f"if(between(t,{red0-0.2},{red1}),0.9,0)"
b_gain = f"if(between(t,{eyes0},{cut}),0.5+0.7*(t-{eyes0})/({cut}-{eyes0}),if(gt(t,{cut}),0,0))"
fc = (
    f"[0:a]atrim=0:{total+2},asetpts=PTS-STARTPTS,volume='{a_gain}':eval=frame[a];"
    f"[1:a]atrim=20:{total+22},asetpts=PTS-STARTPTS,lowpass=f=600,volume='{d_gain}':eval=frame[d];"
    f"[0:a]atrim=30:{total+32},asetpts=PTS-STARTPTS,volume='{b_gain}':eval=frame[b];"
    f"[a][d][b]amix=inputs=3:normalize=0,afade=t=in:st=0:d=0.8,atrim=0:{total},aformat=sample_rates=48000:channel_layouts=stereo[o]"
)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(main), "-i", str(dark), "-filter_complex", fc, "-map", "[o]", "-b:a", "192k", str(out)], check=True)
print("music stem", out)

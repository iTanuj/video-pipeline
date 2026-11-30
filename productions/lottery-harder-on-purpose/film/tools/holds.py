"""Find holds (no visible change for >= 1.5 s at the QA's noise level, freezedetect n=0.003) in a rendered cut and
merge them into nudge.json: the page then pushes the camera in by 1% on every other beat inside each hold
(STYLE §6 'push into one module', the precise ease, on the beat). Run on the proxy: python3 tools/holds.py out/proxy.mp4"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v = sys.argv[1]; end_card = float(sys.argv[2]) if len(sys.argv) > 2 else 389.75
out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', v, '-vf', 'freezedetect=n=0.003:d=1.5', '-map', '0:v', '-f', 'null', '-'], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r'freeze_start: ([\d.]+)', out)]; du = [float(x) for x in re.findall(r'freeze_duration: ([\d.]+)', out)]
holds = [[round(a, 3), round(a + d, 3)] for a, d in zip(st, du) if a < end_card - 0.5]
if len(st) > len(du): holds += [[round(st[-1], 3), round(st[-1] + 9, 3)]] if st[-1] < end_card - 0.5 else []
p = os.path.join(HERE, 'nudge.json'); old = json.load(open(p)) if os.path.exists(p) else []
allw = sorted(old + holds)
json.dump(allw, open(p, 'w'), indent=0); print(len(holds), 'new holds;', len(allw), 'windows in nudge.json')
print(' '.join(f'{a:.2f}+{b - a:.2f}' for a, b in holds))

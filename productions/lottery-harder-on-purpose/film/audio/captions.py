"""Full-narration captions for YouTube CC: out/captions.srt from brief/words.json (measured word times).
One cue per phrase: a line is split at punctuation, then at <= 42 characters per row, two rows max; cues never overlap."""
import json, os, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(os.path.join(HERE, 'brief', 'words.json')))
lines = {}
for w in W: lines.setdefault(w['line'], []).append(w)
def fmt(s):
    ms = int(round(max(0, s) * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
cues = []
for lid in sorted(lines):
    ws = lines[lid]; phrases, cur = [], []
    for w in ws:
        cur.append(w)
        if re.search(r'[.,;:?!]$', w['w']): phrases.append(cur); cur = []
    if cur: phrases.append(cur)
    # long phrases split evenly by words so no row runs past 42 characters
    parts = []
    for ph in phrases:
        L = len(' '.join(x['w'] for x in ph)); k = max(1, -(-L // 80))
        n = len(ph); parts += [ph[i * n // k:(i + 1) * n // k] for i in range(k)]
    grp = []
    for ph in parts:
        if grp and len(' '.join(x['w'] for x in grp + ph)) > 80: cues.append(grp); grp = []
        grp = grp + ph
    if grp: cues.append(grp)
cues = [[g[0]['start'], g[-1]['end'], ' '.join(x['w'] for x in g)] for g in cues]
def rows(t):
    if len(t) <= 42: return t
    ws = t.split(' '); best = None
    for k in range(1, len(ws)):
        a, b = ' '.join(ws[:k]), ' '.join(ws[k:]); sc = max(len(a), len(b))
        if best is None or sc < best[0]: best = (sc, a + '\n' + b)
    return best[1]
out = []
for k, (a, b, t) in enumerate(cues):
    b = max(b + 0.25, a + 1.0)
    if k + 1 < len(cues): b = min(b, cues[k + 1][0] - 0.01)
    out.append(f"{k + 1}\n{fmt(a)} --> {fmt(b)}\n{rows(t)}\n")
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
open(os.path.join(HERE, 'out', 'captions.srt'), 'w').write('\n'.join(out)); print('captions.srt', len(out), 'cues')

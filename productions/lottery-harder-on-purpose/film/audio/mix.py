"""Film mix: narration (untouched, byte-derived from brief/narration.wav) + three CC0 music tracks laid out per the cue map
(TREATMENT.md §7) and ducked ~10 dB under the voice by a sidechain on the narration, + sparse procedural print/paper foley
driven by the page's sound events (out/events.json). Writes out/mix.wav (48 kHz stereo float) and out/stems_report.json.
Run: LIB=~/lemo-opuscar $LIB/.venv/bin/python audio/mix.py   (from the film folder)"""
import os, sys, json, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.environ.get('LIB', os.path.expanduser('~/lemo-opuscar')), 'core', 'audio'))
import sfx
import soundfile as sf

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SR = 48000
EVJ = json.load(open(os.path.join(HERE, 'out', 'events.json')))
DUR = EVJ['dur']; N = int(round(DUR * SR))
music = json.load(open(os.path.join(HERE, 'brief', 'music.json')))

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
def db(x): return 10 ** (x / 20)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x, axis=0)

# —— voice: the narration exactly as delivered (mono → centre), no processing ——
v, vsr = sf.read(os.path.join(HERE, 'brief', 'narration.wav'), dtype='float64')
assert vsr == SR, vsr
if v.ndim > 1: v = v.mean(1)
voice = np.zeros((N, 2)); n = min(N, len(v)); voice[:n, 0] = v[:n]; voice[:n, 1] = v[:n]

# —— music ——
TR = {k: load(os.path.join(ROOT, p)) for k, p in music['tracks'].items()}
LUFS = {'main': -14.0, 'lift': -12.1, 'calm': -11.2}          # measured (ebur128) on the source files
BED = -17.0                                                     # unducked bed level (LUFS); ducked = BED - 10
for k in TR: TR[k] *= db(BED - LUFS[k])
mus = np.zeros((N, 2))
def place(key, film_t0, film_t1, src_off=0.0, fade_in=0.02, fade_out=0.3, gain_db=0.0, lowpass=None, loop=True):
    a = int(film_t0 * SR); b = min(N, int(film_t1 * SR)); L = b - a
    src = TR[key]; o = int(src_off * SR); idx = (o + np.arange(L))
    idx = idx % len(src) if loop else np.clip(idx, 0, len(src) - 1)
    x = src[idx] * db(gain_db)
    if lowpass: x = lp(x, lowpass, 2)
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    if fi: x[:fi] *= np.linspace(0, 1, fi)[:, None]
    if fo: x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    mus[a:b] += x
# pass 1 (A+B): Tuesday Vibraphone from bar 0, open; B a touch lower so the hook section stays the brightest
place('main', 2.56, 46.25, 0.0, fade_out=0.0)
place('main', 46.25, 128.20, 46.25 - 2.56, fade_in=0.0, fade_out=0.25, gain_db=-1.0)
# C + D: lift from its downbeat, one seamless loop
place('lift', 128.20, 264.50, 0.0, fade_in=0.01, fade_out=0.35)
# E: calm, flattest
place('calm', 264.50, 330.20, 0.0, fade_in=0.01, fade_out=0.5)
# F pass 2: main from bar 0 again but darker (low-passed, lower) so the return doesn't read as a repeat; opens up at L61; hard stop on the downbeat at 374.30
place('main', 330.26, 348.36, 0.0, fade_in=0.01, fade_out=0.0, gain_db=-1.5, lowpass=2600)
place('main', 348.36, 374.30, 348.36 - 330.26, fade_in=0.0, fade_out=0.012, gain_db=-1.0, lowpass=5200)
# F end, pass 3: main from bar 32 (second half of the track) under "Same two dollars", fading over the end card
END = EVJ.get('end_at', 389.75)
place('main', 385.85, DUR, 64.04, fade_in=0.03, fade_out=DUR - (END + 2.5))

# sidechain duck: ~10 dB under the voice (attack 80 ms, release 450 ms)
fr = int(0.02 * SR); env = np.sqrt(uniform_filter1d(v[:N] ** 2 if len(v) >= N else np.pad(v, (0, N - len(v))) ** 2, fr))
act = (20 * np.log10(env + 1e-9) > -42).astype(float)
g = np.zeros(N); a_c, r_c = np.exp(-1 / (0.08 * SR)), np.exp(-1 / (0.45 * SR)); s = 0.0
step = 48   # compute at 1 kHz, then expand
small = act[::step]; gs = np.zeros(len(small)); a_s, r_s = a_c ** step, r_c ** step
for i, x in enumerate(small): s = a_s * s + (1 - a_s) * x if x > s else r_s * s + (1 - r_s) * x; gs[i] = s
g = np.repeat(gs, step)[:N]
mus *= db(-10 * g)[:, None]

# —— foley (procedural; dry, close, quiet) ——
rng = np.random.default_rng(11)
def env_ar(n, a, r): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)
def f_clack(): x = sfx.clack(0.8, 1.0); return lp(x, 4200, 2) * 0.9
def f_tap(): n = int(0.06 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * 190 * t) * 0.6 + sfx.lp(rng.standard_normal(n), 900) * 0.5) * env_ar(n, 0.002, 0.014)
def f_tick(): return lp(sfx.click(0.7, 1.0), 5000, 2) * 0.6
def f_knife(): n = int(0.07 * SR); return sfx.hp(rng.standard_normal(n), 2500) * env_ar(n, 0.001, 0.012) * 0.7
def f_paper():
    d = 0.32; n = int(d * SR); t = np.arange(n) / SR; x = sfx.bp(rng.standard_normal(n), 900, 5000)
    return x * np.sin(np.pi * t / d) ** 2 * 0.5
def f_pencil(d):
    d = max(0.2, min(d, 3.0)); n = int(d * SR); x = sfx.bp(rng.standard_normal(n), 2200, 7000)
    grain = uniform_filter1d((rng.random(n) > 0.9993).astype(float), int(0.012 * SR)) * 30 + 0.35
    e = np.minimum(1, np.arange(n) / (0.03 * SR)) * np.minimum(1, (n - np.arange(n)) / (0.05 * SR))
    return x * np.clip(grain, 0, 1.2) * e * 0.28
def f_sine(d):
    d = max(0.3, min(d, 1.6)); n = int(d * SR); t = np.arange(n) / SR; f = 520 * (1.5 ** (t / d))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 1.5 * 0.35
GAIN = {'clack': -27, 'tap': -31, 'tick': -31, 'knife': -30, 'paper': -30, 'pencil': -30, 'sine': -31}
fol = np.zeros((N, 2)); last = {}
for e in sorted(EVJ['ev'], key=lambda e: e['t']):
    ty, t = e['type'], e['t']
    if ty not in GAIN: continue
    if t - last.get(ty, -9) < (0.06 if ty in ('tap', 'tick', 'knife') else 0.2): continue
    last[ty] = t
    x = {'clack': f_clack, 'tap': f_tap, 'tick': f_tick, 'knife': f_knife, 'paper': f_paper}[ty]() if ty not in ('pencil', 'sine') else (f_pencil if ty == 'pencil' else f_sine)(e.get('d', 0.5))
    sfx.add(fol, sfx.norm(x) * db(GAIN[ty]) * 2, t, 1.0, pan=float(rng.uniform(-0.15, 0.15)))

mix = voice + mus + fol
pk = np.abs(mix).max()
if pk > 0.98: mix *= 0.98 / pk
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR, subtype='FLOAT')
sf.write(os.path.join(HERE, 'out', 'stem_music.wav'), mus.astype(np.float32), SR, subtype='FLOAT')
sf.write(os.path.join(HERE, 'out', 'stem_voice.wav'), voice.astype(np.float32), SR, subtype='FLOAT')
on = act[:N] > 0.5
vr = 10 * np.log10(np.mean(voice[on, 0] ** 2) + 1e-12); mr = 10 * np.log10(np.mean(mus[on].mean(1) ** 2) + 1e-12)
mo = 10 * np.log10(np.mean(mus[~on & (mus[:, 0] != 0)].mean(1) ** 2) + 1e-12)
rep = {'voice_rms_db_speech': round(vr, 1), 'music_rms_db_under_speech': round(mr, 1), 'voice_over_music_db': round(vr - mr, 1), 'music_rms_db_in_gaps': round(mo, 1)}
json.dump(rep, open(os.path.join(HERE, 'out', 'mix_report.json'), 'w'), indent=1)
print('mix.wav', round(DUR, 2), 's, peak', round(float(pk), 3), rep)

"""Sting sound (procedural, numpy/scipy + the library's core/audio/sfx.py helpers; no samples, no AI audio).
 (a) 0.30 s  triangle lands: a punchy wooden slab impact, low body, short, soft 4 ms attack (no click), low-passed.
 (b) 1.08 s  the bar comes down: a warm low "hmmm" (98 Hz + soft 2nd/3rd partials, slow vibrato), 0.15 s attack, gentle decay, low-passed.
 (c) 1.95 s  a very soft whoosh under the turn into the wordmark.
Each sound has ended before the next begins. Run: LIB=~/lemo-opuscar $LIB/.venv/bin/python sfx.py out.wav"""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.environ.get('LIB', os.path.expanduser('~/lemo-opuscar')), 'core', 'audio'))
import sfx
from scipy.io import wavfile
SR, D = sfx.SR, 3.95
def attack(n_s, d):   # raised-cosine fade-in (no transient click)
    n = int(d * SR); e = np.ones(n_s); k = min(n, n_s); e[:k] = 0.5 - 0.5 * np.cos(np.pi * np.arange(k) / k); return e
def tail(x, d=.05):
    n = int(d * SR); x[-n:] *= np.linspace(1, 0, n) ** 2; return x

def impact():
    L = .5; t = sfx.t_(L)
    f = 95 + 60 * np.exp(-t / .03)                                     # pitch drops fast: weight, not ping
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * sfx.env_exp(L, .10)
    wood = np.sin(2 * np.pi * 290 * t) * sfx.env_exp(L, .045) * .35 + np.sin(2 * np.pi * 520 * t) * sfx.env_exp(L, .025) * .12
    thud = sfx.lp(sfx.noise(L), 450) * sfx.env_exp(L, .018) * .9
    x = sfx.lp(body + wood + thud, 1600, 4) * attack(len(t), .004)
    return tail(sfx.norm(x))

def hum():
    L = .85; t = sfx.t_(L)
    f0 = 98 * (1 + .015 * np.clip((t - .15) / .45, 0, 1)) * (1 + .003 * np.sin(2 * np.pi * 4.5 * t))   # a slight lift as the lever tips
    ph = 2 * np.pi * np.cumsum(f0) / SR
    x = np.sin(ph) + .32 * np.sin(2 * ph) + .10 * np.sin(3 * ph)
    env = attack(len(t), .15) * np.exp(-np.clip(t - .15, 0, None) / .28)
    return tail(sfx.norm(sfx.lp(x * env, 600, 4)))

def whoosh():
    return tail(sfx.norm(sfx.lp(sfx.whoosh(d=.5), 2200, 4)))

buf = np.zeros((int(D * SR), 2))
sfx.add(buf, impact(), 0.30, 0.95)
sfx.add(buf, hum(), 1.08, 0.80)
sfx.add(buf, whoosh(), 1.95, 0.10)
buf = np.stack([sfx.limit(buf[:, c], .95) for c in (0, 1)], 1)
wavfile.write(sys.argv[1], SR, (np.clip(buf, -1, 1) * 32767).astype(np.int16)); print(sys.argv[1])

"""Narration sync: cross-correlate the delivered film's audio with brief/narration.wav at the hook, a chapter boundary and the last line."""
import subprocess, sys, numpy as np, soundfile as sf
f = sys.argv[1]; SR = 16000
a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
n = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'brief/narration.wav', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
for name, t in [('hook L01', 0.0), ('chapter C L24', 128.45), ('chapter F L58', 330.6), ('last line L68', 385.89)]:
    s0 = int(t * SR); seg = n[s0:s0 + 3 * SR]; win = a[max(0, s0 - SR // 2): s0 + 3 * SR + SR // 2]
    c = np.correlate(win, seg, 'valid'); lag = (np.argmax(c) - (s0 - max(0, s0 - SR // 2))) / SR
    print(f'{name:16s} offset {lag * 1000:+.1f} ms')

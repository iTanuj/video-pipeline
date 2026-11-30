"""Motion contact sheet (1920×1080): 4 frames from each style demo + 3 frames of the sting.
Run with the library's python: ~/lemo-opuscar/.venv/bin/python harness/style/lever-theory/tools/motion_sheet.py"""
import os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.dirname(os.path.dirname(HERE))
ROWS = [('lt-scams', f'{ST}/lt-scams/demo/demo.mp4', [1.0, 3.1, 8.3, 11.2], '30 fps'),
        ('lt-money', f'{ST}/lt-money/demo/demo.mp4', [1.0, 2.6, 4.6, 11.5], '24 fps'),
        ('lt-engineering', f'{ST}/lt-engineering/demo/demo.mp4', [2.4, 4.0, 7.8, 10.6], '24 fps'),
        ('sting', f'{ST}/lever-theory/sting/sting_silent.mp4', [0.30, 1.80, 3.80], '3.95 s')]
F = os.path.join(ST, 'lever-theory/fonts/Archivo.ttf')
f_lab, f_t = ImageFont.truetype(F, 22), ImageFont.truetype(F, 17)
for f in (f_lab, f_t):
    try: f.set_variation_by_axes([700, 100])
    except Exception: pass
W, H, LW, CW, CH, TOP, GAP = 1920, 1080, 180, 435, 242, 24, 4
S = Image.new('RGB', (W, H), (13, 16, 21)); d = ImageDraw.Draw(S)
tmp = tempfile.mkdtemp()
for r, (name, mp4, ts, note) in enumerate(ROWS):
    y = r * (TOP + CH + GAP) + TOP
    d.text((16, y + 8), name.upper(), font=f_lab if len(name) < 12 else f_t, fill=(243, 240, 234))
    d.text((16, y + 40), note, font=f_t, fill=(169, 165, 156))
    for c, t in enumerate(ts):
        png = os.path.join(tmp, f'{r}_{c}.png')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(t), '-i', mp4, '-frames:v', '1', png], check=True)
        x = LW + c * CW
        S.paste(Image.open(png).convert('RGB').resize((CW - 8, CH), Image.LANCZOS), (x, y))
        d.text((x + 2, y - 21), f'{t:.2f} s', font=f_t, fill=(243, 240, 234))   # time above the frame, never over it
out = os.path.join(ST, 'lever-theory/motion_sheet.png'); S.save(out); print(out, S.size)

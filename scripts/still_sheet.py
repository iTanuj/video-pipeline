import subprocess, sys, shutil, tempfile, os
FF = shutil.which("ffmpeg", path="/opt/homebrew/opt/ffmpeg-full/bin") or "ffmpeg"
d, out, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
tmp = tempfile.mkdtemp()
for i, s in enumerate(ids):
    subprocess.run([FF,"-y","-v","error","-i",f"{d}/{s}.png","-vf",f"scale=640:360,drawtext=text='{s}':fontcolor=white:fontsize=30:x=8:y=8:box=1:boxcolor=black@0.7",f"{tmp}/c_{i:03d}.png"],check=True)
rows = (len(ids)+2)//3
subprocess.run([FF,"-y","-v","error","-framerate","1","-i",f"{tmp}/c_%03d.png","-vf",f"tile=3x{rows}:padding=8:margin=8:color=white","-frames:v","1",out],check=True)
print(out)

import sys, time, subprocess
import numpy as np
import film as F

out = sys.argv[1]
crf = sys.argv[2] if len(sys.argv) > 2 else "19"
f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
f1 = int(sys.argv[4]) if len(sys.argv) > 4 else int(F.FPS * F.DUR)

cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(F.FPS), "-i", "-",
       "-c:v", "libx264", "-preset", "medium", "-crf", crf, "-pix_fmt", "yuv420p",
       "-profile:v", "high", "-x264-params", "keyint=60:min-keyint=60", out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
t0 = time.time()
for i in range(f0, f1):
    img = F.frame(i / F.FPS)
    p.stdin.write(np.asarray(img, np.uint8).tobytes())
p.stdin.close()
p.wait()
print(out, f"frames {f0}-{f1}", f"{time.time()-t0:.1f}s", "rc", p.returncode)

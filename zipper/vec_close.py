"""The answer: after the close-up, the wide shot with the seam closed, the caption
says what it says, and the film goes straight back to the frame it opened on.

There is no strain and no pull here. The load lives in the close-up; the ending's
only job is to say the answer once and get out. This scene draws through
vec_open.frame, so its last frame is the opening's first frame, pixel for pixel.

usage:
  python vec_close.py still T OUT.png
  python vec_close.py render OUT.mp4 [START END]
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vec_film as vf
import vec_open as op

SEAM = op.SEAM
W, H, FPS = op.W, op.H, op.FPS
DUR = 3.0
LANG = os.environ.get("CLOSE_LANG", "en")
INK = vf.INK
LATIN = op.LATIN
LANG_EN = ("The seam", "does not open.")
LANG_AR = ("الدرز", "لا ينفتح.")

T_CAP0, T_CAP1 = 0.20, 1.70      # the answer, held long enough to read
T_RET0, T_RET1 = 1.85, 3.0 - 1.0 / FPS   # a one-second run back, landing on the opening frame


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


# ---------------------------------------------------------------- caption
def caption(im, t):
    a = smooth((t - T_CAP0) / 0.22) * (1.0 - smooth((t - T_CAP1) / 0.22))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = LANG_EN if en else LANG_AR
    f = ImageFont.truetype(LATIN, 96) if en else vf.font(132)
    for i, txt in enumerate(lines):
        d.text((W // 2, (200 + i * 130) if en else (186 + i * 160)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=11, stroke_fill=INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- frame
def frame(t):
    if t < T_RET0:
        u = 0.0
    else:
        v = clamp((t - T_RET0) / (T_RET1 - T_RET0))
        # decelerating: the zip opens early and settles into the opening frame,
        # so the loop lands softly instead of snapping on its last two frames
        u = 1.0 - (1.0 - v) ** 2.4
    im = op.frame(5.0 * (1.0 - u), cap=False)
    return caption(im, t)


def render(out, a=None, b=None):
    a = 0 if a is None else a
    b = int(round(DUR * FPS)) if b is None else b
    n = b - a
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17",
           "-preset", "medium", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    for i in range(a, b):
        p.stdin.write(frame(i / float(FPS)).tobytes())
        if (i - a) % 60 == 0:
            print("%d/%d" % (i - a, n), flush=True)
    p.stdin.close()
    p.wait()


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "still":
        frame(float(args[1])).save(args[2])
        print("wrote %s at t=%s" % (args[2], args[1]))
        return
    if args[0] == "render":
        a = int(args[2]) if len(args) > 2 and args[2] else None
        b = int(args[3]) if len(args) > 3 and args[3] else None
        render(args[1], a, b)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

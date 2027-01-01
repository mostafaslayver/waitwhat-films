"""Scene 1: the pen comes down on the page and writes, under the question.

usage:
  python pen_open.py still T OUT.png
  python pen_open.py render OUT.mp4 [START END]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pen_base as pb

W, H, FPS = pb.W, pb.H, pb.FPS
DUR = 7.0

CAP_EN = ("Why does a", "ballpoint pen write?")
CAP_AR = ("لماذا يكتب", "القلم الجاف؟")
LANG = os.environ.get("OPEN_LANG", "en")

X0, X1 = 250.0, 800.0
Y_TIP = 1452.0
T_DOWN0, T_DOWN1 = 0.00, 0.55      # the tip settles onto the paper
T_WRITE0, T_WRITE1 = 0.85, 6.30    # the pen travels right, ink behind it
T_CAP0, T_CAP1 = 0.10, 6.10


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def tip(t):
    """Where the ball is, and how hard it is pressed."""
    if t < T_DOWN0:
        return X0, Y_TIP - 58.0, 0.0
    if t < T_DOWN1:
        u = smooth((t - T_DOWN0) / (T_DOWN1 - T_DOWN0))
        return X0, Y_TIP - 58.0 + 58.0 * u, u
    if t < T_WRITE0:
        return X0, Y_TIP, 1.0
    if t < T_WRITE1:
        # a steady hand: constant speed, so the line never stalls before the cut
        u = clamp((t - T_WRITE0) / (T_WRITE1 - T_WRITE0))
        u = 0.12 * smooth(clamp(u / 0.12)) + max(0.0, u - 0.12) / 0.88
        return X0 + (X1 - X0) * u, Y_TIP, 1.0
    # the pen lifts off the page and keeps drifting, so the frame keeps moving
    u = smooth((t - T_WRITE1) / 0.42)
    v = smooth((t - T_WRITE1 - 0.30) / 0.35)
    return (X1 + 14.0 * v, Y_TIP - 38.0 * u + 9.0 * v,
            1.0 - 0.6 * u + 0.3 * v)


def ink_path(t):
    """The stroke the tip has already laid down."""
    if t < T_WRITE0:
        return []
    if t < T_WRITE1:
        u = clamp((t - T_WRITE0) / (T_WRITE1 - T_WRITE0))
        u = 0.12 * smooth(clamp(u / 0.12)) + max(0.0, u - 0.12) / 0.88
        xe = X0 + (X1 - X0) * u
    else:
        xe = X1
    n = max(2, int((xe - X0) / 8.0) + 1)
    pts = []
    for i in range(n):
        x = X0 + (xe - X0) * i / (n - 1.0)
        # a hand-written line is never perfectly straight
        y = Y_TIP + 2.4 * ((x - X0) / 500.0) ** 1.5 - 1.2 * ((x - X0) / 500.0)
        pts.append((x, y))
    return pts


def caption(im, t):
    a = smooth((t - T_CAP0) / 0.35) * (1.0 - smooth((t - T_CAP1) / 0.40))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = CAP_EN if en else CAP_AR
    f = ImageFont.truetype(pb.LATIN, 84) if en else pb.font(122)
    for i, txt in enumerate(lines):
        d.text((W // 2, (262 + i * 116) if en else (250 + i * 148)), txt, font=f,
               fill=pb.BLUE_D, anchor="mm", stroke_width=13,
               stroke_fill=(252, 247, 234))
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(t):
    cam = pb.Cam()
    base = Image.new("RGB", (pb.CW, pb.CH), pb.PAPER)
    d = ImageDraw.Draw(base)
    pb.draw_paper(d, cam)
    pb.draw_ink(d, cam, ink_path(t))
    px, py, press = tip(t)
    base = Image.alpha_composite(base.convert("RGBA"),
                                 pb.pen_shadow(cam, px, py,
                                               alpha=int(70 + 30 * press))).convert("RGB")
    d = ImageDraw.Draw(base)
    pb.draw_pen(d, cam, px, py)
    im = base.resize((W, H), Image.LANCZOS)
    return caption(im, t)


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
        pb.render(args[1], frame, DUR, a, b)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

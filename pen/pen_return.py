"""Scene 3: the answer, and the sheet is changed.

The pen lifts, the written sheet slides out to the left and a fresh one comes
in, and the pen settles back where the film opened, so the loop closes exactly.

usage:
  python pen_return.py still T OUT.png
  python pen_return.py render OUT.mp4 [START END]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pen_base as pb
import pen_open as op

W, H, FPS = pb.W, pb.H, pb.FPS
DUR = 3.0

T_LIFT0, T_LIFT1 = 0.00, 0.55
T_SLIDE0, T_SLIDE1 = 0.55, 1.55
T_BACK0, T_BACK1 = 1.05, 2.55

CAP_EN = ("The ball keeps", "the ink in.")
CAP_AR = ("الكرة تحفظ", "الحبر بالداخل.")
LANG = os.environ.get("RET_LANG", "en")


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def pen_pose(t):
    """From the end of the stroke back to the pose the film opened on."""
    up = smooth((t - T_LIFT0) / (T_LIFT1 - T_LIFT0))
    back = smooth((t - T_BACK0) / (T_BACK1 - T_BACK0))
    x = op.X1 + (op.X0 - op.X1) * back
    y = op.Y_TIP - 26.0 * up + (op.Y_TIP - 10.0 - (op.Y_TIP - 26.0 * up)) * back
    press = 1.0 - up
    return x, y, press


def slide(t):
    return -988.0 * smooth((t - T_SLIDE0) / (T_SLIDE1 - T_SLIDE0))


def caption(im, t):
    a = smooth((t - 0.10) / 0.30) * (1.0 - smooth((t - 2.35) / 0.30))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = CAP_EN if en else CAP_AR
    f = ImageFont.truetype(pb.LATIN, 84) if en else pb.font(122)
    for i, txt in enumerate(lines):
        d.text((W // 2, (262 + i * 116) if en else (250 + i * 148)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=13, stroke_fill=pb.INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(t):
    if t >= DUR - 1.0 / FPS:
        # the last frame is the opening frame, pixel for pixel
        return op.frame(0.0)
    cam = pb.Cam()
    base = Image.new("RGB", (pb.CW, pb.CH), pb.PAPER)
    d = ImageDraw.Draw(base)
    dx = slide(t)
    # the sheet being written on, with its stroke, on its way out
    pb.draw_paper(d, cam, dx, 0.0)
    pb.draw_ink(d, cam, [(x + dx, y) for x, y in op.ink_path(op.T_WRITE1)])
    # the fresh sheet coming in behind it
    if dx < 0.0:
        pb.draw_paper(d, cam, dx + 988.0, 0.0)
    px, py, press = pen_pose(t)
    base = Image.alpha_composite(base.convert("RGBA"),
                                 pb.pen_shadow(cam, px, py, alpha=int(70 + 30 * press))).convert("RGB")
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

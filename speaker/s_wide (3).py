"""Scene 1: the driver, whole, with the question.

The cone pulses and the air in front of it rides out in step. Everything is a
function of the pulse phase, so a frame at phase 0 is the same frame wherever it
is drawn; the closing scene comes back to it and the loop closes.

usage:
  python s_wide.py still T OUT.png
  python s_wide.py render OUT.mp4 [START END]
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import speaker_base as sb

W, H, FPS = sb.W, sb.H, sb.FPS
DUR = 7.0

PERIOD = 1.5                  # one pulse of the cone
SWING = 20.0                  # how far the cone travels, world units

CAP_EN = ("How does a speaker", "make sound?")
CAP_AR = ("كيف تُصدر السماعة", "الصوت؟")
LANG = os.environ.get("WIDE_LANG", "en")

T_CAP0, T_CAP1 = 0.10, 6.10

CAM_X, CAM_Y, CAM_Z = 498.0, 1005.0, 1.12


def phase(t):
    return (t / PERIOD) % 1.0


def shift(t):
    return SWING * math.sin(2.0 * math.pi * phase(t))


def draw_scene(t, strength=1.0):
    cam = sb.Cam(CAM_X, CAM_Y, CAM_Z)
    im = Image.new("RGB", (sb.CW, sb.CH), sb.PAPER)
    d = ImageDraw.Draw(im)
    sb.draw_ground(d, cam)
    sb.draw_air(d, cam, phase(t), strength)
    sb.draw_driver(d, cam, shift(t))
    return im.resize((W, H), Image.LANCZOS)


def caption(im, t, alpha=None):
    if alpha is None:
        alpha = sb.smooth((t - T_CAP0) / 0.35) * (1.0 - sb.smooth((t - T_CAP1) / 0.40))
    if alpha <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = CAP_EN if en else CAP_AR
    f = sb.fit_font(lines, en)
    for i, txt in enumerate(lines):
        d.text((W // 2, (262 + i * 116) if en else (250 + i * 148)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=13, stroke_fill=sb.INK)
    if alpha < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(t):
    return caption(draw_scene(t), t)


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
        sb.render(args[1], frame, DUR, a, b)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

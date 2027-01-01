"""Scene 3: the answer, on the wide shot again.

The cone is still pushing, and the air in front of it is on its way out. The
last frame is drawn at phase 0, the same phase the opening frame is drawn at, so
the film's last frame and its first frame are the same picture and the loop has
no seam.

usage:
  python s_air.py still T OUT.png
  python s_air.py render OUT.mp4 [START END]
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import speaker_base as sb
import s_wide as sw

W, H, FPS = sb.W, sb.H, sb.FPS
DUR = 3.0

CAP_EN = ("The cone moves", "the air.")
CAP_AR = ("المخروط يحرك", "الهواء.")
LANG = os.environ.get("AIR_LANG", "en")

T_CAP0, T_CAP1 = 0.10, 2.35


def caption(im, t):
    a = sb.smooth((t - T_CAP0) / 0.30) * (1.0 - sb.smooth((t - T_CAP1) / 0.30))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = CAP_EN if en else CAP_AR
    f = sb.fit_font(lines, en)
    for i, txt in enumerate(lines):
        d.text((W // 2, (262 + i * 116) if en else (250 + i * 148)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=13, stroke_fill=sb.INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(t):
    # the scene runs one frame ahead of the caption, so the last frame of the
    # film lands on phase 0 and matches the first frame of the opening exactly
    u = t + 1.0 / FPS
    return caption(sw.draw_scene(u, strength=1.0), t)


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

"""Scene 2: the coil in the magnet's gap, and the cone it pushes.

The camera is close on the gap. The field runs across the gap, the current runs
along the wire and reverses, and the coil is driven in and out, taking the cone
with it.

usage:
  python s_coil.py still T OUT.png
  python s_coil.py render OUT.mp4 [START END]
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import speaker_base as sb

W, H, FPS = sb.W, sb.H, sb.FPS
DUR = 12.0

CAM_X, CAM_Y, CAM_Z = 480.0, 930.0, 2.7
PERIOD = 1.5
SWING = 26.0

CAP_EN = ("The coil in the magnet", "pushes the cone.")
CAP_AR = ("الملف في المغناطيس", "يدفع المخروط.")
LANG = os.environ.get("COIL_LANG", "en")

T_CAP0, T_CAP1 = 8.60, 11.60


def phase(t):
    return (t / PERIOD) % 1.0


def shift(t):
    return SWING * math.sin(2.0 * math.pi * phase(t))


def arrow(d, cam, x, y0, y1, col, w=5.0, head=16.0):
    d.line(cam.poly([(x, y0), (x, y1)]), fill=col, width=int(round(cam.w(w))))
    s = 1.0 if y1 > y0 else -1.0
    d.polygon(cam.poly([(x, y1), (x - head * 0.55, y1 - s * head),
                        (x + head * 0.55, y1 - s * head)]), fill=col)


def draw_field(d, cam, glow):
    """The field across each gap: from the magnet's face to the pole piece."""
    for xs in (432.0, 468.0, 504.0, 540.0):
        x = xs
        # top gap: the bar's face down to the pole piece
        arrow(d, cam, x, sb.BAR_IN_T + 2.0, sb.COIL_T - 6.0,
              sb.mix(sb.CHROME_D, sb.BLUE, 0.25 + 0.25 * glow), w=4.0, head=13.0)
        # bottom gap: the bar's face up to the pole piece
        arrow(d, cam, x, sb.BAR_IN_B - 2.0, sb.COIL_B2 + 6.0,
              sb.mix(sb.CHROME_D, sb.BLUE, 0.25 + 0.25 * glow), w=4.0, head=13.0)


def draw_current(d, cam, shift, ph):
    """The current in the winding: dashes that run along each turn of the wire
    and reverse every half pulse. It is drawn on the coil itself, so nothing
    has to be routed across the magnet."""
    s = 1.0 if math.sin(2.0 * math.pi * ph) >= 0.0 else -1.0
    x0, x1 = sb.COIL_X0 + shift + 8.0, sb.COIL_X1 + shift - 8.0
    span = x1 - x0
    for (y0, y1) in ((sb.COIL_T, sb.COIL_B), (sb.COIL_T2, sb.COIL_B2)):
        y = y0 + 8.0
        row = 0
        while y < y1 - 5.0:
            u = ((ph * 2.0 * s) + row * 0.17) % 1.0
            x = x0 + u * span
            d.line(cam.poly([(x - 9.0, y), (x + 9.0, y)]),
                   fill=sb.mix(sb.BRASS_L, (255, 246, 214), 0.55),
                   width=int(round(cam.w(7.0))))
            y += 10.0
            row += 1


def fit_font(lines, en, maxw=980.0):
    """The largest size at which every line still clears the frame's margins."""
    size = 84 if en else 122
    while size > 44:
        f = ImageFont.truetype(sb.LATIN, size) if en else sb.font(size)
        if max(f.getlength(t) for t in lines) <= maxw:
            return f
        size -= 2
    return ImageFont.truetype(sb.LATIN, size) if en else sb.font(size)


def caption(im, t):
    a = sb.smooth((t - T_CAP0) / 0.35) * (1.0 - sb.smooth((t - T_CAP1) / 0.35))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = CAP_EN if en else CAP_AR
    f = fit_font(lines, en)
    for i, txt in enumerate(lines):
        d.text((W // 2, (250 + i * 116) if en else (238 + i * 148)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=13, stroke_fill=sb.INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(t):
    ph = phase(t)
    sh = shift(t)
    cam = sb.Cam(CAM_X, CAM_Y, CAM_Z)
    im = Image.new("RGB", (sb.CW, sb.CH), sb.PAPER)
    d = ImageDraw.Draw(im)
    sb.draw_ground(d, cam)
    draw_field(d, cam, 0.5 + 0.5 * math.cos(2.0 * math.pi * ph))
    sb.draw_magnet(d, cam)
    sb.draw_coil(d, cam, sh)
    draw_current(d, cam, sh, ph)
    sb.draw_cone(d, cam, sh)
    return caption(im.resize((W, H), Image.LANCZOS), t)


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

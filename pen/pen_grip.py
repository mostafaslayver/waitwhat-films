"""Scene 2: the tip, magnified, still travelling across the page.

Same viewpoint as the opening, closer in: the pen crosses the frame, the ball
turns in its seat, the ink film is carried round it, and the ball lays the ink
down behind it. The camera is locked to the world and pans with the tip, so the
paper runs past underneath and the stroke grows behind the ball.

usage:
  python pen_grip.py still T OUT.png
  python pen_grip.py render OUT.mp4 [START END]
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pen_base as pb

W, H, FPS = pb.W, pb.H, pb.FPS
DUR = 12.0

Z = 3.4                       # how much closer than the opening
TIP_R = 58.0                  # the ball, world units
CONE_W = 150.0                # barrel half width
CONE_L = 300.0
Y_TIP = 1180.0                # the ball's centre
X0, X1 = 120.0, 1000.0        # the tip's travel across this shot
INK_W = 68.0                  # the stroke the ball leaves: about 0.6 of the ball

CAP_EN = ("The ball carries", "the ink out.")
CAP_AR = ("الكرة تحمل", "الحبر إلى الورق.")
LANG = os.environ.get("GRIP_LANG", "en")

T_TRAVEL0, T_TRAVEL1 = 0.00, 11.95
T_CAP0, T_CAP1 = 8.60, 11.60


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def travel(t):
    u = clamp((t - T_TRAVEL0) / (T_TRAVEL1 - T_TRAVEL0))
    # a steady drag: eased in over the first moment, then a constant speed so the
    # paper keeps running past right up to the dissolve
    e = smooth(clamp(u / 0.16))
    return X0 + (X1 - X0) * (0.16 * e + max(0.0, u - 0.16)) / 0.84


def roll_of(t):
    """How far the ball has turned: it rolls on the page, so the distance the
    tip has travelled sets the angle."""
    d = travel(t) - X0
    return d / TIP_R


def arc(cx, cy, r, a0, a1, steps=40):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / steps)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / steps)))
            for k in range(steps + 1)]


def band(d, cam, at, d0, d1, w0, w1, cols):
    n = len(cols)
    for i, c in enumerate(cols):
        a0 = -w0 + 2 * w0 * i / n
        a1 = -w0 + 2 * w0 * (i + 1) / n
        b0 = -w1 + 2 * w1 * i / n
        b1 = -w1 + 2 * w1 * (i + 1) / n
        p0, p1 = at(d0), at(d1)
        d.polygon(cam.poly([(p0[0] + pb.NX * a0, p0[1] + pb.NY * a0),
                            (p1[0] + pb.NX * b0, p1[1] + pb.NY * b0),
                            (p1[0] + pb.NX * b1, p1[1] + pb.NY * b1),
                            (p0[0] + pb.NX * a1, p0[1] + pb.NY * a1)]), fill=c)


def draw_pen(d, cam, px, py):
    at = pb.pen_axis(px, py)
    # barrel
    band(d, cam, at, CONE_L, 4200.0, CONE_W, CONE_W,
         pb.cyl_cols(pb.BODY_L, pb.BODY, pb.BODY_D, n=18))
    # the chrome collar, flush with the barrel: a change of tone, not a pasted band
    band(d, cam, at, CONE_L, CONE_L + 56, CONE_W, CONE_W,
         pb.cyl_cols(pb.CHROME_L, pb.CHROME, pb.CHROME_D, n=14))
    # the cone, down into the seat so the ball sits in it
    cols = pb.cyl_cols(pb.CHROME_L, pb.CHROME, pb.CHROME_D, n=18)
    n = len(cols)
    m0, m1 = at(CONE_L), at(TIP_R * 0.55)
    for i, c in enumerate(cols):
        w0a = -CONE_W + 2 * CONE_W * i / n
        w0b = -CONE_W + 2 * CONE_W * (i + 1) / n
        w1a = -TIP_R * 0.92 + 2 * TIP_R * 0.92 * i / n
        w1b = -TIP_R * 0.92 + 2 * TIP_R * 0.92 * (i + 1) / n
        d.polygon(cam.poly([(m0[0] + pb.NX * w0a, m0[1] + pb.NY * w0a),
                            (m1[0] + pb.NX * w1a, m1[1] + pb.NY * w1a),
                            (m1[0] + pb.NX * w1b, m1[1] + pb.NY * w1b),
                            (m0[0] + pb.NX * w0b, m0[1] + pb.NY * w0b)]), fill=c)
    d.line(cam.poly([(m0[0] + pb.NX * -CONE_W, m0[1] + pb.NY * -CONE_W),
                     (m1[0] + pb.NX * -TIP_R * 0.92, m1[1] + pb.NY * -TIP_R * 0.92)]),
           fill=pb.INK, width=int(round(cam.w(2.6))))
    d.line(cam.poly([(m0[0] + pb.NX * CONE_W, m0[1] + pb.NY * CONE_W),
                     (m1[0] + pb.NX * TIP_R * 0.92, m1[1] + pb.NY * TIP_R * 0.92)]),
           fill=pb.INK, width=int(round(cam.w(2.6))))


def draw_ball(d, cam, cx, cy, r, th):
    # the metal: a tight sphere, lit from the upper left
    n = 46
    for i in range(n):
        u = i / (n - 1.0)
        rr = r * (1.0 - 0.90 * u)
        ox, oy = cx - r * 0.18 * u, cy - r * 0.20 * u
        d.polygon(cam.poly(pb.disc(ox, oy, max(rr, 1.0), 64)),
                  fill=pb.mix(pb.BRASS, pb.BRASS_L, (1.0 - u) ** 1.5))
    # the ink film, carried round the face from the seat down to the paper: a
    # broad band of ink on the metal, riding round as the ball rolls
    ph = (th / (2.0 * math.pi)) % 1.0
    f0 = -0.75 + ph * 3.6
    f1 = f0 + 2.15
    steps = 30
    for k in range(steps):
        a0 = f0 + (f1 - f0) * k / steps
        a1 = f0 + (f1 - f0) * (k + 1) / steps
        am = 0.5 * (a0 + a1)
        if am < -0.9 or am > math.pi * 1.05:
            continue
        s = clamp((am + 0.9) / (math.pi * 1.05 + 0.9))
        # fatter where it has just come off the seat, thinner as it reaches the paper
        th_k = 0.55 + 0.45 * math.sin(clamp((am + 0.9) / 2.4) * math.pi)
        r1 = r * (0.64 + 0.32 * th_k)
        r0 = r * (0.64 - 0.30 * th_k)
        seg = ([(cx + r1 * math.sin(a0 + (a1 - a0) * j / 6.0),
                 cy - r1 * math.cos(a0 + (a1 - a0) * j / 6.0)) for j in range(7)] +
               [(cx + r0 * math.sin(a1 - (a1 - a0) * j / 6.0),
                 cy - r0 * math.cos(a1 - (a1 - a0) * j / 6.0)) for j in range(7)])
        d.polygon(cam.poly(seg), fill=pb.mix(pb.BLUE, pb.BLUE_D, 0.15 + 0.45 * s))
    # a dark edge where the film has just been laid on the metal
    d.line(cam.poly([(cx + r * 0.95 * math.sin(f0 + (f1 - f0) * j / 12.0),
                      cy - r * 0.95 * math.cos(f0 + (f1 - f0) * j / 12.0))
                     for j in range(13)]),
           fill=pb.BLUE_D, width=int(round(cam.w(2.6))))
    # the specular, up and left, small and soft
    hx, hy = cx - r * 0.36, cy - r * 0.40
    for i in range(10):
        u = i / 9.0
        d.polygon(cam.poly(pb.disc(hx, hy, r * (0.16 - 0.12 * u), 40)),
                  fill=pb.mix(pb.BRASS_L, (255, 248, 222), u ** 1.3))
    d.line(cam.poly(arc(cx, cy, r, 0, 360, 90)), fill=pb.mix(pb.BRASS_D, pb.INK, 0.55),
           width=int(round(cam.w(2.2))))


def caption(im, t):
    a = smooth((t - T_CAP0) / 0.35) * (1.0 - smooth((t - T_CAP1) / 0.35))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    lines = CAP_EN if en else CAP_AR
    f = ImageFont.truetype(pb.LATIN, 84) if en else pb.font(122)
    for i, txt in enumerate(lines):
        d.text((W // 2, (250 + i * 116) if en else (238 + i * 148)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=13, stroke_fill=pb.INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def frame(t):
    x = travel(t)
    cam = pb.Cam(x, 1000.0, Z)
    base = Image.new("RGB", (pb.CW, pb.CH), pb.PAPER)
    d = ImageDraw.Draw(base)
    # the sheet, its fibres fixed in the world so they run past as the tip travels
    gy = -600.0
    row = 0
    while gy < H + 600.0:
        gx = -400.0 + ((row * 37) % 70)
        while gx < W + 400.0:
            d.line(cam.poly([(gx, gy), (gx + 38.0, gy)]), fill=pb.PAPER_SH,
                   width=int(round(cam.w(3.0))))
            d.line(cam.poly([(gx + 4.0, gy + 1.0), (gx + 32.0, gy + 1.0)]),
                   fill=pb.PAPER_G, width=int(round(cam.w(1.3))))
            gx += 62.0
        gy += 18.0
        row += 1
    # the stroke: its head sits under the ball, its tail is where the pen started
    y = Y_TIP
    span = max(0.0, x - X0)
    n = max(2, int(span / 26.0) + 2)
    pts = [(x - 6.0 - span * k / (n - 1.0), y + 2.2 * math.sin(k * 0.35))
           for k in range(n)]
    pb.draw_ink(d, cam, pts, width=INK_W)
    th = roll_of(t)
    base = Image.alpha_composite(base.convert("RGBA"),
                                 pb.pen_shadow(cam, x, Y_TIP, alpha=80)).convert("RGB")
    d = ImageDraw.Draw(base)
    draw_pen(d, cam, x, Y_TIP)
    draw_ball(d, cam, x, Y_TIP, TIP_R, th)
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

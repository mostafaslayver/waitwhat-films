"""The speaker film: shared world, camera and drawing.

A driver seen from the side, on the same cream ground as the other films: the
magnet at the back, the coil sitting in its gap, the cone opening to the right,
and the air in front of the cone. The coil and the cone move together; the air
moves when they do.

Everything is drawn in world units on a 1080x1920 frame at zoom 1, so one world
unit is one pixel at the default camera.

usage:
  python speaker_base.py still T OUT.png
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SS = 2
CW, CH = W * SS, H * SS
FPS = 30

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    os.path.join(HERE, "..", "fireworks", "NotoSansArabic-Bold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
]
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ---------------------------------------------------------------- palette
INK      = (38, 24, 14)
PAPER    = (243, 235, 217)
PAPER_D  = (228, 217, 196)
PAPER_G  = (250, 245, 232)
PAPER_SH = (196, 182, 158)
DESK     = (176, 158, 132)
DESK_D   = (150, 133, 110)

BLUE     = (26, 44, 96)
BLUE_L   = (46, 70, 132)
BLUE_D   = (16, 28, 66)

BODY     = (46, 60, 84)
BODY_L   = (68, 86, 114)
BODY_D   = (30, 40, 58)
CHROME   = (152, 168, 188)
CHROME_L = (214, 228, 242)
CHROME_D = (104, 118, 136)
BRASS    = (206, 152, 54)
BRASS_L  = (240, 196, 100)
BRASS_D  = (148, 94, 24)
COPPER   = (188, 108, 58)
COPPER_L = (226, 152, 96)
COPPER_D = (128, 66, 32)


# ---------------------------------------------------------------- helpers
def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def out_cubic(v):
    v = clamp(v)
    return 1.0 - (1.0 - v) ** 3


def mix(c1, c2, f):
    f = clamp(f)
    return (int(c1[0] + (c2[0] - c1[0]) * f),
            int(c1[1] + (c2[1] - c1[1]) * f),
            int(c1[2] + (c2[2] - c1[2]) * f))


def lerp(a, b, f):
    return a + (b - a) * f


def shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


class Cam:
    def __init__(self, cx=540.0, cy=960.0, z=1.0):
        self.cx, self.cy, self.z = cx, cy, z

    def pt(self, x, y):
        return ((x - self.cx) * self.z * SS + CW * 0.5,
                (y - self.cy) * self.z * SS + CH * 0.5)

    def poly(self, pts):
        return [self.pt(x, y) for x, y in pts]

    def w(self, px):
        return max(1.0, px * self.z * SS)

    def r(self, px):
        return px * self.z * SS


def rrect(x0, y0, x1, y1, r, steps=6):
    r = min(r, abs(x1 - x0) * 0.5, abs(y1 - y0) * 0.5)
    pts = []
    for cx, cy, a0, a1 in ((x1 - r, y0 + r, -90, 0), (x1 - r, y1 - r, 0, 90),
                           (x0 + r, y1 - r, 90, 180), (x0 + r, y0 + r, 180, 270)):
        for k in range(steps + 1):
            a = math.radians(lerp(a0, a1, k / steps))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def disc(cx, cy, r, steps=28):
    return [(cx + r * math.cos(2 * math.pi * k / steps),
             cy + r * math.sin(2 * math.pi * k / steps)) for k in range(steps)]


def cyl_cols(lit, mid, dark, n=12, hi=0.30):
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        if u < hi:
            c = mix(mid, lit, u / hi)
        elif u < 0.72:
            c = mix(lit, mid, (u - hi) / (0.72 - hi))
        else:
            c = mix(mid, dark, (u - 0.72) / 0.28)
        out.append(c)
    return out


def fit_font(lines, en, maxw=980.0):
    """The largest size at which every line still clears the frame's margins."""
    size = 84 if en else 122
    while size > 44:
        f = ImageFont.truetype(LATIN, size) if en else font(size)
        if max(f.getlength(t) for t in lines) <= maxw:
            return f
        size -= 2
    return ImageFont.truetype(LATIN, size) if en else font(size)


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("no Arabic font found")


# ---------------------------------------------------------------- the ground
def draw_ground(d, cam):
    """The cream sheet the film is shot on, with its fibres fixed in the world."""
    d.rectangle([0, 0, CW, CH], fill=PAPER)
    # the sheet's fibres
    gy = -300.0
    row = 0
    while gy < H + 300.0:
        gx = -200.0 + ((row * 37) % 70)
        while gx < W + 200.0:
            d.line(cam.poly([(gx, gy), (gx + 40.0, gy)]), fill=PAPER_SH,
                   width=int(round(cam.w(3.2))))
            d.line(cam.poly([(gx + 4.0, gy + 1.0), (gx + 34.0, gy + 1.0)]),
                   fill=PAPER_G, width=int(round(cam.w(1.4))))
            gx += 70.0
        gy += 26.0
        row += 1


# ---------------------------------------------------------------- the driver
AX = 980.0          # the driver's axis, on screen
# the magnet and its yoke, at the back
YOKE_X0, YOKE_X1 = 200.0, 285.0
POLE_X1 = 430.0
BAR_T, BAR_B = 720.0, 1240.0        # the magnet bars' outer faces
BAR_IN_T, BAR_IN_B = 815.0, 1145.0  # their inner faces, the gap's outer edges
POLE_T, POLE_B = 935.0, 1025.0      # the centre pole piece
# the coil: two bands, the two sides of one winding, in the two gaps
COIL_X0, COIL_X1 = 430.0, 505.0
COIL_T, COIL_B = 848.0, 906.0
COIL_T2, COIL_B2 = 1054.0, 1112.0
# the cone
APEX_X = 505.0
RIM_X = 830.0
RIM_T, RIM_B = 600.0, 1360.0


def draw_magnet(d, cam, shift=0.0):
    """The yoke and the two magnet bars: a C opening to the right."""
    # the back plate
    d.polygon(cam.poly(rrect(YOKE_X0, BAR_T, YOKE_X1, BAR_B, 8)), fill=BODY_D)
    d.line(cam.poly(rrect(YOKE_X0, BAR_T, YOKE_X1, BAR_B, 8) + [rrect(YOKE_X0, BAR_T, YOKE_X1, BAR_B, 8)[0]]),
           fill=INK, width=int(round(cam.w(4.0))))
    # the two bars
    for (y0, y1, lit, dark) in ((BAR_T, BAR_IN_T, BODY_L, BODY),
                                (BAR_IN_B, BAR_B, BODY, BODY_D)):
        pts = rrect(YOKE_X1, y0, POLE_X1, y1, 6)
        d.polygon(cam.poly(pts), fill=lit)
        d.line(cam.poly(pts + [pts[0]]), fill=INK, width=int(round(cam.w(4.0))))
    # the pole piece, the inner face of the gap
    pts = rrect(YOKE_X1 - 20.0, POLE_T, POLE_X1 - 30.0, POLE_B, 6)
    d.polygon(cam.poly(pts), fill=CHROME)
    d.line(cam.poly(pts + [pts[0]]), fill=INK, width=int(round(cam.w(4.0))))


def draw_coil(d, cam, shift=0.0):
    """One winding: the two sides of the coil that sit in the two gaps, joined
    round the pole piece by the former, which is the tube the wire is wound on."""
    x0, x1 = COIL_X0 + shift, COIL_X1 + shift
    # the former, a thin tube around the pole piece
    d.line(cam.poly([(x0 + 3.0, COIL_T), (x0 + 3.0, COIL_B2)]), fill=CHROME_D,
           width=int(round(cam.w(6.0))))
    d.line(cam.poly([(x1 - 3.0, COIL_T), (x1 - 3.0, COIL_B2)]), fill=CHROME_D,
           width=int(round(cam.w(6.0))))
    for (y0, y1) in ((COIL_T, COIL_B), (COIL_T2, COIL_B2)):
        pts = rrect(x0, y0, x1, y1, 5)
        d.polygon(cam.poly(pts), fill=CHROME_L)
        y = y0 + 8.0
        while y < y1 - 5.0:
            d.line(cam.poly([(x0 + 4.0, y), (x1 - 4.0, y)]), fill=COPPER,
                   width=int(round(cam.w(6.0))))
            d.line(cam.poly([(x0 + 4.0, y + 2.4), (x1 - 4.0, y + 2.4)]), fill=COPPER_D,
                   width=int(round(cam.w(2.0))))
            y += 10.0
        d.line(cam.poly(pts + [pts[0]]), fill=INK, width=int(round(cam.w(4.0))))


def draw_cone(d, cam, shift=0.0):
    """The cone, apex on the coil, opening to the right, with its rim."""
    ax = APEX_X + shift
    quad = [(ax, AX - 52.0), (RIM_X, RIM_T), (RIM_X, RIM_B), (ax, AX + 52.0)]
    d.polygon(cam.poly(quad), fill=PAPER_D)
    # the two surfaces of the cone, lit from the top
    d.polygon(cam.poly([(ax, AX - 52.0), (RIM_X, RIM_T),
                        (RIM_X, RIM_T + 46.0), (ax, AX - 12.0)]), fill=PAPER_G)
    d.line(cam.poly([(ax, AX - 52.0), (RIM_X, RIM_T)]), fill=INK,
           width=int(round(cam.w(5.0))))
    d.line(cam.poly([(ax, AX + 52.0), (RIM_X, RIM_B)]), fill=INK,
           width=int(round(cam.w(5.0))))
    # the rim: an ellipse, thin, so the cone reads as a round thing seen side on
    rim = []
    for k in range(25):
        a = math.radians(-90 + 180.0 * k / 24.0)
        rim.append((RIM_X + 16.0 * math.cos(a), AX + 380.0 * math.sin(a)))
    d.line(cam.poly(rim), fill=INK, width=int(round(cam.w(6.0))))


def draw_driver(d, cam, shift=0.0):
    draw_magnet(d, cam)
    draw_coil(d, cam, shift)
    draw_cone(d, cam, shift)


def draw_air(d, cam, phase, strength=1.0, x0=RIM_X + 30.0):
    """The air in front of the cone: marks that ride out in waves. Two waves,
    half a pulse apart, so there is always one in the frame. phase runs 0..1
    over one pulse, so the marks are back where they started when the cone is."""
    for row in range(-8, 9):
        y = AX + row * 46.0
        for w in (0.0, 0.5):
            for k in range(3):
                ph = (phase + w - k * 0.16) % 1.0
                x = x0 + k * 34.0 + 140.0 * ph + ((row * 13 + k * 7) % 17)
                a = math.sin(math.pi * ph) * strength
                if a <= 0.04:
                    continue
                ln = 10.0 + 30.0 * a + ((row * 5) % 9)
                c = mix(PAPER_SH, CHROME_D, min(1.0, 1.25 * a))
                d.line(cam.poly([(x, y), (x + ln, y)]), fill=c,
                       width=int(round(cam.w(6.0 + 3.0 * a))))


def render(out, frame, dur, a=None, b=None):
    a = 0 if a is None else a
    b = int(round(dur * FPS)) if b is None else b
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


if __name__ == "__main__":
    raise SystemExit(__doc__)

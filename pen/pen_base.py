"""The ballpoint pen film: shared world, camera and drawing.

Top-down on a sheet of paper. The pen lies across the frame, tip down-left,
barrel running off the top-right corner. It writes by travelling to the right,
and the ink line follows the tip.

Everything is drawn in world units on a 1080x1920 frame at zoom 1, so one world
unit is one pixel at the default camera.

usage:
  python pen_base.py still T OUT.png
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
INK      = (38, 24, 14)          # the outline every shape carries
PAPER    = (243, 235, 217)
PAPER_D  = (228, 217, 196)
PAPER_G  = (250, 245, 232)
PAPER_SH = (196, 182, 158)
DESK     = (176, 158, 132)
DESK_D   = (150, 133, 110)

BLUE     = (26, 44, 96)          # the written ink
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


def font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("no Arabic font found")


# ---------------------------------------------------------------- the pen
TILT = math.radians(19.0)        # the barrel leans right of vertical
UX, UY = math.sin(TILT), -math.cos(TILT)     # along the barrel, away from the tip
NX, NY = -UY, UX                             # across it

TIP_R = 9.5          # the ball's radius
CONE_L = 86.0       # tip cone length
CONE_W = 44.0        # barrel half width at the cone's mouth
BARREL_L = 1500.0



def cyl_cols(lit, mid, dark, n=12, hi=0.30):
    """A cylinder's cross-section: a lit edge, a soft highlight, a shaded edge."""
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


def band(d, cam, at, d0, d1, w, cols):
    """Fill the pen's body between two distances with a shaded set of strips."""
    n = len(cols)
    for i, c in enumerate(cols):
        w0 = -w + 2.0 * w * i / n
        w1 = -w + 2.0 * w * (i + 1) / n
        p0, p1 = at(d0), at(d1)
        d.polygon(cam.poly([(p0[0] + NX * w0, p0[1] + NY * w0),
                            (p1[0] + NX * w0, p1[1] + NY * w0),
                            (p1[0] + NX * w1, p1[1] + NY * w1),
                            (p0[0] + NX * w1, p0[1] + NY * w1)]), fill=c)

def pen_axis(px, py):
    """Points along the pen: tip, cone mouth, ring, and the barrel's far end."""
    def at(d):
        return (px + UX * d, py + UY * d)
    return at


def _quad(at, d, w):
    """A rectangle spanning the pen at distance d, half width w."""
    cx, cy = at(d)
    return [(cx + NX * w, cy + NY * w), (cx - NX * w, cy - NY * w)]


def draw_pen(d, cam, px, py, body=True, shadow=None):
    at = pen_axis(px, py)

    # ---- the barrel, off the top of the frame, shaded as a cylinder
    band(d, cam, at, CONE_L + 4, BARREL_L, CONE_W, cyl_cols(BODY_L, BODY, BODY_D))
    a = _quad(at, CONE_L + 4, CONE_W)
    b = _quad(at, BARREL_L, CONE_W)
    d.line(cam.poly([a[0], b[0]]), fill=INK, width=int(round(cam.w(4.0))))
    d.line(cam.poly([a[1], b[1]]), fill=INK, width=int(round(cam.w(4.0))))

    # ---- the chrome ring where the barrel meets the cone
    band(d, cam, at, CONE_L + 6, CONE_L + 32, CONE_W + 1.6,
         cyl_cols(CHROME_L, CHROME, CHROME_D, n=10))
    r0, r1 = _quad(at, CONE_L + 6, CONE_W + 1.6), _quad(at, CONE_L + 32, CONE_W + 1.6)
    d.line(cam.poly([r0[0], r1[0]]), fill=INK, width=int(round(cam.w(3.0))))
    d.line(cam.poly([r0[1], r1[1]]), fill=INK, width=int(round(cam.w(3.0))))

    # ---- the cone, tapering to the ball, shaded as a cone
    n = 10
    cols = cyl_cols(CHROME_L, CHROME, CHROME_D, n=n)
    for i, c in enumerate(cols):
        w0 = -CONE_W + 2.0 * CONE_W * i / n
        w1 = -CONE_W + 2.0 * CONE_W * (i + 1) / n
        t0 = -TIP_R + 2.0 * TIP_R * i / n
        t1 = -TIP_R + 2.0 * TIP_R * (i + 1) / n
        m0, m1 = at(CONE_L), at(16.0)
        d.polygon(cam.poly([(m0[0] + NX * w0, m0[1] + NY * w0),
                            (m1[0] + NX * t0, m1[1] + NY * t0),
                            (m1[0] + NX * t1, m1[1] + NY * t1),
                            (m0[0] + NX * w1, m0[1] + NY * w1)]), fill=c)
    mouth = _quad(at, CONE_L, CONE_W)
    neck = _quad(at, 16.0, TIP_R)
    d.line(cam.poly([mouth[0], neck[0]]), fill=INK, width=int(round(cam.w(3.2))))
    d.line(cam.poly([mouth[1], neck[1]]), fill=INK, width=int(round(cam.w(3.2))))

    # ---- the ball itself
    d.ellipse([cam.pt(px - TIP_R, py - TIP_R)[0], cam.pt(px - TIP_R, py - TIP_R)[1],
               cam.pt(px + TIP_R, py + TIP_R)[0], cam.pt(px + TIP_R, py + TIP_R)[1]],
              fill=BRASS, outline=INK, width=int(round(cam.w(3.4))))
    hx, hy = cam.pt(px - TIP_R * 0.34, py - TIP_R * 0.36)
    hr = cam.r(TIP_R * 0.34)
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=BRASS_L)
    # the ink already on the ball, on the side that meets the paper
    ix, iy = cam.pt(px + TIP_R * 0.30, py + TIP_R * 0.30)
    ir = cam.r(TIP_R * 0.42)
    d.ellipse([ix - ir, iy - ir, ix + ir, iy + ir], fill=BLUE_D)


def pen_shadow(cam, px, py, alpha=90):
    """The pen's soft shadow on the paper, offset down-left of the light."""
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    at = pen_axis(px + 13.0, py + 17.0)
    a = _quad(at, CONE_L, CONE_W)
    b = _quad(at, BARREL_L, CONE_W)
    d.polygon(cam.poly([a[0], b[0], b[1], a[1]]), fill=PAPER_SH + (alpha,))
    return layer


# ---------------------------------------------------------------- the paper
def draw_paper(d, cam, dx=0.0, dy=0.0):
    """A sheet on the desk: the desk fills the frame, the sheet is inset so its
    edges show, and it carries its own fibre texture."""
    d.polygon(cam.poly([(-200.0, -200.0), (W + 200.0, -200.0),
                        (W + 200.0, H + 200.0), (-200.0, H + 200.0)]), fill=DESK)
    x0, y0 = 46.0 + dx, -90.0 + dy
    x1, y1 = W - 46.0 + dx, H + 90.0 + dy
    # the sheet's shadow on the desk
    d.polygon(cam.poly([(x0 - 10.0, y0), (x0 + 2.0, y0), (x0 + 2.0, y1),
                        (x0 - 10.0, y1)]), fill=DESK_D)
    d.polygon(cam.poly([(x1 - 2.0, y0), (x1 + 12.0, y0), (x1 + 12.0, y1),
                        (x1 - 2.0, y1)]), fill=DESK_D)
    d.polygon(cam.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), fill=PAPER)
    # a faint fibre texture, fixed to the sheet so it travels with it
    g = 0
    y = y0
    while y < y1:
        x = x0 + 12.0 + ((g * 137) % 150)
        while x < x1:
            d.line(cam.poly([(x, y), (x + 26.0, y)]), fill=PAPER_D,
                   width=int(round(cam.w(1.6))))
            x += 150.0
        y += 78.0
        g += 1


def draw_ink(d, cam, pts, width=7.0):
    if len(pts) < 2:
        return
    d.line(cam.poly(pts), fill=BLUE, width=int(round(cam.w(width))), joint="curve")
    # a slightly darker wet edge under the stroke
    d.line(cam.poly([(x, y + 1.2) for x, y in pts]), fill=BLUE_D,
           width=int(round(cam.w(width * 0.45))), joint="curve")


# ---------------------------------------------------------------- caption
def caption(im, lines, alpha, size=96, y0=200):
    if alpha <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = ImageFont.truetype(LATIN, size)
    for i, txt in enumerate(lines):
        d.text((W // 2, y0 + i * 124), txt, font=f, fill=(255, 253, 246),
               anchor="mm", stroke_width=11, stroke_fill=INK)
    if alpha < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- render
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

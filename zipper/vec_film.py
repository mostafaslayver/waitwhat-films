"""The zipper interlock, drawn as flat vector in the Arabic explainer language.

The tooth silhouette is the approved one from zipper.py (same profile, same
throat notch, same rib and clamp), redrawn with smooth vector outlines, flat
fills and one light band per shape instead of pixels. The opposite row is the
same tooth rotated 180 degrees, half a pitch away, exactly as the approved
drawing has it, and the teeth are painted in height order so each claw reads as
hooked round its neighbour.

A camera pushes onto the joint instead of enlarging a sprite: every shape is
redrawn at the closer level, so the outlines stay the same weight and the
detail does not pixelate. A frame is a pure function of its time index, which
keeps the Actions shard split valid.

usage:
  python vec_film.py render OUT.mp4 [START END]
  python vec_film.py still T OUT.png
  python vec_film.py sheet OUT.png
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SS = 2
CW, CH = W * SS, H * SS
DUR = 7.0
FPS = 30

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    os.path.join(HERE, "..", "fireworks", "NotoSansArabic-Bold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
]

# ---------------------------------------------------------------- palette
INK      = (38, 24, 14)
SKY_TOP  = (36, 30, 62)
SKY_MID  = (118, 64, 84)
SKY_LOW  = (206, 130, 92)
SKY_FLOOR = (238, 182, 124)
GLOW_COL = (255, 200, 140)

TAPE_D   = (34, 44, 62)
TAPE_M   = (46, 60, 84)
TAPE_L   = (60, 78, 106)
TAPE_H   = (76, 96, 126)
STITCH   = (104, 124, 152)
CORD_D   = (92, 106, 128)
CORD_L   = (134, 150, 172)

PAL_LIT   = ((206, 152, 54), (236, 190, 92), (252, 230, 152), (150, 96, 24), (92, 56, 18))
PAL_DIM   = ((148, 108, 66), (176, 134, 84), (204, 166, 112), (104, 70, 32), (70, 42, 20))
BR_M     = (206, 152, 54)     # lit row
BR_L     = (236, 190, 92)
BR_H     = (252, 230, 152)
BR_D     = (150, 96, 24)
BR_X     = (120, 74, 18)
THROAT   = (92, 56, 18)


def shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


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


class Cam:
    def __init__(self, cx, cy, z):
        self.cx, self.cy, self.z = cx, cy, z

    def pt(self, x, y):
        return ((x - self.cx) * self.z * SS + CW * 0.5,
                (y - self.cy) * self.z * SS + CH * 0.5)

    def poly(self, pts):
        return [self.pt(x, y) for x, y in pts]

    def w(self, px):
        return max(1.0, px * self.z * SS)


def rrect(x0, y0, x1, y1, r, steps=5):
    r = min(r, abs(x1 - x0) * 0.5, abs(y1 - y0) * 0.5)
    pts = []
    for cx, cy, a0, a1 in ((x1 - r, y0 + r, -90, 0), (x1 - r, y1 - r, 0, 90),
                           (x0 + r, y1 - r, 90, 180), (x0 + r, y0 + r, 180, 270)):
        for k in range(steps + 1):
            a = math.radians(lerp(a0, a1, k / steps))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ---------------------------------------------------------------- geometry
SEAM = 540.0
K = 5.2                      # art units -> world units (art tooth: L 26, H 32)
TL = 26.0 * K                # tooth length, bead to tip
TH = 32.0 * K                # tooth height
HH = TH * 0.5
PITCH = 32.0 * K
BEAD_OFF = 13.0 * K
TAPE_W = 30.0 * K
BAND_TOP, BAND_BOT = 300.0, 2440.0

OFF_OPEN = 100.0             # row separation when the fastener is open
DROP = 26.0                  # the settle that seats each claw in the throat
HERO = 860.0

# the approved silhouette, local frame: x 0 at the bead, 1.05 at the tip,
# y -0.80 top to 0.66 bottom (in half-heights)
PROF = [
    (0.00, -0.46), (0.05, -0.68), (0.16, -0.76), (0.56, -0.76), (0.72, -0.80),
    (0.90, -0.78), (1.00, -0.62), (1.05, -0.30), (1.02, 0.10), (0.96, 0.44),
    (0.88, 0.56), (0.82, 0.44), (0.84, 0.10), (0.82, -0.24), (0.60, -0.30),
    (0.56, 0.20), (0.50, 0.52), (0.36, 0.64), (0.16, 0.66), (0.04, 0.58),
    (0.00, 0.40),
]
RIB     = [(0.15, -0.14), (0.56, -0.14), (0.56, 0.10), (0.15, 0.10)]
RIB_TOP = [(0.15, -0.14), (0.56, -0.14), (0.56, -0.06), (0.15, -0.06)]
RIB_BOT = [(0.15, 0.02), (0.56, 0.02), (0.56, 0.10), (0.15, 0.10)]
THROAT_P = [(0.56, -0.26), (0.83, -0.20), (0.83, -0.06), (0.56, -0.12)]
CLAMP    = [(0.050, -0.50), (0.082, -0.50), (0.082, 0.42), (0.050, 0.42)]
SLOT     = [(-0.02, -0.23), (0.048, -0.23), (0.048, 0.23), (-0.02, 0.23)]
CORDBIT  = [(0.008, -0.16), (0.034, -0.16), (0.034, 0.16), (0.008, 0.16)]


def tf(pts, bx, cy, sgn):
    """Local profile -> world. sgn=+1 for the left row, -1 for the right row
    (the same tooth rotated 180 degrees, as the approved drawing has it)."""
    return [(bx + sgn * u * TL, cy + sgn * v * HH) for u, v in pts]


def top_band(pts, depth):
    """A strip along the top edge of a polygon, `depth` world units thick."""
    return pts[:6] + [(x, y + depth) for x, y in reversed(pts[:6])]


# ---------------------------------------------------------------- background
def gradient(cam):
    ys = cam.cy + (np.arange(CH, dtype=np.float32) + 0.5 - CH * 0.5) / (cam.z * SS)
    t = np.clip((ys + 900.0) / 3600.0, 0.0, 1.0)
    stops = [(0.00, SKY_TOP), (0.42, SKY_MID), (0.76, SKY_LOW), (1.00, SKY_FLOOR)]
    lut = np.zeros((CH, 3), np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (t >= p0) & (t <= p1)
        f = np.clip((t[m] - p0) / (p1 - p0), 0, 1)[:, None]
        lut[m] = np.array(c0, np.float32) * (1 - f) + np.array(c1, np.float32) * f
    im = Image.fromarray(lut[:, None, :].astype(np.uint8), "RGB")
    return im.resize((CW, CH), Image.BILINEAR).convert("RGBA")


_glow_cache = {}


def glow_sprite(size=192):
    if size in _glow_cache:
        return _glow_cache[size]
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) * 0.5
    r = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    a = np.clip(1.0 - r, 0.0, 1.0) ** 2.4
    rgb = np.zeros((size, size, 4), np.uint8)
    rgb[..., 0], rgb[..., 1], rgb[..., 2] = GLOW_COL
    rgb[..., 3] = (a * 150).astype(np.uint8)
    im = Image.fromarray(rgb, "RGBA")
    _glow_cache[size] = im
    return im


def paste_glow(im, cam, wx, wy, world_r, strength=1.0):
    g = glow_sprite()
    cx, cy = cam.pt(wx, wy)
    size = int(world_r * cam.z * SS * 2)
    if size < 4:
        return
    g2 = g.resize((size, size), Image.BILINEAR)
    if strength < 1.0:
        g2.putalpha(g2.getchannel("A").point(lambda v: int(v * strength)))
    im.paste(g2, (int(cx - size / 2), int(cy - size / 2)), g2)


def sun_and_motes(im, cam, t):
    d = ImageDraw.Draw(im, "RGBA")
    sx, sy = cam.pt(SEAM + 6.0, 1460.0)
    r = 150.0 * cam.z * SS
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 216, 162, 120))
    for k in range(16):
        ph = (k * 0.37 + t * (0.05 + 0.012 * (k % 5))) % 1.0
        wx = 140.0 + ((k * 197) % 800)
        wy = BAND_BOT + 420.0 - ph * 1600.0
        px, py = cam.pt(wx, wy)
        rr = (2.0 + (k % 3)) * cam.z * SS * 0.85
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 228, 188, 90))


def band_shadow(im, cam, xl, xr):
    sil = [(xl, BAND_TOP - 10), (xr, BAND_TOP - 10), (xr, BAND_BOT + 10), (xl, BAND_BOT + 10)]
    for dx, dy, a in ((20, 36, 44), (12, 22, 40), (6, 11, 36)):
        layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon(cam.poly([(x + dx, y + dy) for x, y in sil]),
                                      fill=(26, 12, 26, a))
        im.alpha_composite(layer)


# ---------------------------------------------------------------- the band
def draw_tape(d, cam, x_edge, left, tension):
    """The tape: a woven fabric band with a stitched hem the teeth clamp onto."""
    x_out = x_edge - TAPE_W if left else x_edge + TAPE_W
    x0, x1 = (x_out, x_edge) if left else (x_edge, x_out)
    pts = rrect(x0, BAND_TOP, x1, BAND_BOT, 26.0)
    d.polygon(cam.poly(pts), fill=TAPE_M)

    # the fold: a lighter band along the hem, a darker one at the outer edge
    inner_lo = x_edge - 110.0 if left else x_edge
    d.polygon(cam.poly([(inner_lo, BAND_TOP), (inner_lo + 110.0, BAND_TOP),
                        (inner_lo + 110.0, BAND_BOT), (inner_lo, BAND_BOT)]), fill=TAPE_L)
    out_lo = x_out if left else x_out - 86.0
    d.polygon(cam.poly([(out_lo, BAND_TOP), (out_lo + 86.0, BAND_TOP),
                        (out_lo + 86.0, BAND_BOT), (out_lo, BAND_BOT)]), fill=shade(TAPE_M, 0.82))

    # the weave: fine lines across the tape
    step = 34.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step
        d.line(cam.poly([(x0 + 6.0, y), (x1 - 6.0, y)]), fill=shade(TAPE_L, 0.92),
               width=int(round(cam.w(1.6))))
        k += 1

    P = cam.poly(pts)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(5.0))), joint="curve")

    # the cord the teeth clamp onto, with the stitching that holds it
    cw = 30.0
    cx0 = x_edge - cw if left else x_edge
    cp = rrect(cx0, BAND_TOP, cx0 + cw, BAND_BOT, 12.0)
    d.polygon(cam.poly(cp), fill=CORD_D)
    d.polygon(cam.poly([(cx0 + 7.0, BAND_TOP), (cx0 + cw - 7.0, BAND_TOP),
                        (cx0 + cw - 7.0, BAND_BOT), (cx0 + 7.0, BAND_BOT)]), fill=CORD_L)
    Q = cam.poly(cp)
    d.line(Q + [Q[0]], fill=INK, width=int(round(cam.w(3.4))), joint="curve")

    step = 92.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step + 20.0
        sx = (x_edge - 74.0) if left else (x_edge + 74.0)
        lean = lerp(24.0, 8.0, tension)
        d.line(cam.poly([(sx, y), (sx + (-54.0 if left else 54.0), y + lean)]),
               fill=STITCH, width=int(round(cam.w(3.6))))
        k += 1


def draw_tooth(d, cam, bx, cy, sgn, pal):
    body = tf(PROF, bx, cy, sgn)
    fill, mid, hi, lo, thr = pal

    # a soft contact shadow so a tooth reads as sitting over its neighbour
    d.polygon(cam.poly([(x + 4.0, y + 7.0) for x, y in body]), fill=(26, 12, 8, 80))
    d.polygon(cam.poly(body), fill=fill)
    # a thin light band along the top edge, a thin shadow along the bottom
    d.polygon(cam.poly(top_band(body, 0.10 * HH)), fill=mid)
    d.polygon(cam.poly(top_band(body, 0.045 * HH)), fill=hi)
    # the rib forged along the body
    d.polygon(cam.poly(tf(RIB, bx, cy, sgn)), fill=mix(fill, hi, 0.16))
    d.polygon(cam.poly(tf(RIB_BOT, bx, cy, sgn)), fill=lo)
    # the throat behind the claw
    d.polygon(cam.poly(tf(THROAT_P, bx, cy, sgn)), fill=thr)
    # the clamp and the cord in its slot
    d.polygon(cam.poly(tf(CLAMP, bx, cy, sgn)), fill=shade(fill, 0.62))
    d.polygon(cam.poly(tf(SLOT, bx, cy, sgn)), fill=CORD_D)
    d.polygon(cam.poly(tf(CORDBIT, bx, cy, sgn)), fill=CORD_L)
    P = cam.poly(body)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(4.2))), joint="curve")


def draw_rows(cam, t, st):
    off, drop = st["off"], st["drop"]
    pitch = PITCH * st["pitch"]
    left_base = SEAM - BEAD_OFF - off
    right_base = SEAM + BEAD_OFF + off

    items = []
    y = BAND_TOP - pitch
    k = 0
    while y + k * pitch < BAND_BOT:
        items.append((y + k * pitch, -1))
        items.append((y + k * pitch + pitch * 0.5, +1))
        k += 1
    items.sort()

    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cy, row in items:
        if row < 0:
            draw_tooth(d, cam, left_base, cy + drop, +1, PAL_LIT)
        else:
            draw_tooth(d, cam, right_base, cy, -1, PAL_DIM)
    # a clean cutaway edge: nothing of the chain shows above the band's top
    y0 = int(round(cam.pt(0.0, BAND_TOP)[1]))
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).rectangle([0, y0, CW, CH], fill=255)
    layer.putalpha(Image.composite(layer.getchannel("A"),
                                   Image.new("L", (CW, CH), 0), mask))
    return layer


# ---------------------------------------------------------------- timing
def state(t):
    ap = smooth((t - 0.30) / 1.60)
    ps = smooth((t - 1.75) / 1.60)
    dr = smooth((t - 2.50) / 0.95)
    settle = 0.0
    if t > 3.45:
        u = clamp((t - 3.45) / 0.95)
        settle = math.sin(u * math.pi * 2.0) * 0.12 * (1.0 - u) ** 2
    pull = smooth((t - 4.35) / 2.20)
    return {
        "approach": ap, "pass": ps, "drop_p": dr,
        "off": OFF_OPEN * (1.0 - ap) + OFF_OPEN * 0.0 - ps * 0.0,
        "drop": (dr + settle) * DROP,
        "pitch": lerp(1.0, 0.965, pull),
        "pull": pull,
    }


def camera(t):
    z = 1.10 + 0.26 * out_cubic(clamp(t / 3.6)) + 0.24 * smooth(clamp((t - 3.2) / 3.6))
    # keep the band's cut top edge pinned just under the caption while pushing in
    return Cam(SEAM, BAND_TOP + 660.0 / z, z)


# ---------------------------------------------------------------- caption
def caption_for(t):
    if t < 2.10:
        return "التروس"
    if t < 4.35:
        return "بتقفل"
    return "بيشد"


def font(size):
    for p in FONT_CANDIDATES:
        p = os.path.abspath(p)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("no Arabic font found")


def draw_caption(im, t):
    txt = caption_for(t)
    idx = 0 if t < 2.10 else (1 if t < 4.35 else 2)
    start = (0.24, 2.10, 4.35)[idx]
    a = smooth((t - start) / 0.22)
    if a <= 0.0:
        return im
    s = lerp(0.88, 1.0, out_cubic(clamp((t - start) / 0.32)))
    f = font(int(round(116 * s)))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((W // 2, 196), txt, font=f, fill=(255, 253, 246), anchor="mm",
           stroke_width=max(3, int(round(10 * s))), stroke_fill=INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- frame
def frame(t):
    cam = camera(t)
    st = state(t)
    base = gradient(cam)

    xl = SEAM - BEAD_OFF - st["off"] - TAPE_W
    xr = SEAM + BEAD_OFF + st["off"] + TAPE_W

    paste_glow(base, cam, SEAM, 1200.0, 640.0, 0.5)
    sun_and_motes(base, cam, t)

    d = ImageDraw.Draw(base)
    draw_tape(d, cam, SEAM - BEAD_OFF - st["off"], True, st["pull"])
    draw_tape(d, cam, SEAM + BEAD_OFF + st["off"], False, st["pull"])
    base.alpha_composite(draw_rows(cam, t, st))
    d = ImageDraw.Draw(base)
    # the cut face at the top of the section, so the chain reads as sectioned
    x0 = SEAM - BEAD_OFF - st["off"] - TAPE_W
    x1 = SEAM + BEAD_OFF + st["off"] + TAPE_W
    d.line(cam.poly([(x0, BAND_TOP), (x1, BAND_TOP)]), fill=INK,
           width=int(round(cam.w(5.0))))
    d.line(cam.poly([(x0, BAND_TOP + 5.0), (x1, BAND_TOP + 5.0)]),
           fill=mix(TAPE_L, (255, 236, 200), 0.35), width=int(round(cam.w(2.4))))

    im = base.convert("RGB").resize((W, H), Image.LANCZOS)

The tooth silhouette is the approved one from zipper.py (same profile, same
throat notch, same rib and clamp), redrawn with smooth vector outlines, flat
fills and one light band per shape instead of pixels. The opposite row is the
same tooth rotated 180 degrees, half a pitch away, exactly as the approved
drawing has it, and the teeth are painted in height order so each claw reads as
hooked round its neighbour.

A camera pushes onto the joint instead of enlarging a sprite: every shape is
redrawn at the closer level, so the outlines stay the same weight and the
detail does not pixelate. A frame is a pure function of its time index, which
keeps the Actions shard split valid.

usage:
  python vec_film.py render OUT.mp4 [START END]
  python vec_film.py still T OUT.png
  python vec_film.py sheet OUT.png
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
SS = 2
CW, CH = W * SS, H * SS
DUR = 7.0
FPS = 30

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_CANDIDATES = [
    os.path.join(HERE, "..", "fireworks", "NotoSansArabic-Bold.ttf"),
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
]

# ---------------------------------------------------------------- palette
INK      = (38, 24, 14)
SKY_TOP  = (36, 30, 62)
SKY_MID  = (118, 64, 84)
SKY_LOW  = (206, 130, 92)
SKY_FLOOR = (238, 182, 124)
GLOW_COL = (255, 200, 140)

TAPE_D   = (34, 44, 62)
TAPE_M   = (46, 60, 84)
TAPE_L   = (60, 78, 106)
TAPE_H   = (76, 96, 126)
STITCH   = (104, 124, 152)
CORD_D   = (92, 106, 128)
CORD_L   = (134, 150, 172)

PAL_LIT   = ((206, 152, 54), (236, 190, 92), (252, 230, 152), (150, 96, 24), (92, 56, 18))
PAL_DIM   = ((148, 108, 66), (176, 134, 84), (204, 166, 112), (104, 70, 32), (70, 42, 20))
BR_M     = (206, 152, 54)     # lit row
BR_L     = (236, 190, 92)
BR_H     = (252, 230, 152)
BR_D     = (150, 96, 24)
BR_X     = (120, 74, 18)
THROAT   = (92, 56, 18)


def shade(c, f):
    return tuple(int(max(0, min(255, v * f))) for v in c)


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


class Cam:
    def __init__(self, cx, cy, z):
        self.cx, self.cy, self.z = cx, cy, z

    def pt(self, x, y):
        return ((x - self.cx) * self.z * SS + CW * 0.5,
                (y - self.cy) * self.z * SS + CH * 0.5)

    def poly(self, pts):
        return [self.pt(x, y) for x, y in pts]

    def w(self, px):
        return max(1.0, px * self.z * SS)


def rrect(x0, y0, x1, y1, r, steps=5):
    r = min(r, abs(x1 - x0) * 0.5, abs(y1 - y0) * 0.5)
    pts = []
    for cx, cy, a0, a1 in ((x1 - r, y0 + r, -90, 0), (x1 - r, y1 - r, 0, 90),
                           (x0 + r, y1 - r, 90, 180), (x0 + r, y0 + r, 180, 270)):
        for k in range(steps + 1):
            a = math.radians(lerp(a0, a1, k / steps))
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# ---------------------------------------------------------------- geometry
SEAM = 540.0
K = 5.2                      # art units -> world units (art tooth: L 26, H 32)
TL = 26.0 * K                # tooth length, bead to tip
TH = 32.0 * K                # tooth height
HH = TH * 0.5
PITCH = 32.0 * K
BEAD_OFF = 13.0 * K
TAPE_W = 30.0 * K
BAND_TOP, BAND_BOT = 300.0, 2440.0

OFF_OPEN = 100.0             # row separation when the fastener is open
DROP = 26.0                  # the settle that seats each claw in the throat
HERO = 860.0

# the approved silhouette, local frame: x 0 at the bead, 1.05 at the tip,
# y -0.80 top to 0.66 bottom (in half-heights)
PROF = [
    (0.00, -0.46), (0.05, -0.68), (0.16, -0.76), (0.56, -0.76), (0.72, -0.80),
    (0.90, -0.78), (1.00, -0.62), (1.05, -0.30), (1.02, 0.10), (0.96, 0.44),
    (0.88, 0.56), (0.82, 0.44), (0.84, 0.10), (0.82, -0.24), (0.60, -0.30),
    (0.56, 0.20), (0.50, 0.52), (0.36, 0.64), (0.16, 0.66), (0.04, 0.58),
    (0.00, 0.40),
]
RIB     = [(0.15, -0.14), (0.56, -0.14), (0.56, 0.10), (0.15, 0.10)]
RIB_TOP = [(0.15, -0.14), (0.56, -0.14), (0.56, -0.06), (0.15, -0.06)]
RIB_BOT = [(0.15, 0.02), (0.56, 0.02), (0.56, 0.10), (0.15, 0.10)]
THROAT_P = [(0.56, -0.26), (0.83, -0.20), (0.83, -0.06), (0.56, -0.12)]
CLAMP    = [(0.050, -0.50), (0.082, -0.50), (0.082, 0.42), (0.050, 0.42)]
SLOT     = [(-0.02, -0.23), (0.048, -0.23), (0.048, 0.23), (-0.02, 0.23)]
CORDBIT  = [(0.008, -0.16), (0.034, -0.16), (0.034, 0.16), (0.008, 0.16)]


def tf(pts, bx, cy, sgn):
    """Local profile -> world. sgn=+1 for the left row, -1 for the right row
    (the same tooth rotated 180 degrees, as the approved drawing has it)."""
    return [(bx + sgn * u * TL, cy + sgn * v * HH) for u, v in pts]


def top_band(pts, depth):
    """A strip along the top edge of a polygon, `depth` world units thick."""
    return pts[:6] + [(x, y + depth) for x, y in reversed(pts[:6])]


# ---------------------------------------------------------------- background
def gradient(cam):
    ys = cam.cy + (np.arange(CH, dtype=np.float32) + 0.5 - CH * 0.5) / (cam.z * SS)
    t = np.clip((ys + 900.0) / 3600.0, 0.0, 1.0)
    stops = [(0.00, SKY_TOP), (0.42, SKY_MID), (0.76, SKY_LOW), (1.00, SKY_FLOOR)]
    lut = np.zeros((CH, 3), np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (t >= p0) & (t <= p1)
        f = np.clip((t[m] - p0) / (p1 - p0), 0, 1)[:, None]
        lut[m] = np.array(c0, np.float32) * (1 - f) + np.array(c1, np.float32) * f
    im = Image.fromarray(lut[:, None, :].astype(np.uint8), "RGB")
    return im.resize((CW, CH), Image.BILINEAR).convert("RGBA")


_glow_cache = {}


def glow_sprite(size=192):
    if size in _glow_cache:
        return _glow_cache[size]
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) * 0.5
    r = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    a = np.clip(1.0 - r, 0.0, 1.0) ** 2.4
    rgb = np.zeros((size, size, 4), np.uint8)
    rgb[..., 0], rgb[..., 1], rgb[..., 2] = GLOW_COL
    rgb[..., 3] = (a * 150).astype(np.uint8)
    im = Image.fromarray(rgb, "RGBA")
    _glow_cache[size] = im
    return im


def paste_glow(im, cam, wx, wy, world_r, strength=1.0):
    g = glow_sprite()
    cx, cy = cam.pt(wx, wy)
    size = int(world_r * cam.z * SS * 2)
    if size < 4:
        return
    g2 = g.resize((size, size), Image.BILINEAR)
    if strength < 1.0:
        g2.putalpha(g2.getchannel("A").point(lambda v: int(v * strength)))
    im.paste(g2, (int(cx - size / 2), int(cy - size / 2)), g2)


def sun_and_motes(im, cam, t):
    d = ImageDraw.Draw(im, "RGBA")
    sx, sy = cam.pt(SEAM + 6.0, 1460.0)
    r = 150.0 * cam.z * SS
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 216, 162, 120))
    for k in range(16):
        ph = (k * 0.37 + t * (0.05 + 0.012 * (k % 5))) % 1.0
        wx = 140.0 + ((k * 197) % 800)
        wy = BAND_BOT + 420.0 - ph * 1600.0
        px, py = cam.pt(wx, wy)
        rr = (2.0 + (k % 3)) * cam.z * SS * 0.85
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 228, 188, 90))


def band_shadow(im, cam, xl, xr):
    sil = [(xl, BAND_TOP - 10), (xr, BAND_TOP - 10), (xr, BAND_BOT + 10), (xl, BAND_BOT + 10)]
    for dx, dy, a in ((20, 36, 44), (12, 22, 40), (6, 11, 36)):
        layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        ImageDraw.Draw(layer).polygon(cam.poly([(x + dx, y + dy) for x, y in sil]),
                                      fill=(26, 12, 26, a))
        im.alpha_composite(layer)


# ---------------------------------------------------------------- the band
def draw_tape(d, cam, x_edge, left, tension):
    """The tape: a woven fabric band with a stitched hem the teeth clamp onto."""
    x_out = x_edge - TAPE_W if left else x_edge + TAPE_W
    x0, x1 = (x_out, x_edge) if left else (x_edge, x_out)
    pts = rrect(x0, BAND_TOP, x1, BAND_BOT, 26.0)
    d.polygon(cam.poly(pts), fill=TAPE_M)

    # the fold: a lighter band along the hem, a darker one at the outer edge
    inner_lo = x_edge - 110.0 if left else x_edge
    d.polygon(cam.poly([(inner_lo, BAND_TOP), (inner_lo + 110.0, BAND_TOP),
                        (inner_lo + 110.0, BAND_BOT), (inner_lo, BAND_BOT)]), fill=TAPE_L)
    out_lo = x_out if left else x_out - 86.0
    d.polygon(cam.poly([(out_lo, BAND_TOP), (out_lo + 86.0, BAND_TOP),
                        (out_lo + 86.0, BAND_BOT), (out_lo, BAND_BOT)]), fill=shade(TAPE_M, 0.82))

    # the weave: fine lines across the tape
    step = 34.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step
        d.line(cam.poly([(x0 + 6.0, y), (x1 - 6.0, y)]), fill=shade(TAPE_L, 0.92),
               width=int(round(cam.w(1.6))))
        k += 1

    P = cam.poly(pts)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(5.0))), joint="curve")

    # the cord the teeth clamp onto, with the stitching that holds it
    cw = 30.0
    cx0 = x_edge - cw if left else x_edge
    cp = rrect(cx0, BAND_TOP, cx0 + cw, BAND_BOT, 12.0)
    d.polygon(cam.poly(cp), fill=CORD_D)
    d.polygon(cam.poly([(cx0 + 7.0, BAND_TOP), (cx0 + cw - 7.0, BAND_TOP),
                        (cx0 + cw - 7.0, BAND_BOT), (cx0 + 7.0, BAND_BOT)]), fill=CORD_L)
    Q = cam.poly(cp)
    d.line(Q + [Q[0]], fill=INK, width=int(round(cam.w(3.4))), joint="curve")

    step = 92.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step + 20.0
        sx = (x_edge - 74.0) if left else (x_edge + 74.0)
        lean = lerp(24.0, 8.0, tension)
        d.line(cam.poly([(sx, y), (sx + (-54.0 if left else 54.0), y + lean)]),
               fill=STITCH, width=int(round(cam.w(3.6))))
        k += 1


def draw_tooth(d, cam, bx, cy, sgn, pal):
    body = tf(PROF, bx, cy, sgn)
    fill, mid, hi, lo, thr = pal

    # a soft contact shadow so a tooth reads as sitting over its neighbour
    d.polygon(cam.poly([(x + 4.0, y + 7.0) for x, y in body]), fill=(26, 12, 8, 80))
    d.polygon(cam.poly(body), fill=fill)
    # a thin light band along the top edge, a thin shadow along the bottom
    d.polygon(cam.poly(top_band(body, 0.10 * HH)), fill=mid)
    d.polygon(cam.poly(top_band(body, 0.045 * HH)), fill=hi)
    # the rib forged along the body
    d.polygon(cam.poly(tf(RIB, bx, cy, sgn)), fill=mix(fill, hi, 0.16))
    d.polygon(cam.poly(tf(RIB_BOT, bx, cy, sgn)), fill=lo)
    # the throat behind the claw
    d.polygon(cam.poly(tf(THROAT_P, bx, cy, sgn)), fill=thr)
    # the clamp and the cord in its slot
    d.polygon(cam.poly(tf(CLAMP, bx, cy, sgn)), fill=shade(fill, 0.62))
    d.polygon(cam.poly(tf(SLOT, bx, cy, sgn)), fill=CORD_D)
    d.polygon(cam.poly(tf(CORDBIT, bx, cy, sgn)), fill=CORD_L)
    P = cam.poly(body)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(4.2))), joint="curve")


def draw_rows(cam, t, st):
    off, drop = st["off"], st["drop"]
    pitch = PITCH * st["pitch"]
    left_base = SEAM - BEAD_OFF - off
    right_base = SEAM + BEAD_OFF + off

    items = []
    y = BAND_TOP - pitch
    k = 0
    while y + k * pitch < BAND_BOT:
        items.append((y + k * pitch, -1))
        items.append((y + k * pitch + pitch * 0.5, +1))
        k += 1
    items.sort()

    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for cy, row in items:
        if row < 0:
            draw_tooth(d, cam, left_base, cy + drop, +1, PAL_LIT)
        else:
            draw_tooth(d, cam, right_base, cy, -1, PAL_DIM)
    # a clean cutaway edge: nothing of the chain shows above the band's top
    y0 = int(round(cam.pt(0.0, BAND_TOP)[1]))
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).rectangle([0, y0, CW, CH], fill=255)
    layer.putalpha(Image.composite(layer.getchannel("A"),
                                   Image.new("L", (CW, CH), 0), mask))
    return layer


# ---------------------------------------------------------------- timing
def state(t):
    ap = smooth((t - 0.30) / 1.60)
    ps = smooth((t - 1.75) / 1.60)
    dr = smooth((t - 2.50) / 0.95)
    settle = 0.0
    if t > 3.45:
        u = clamp((t - 3.45) / 0.95)
        settle = math.sin(u * math.pi * 2.0) * 0.12 * (1.0 - u) ** 2
    pull = smooth((t - 4.35) / 2.20)
    return {
        "approach": ap, "pass": ps, "drop_p": dr,
        "off": OFF_OPEN * (1.0 - ap) + OFF_OPEN * 0.0 - ps * 0.0,
        "drop": (dr + settle) * DROP,
        "pitch": lerp(1.0, 0.965, pull),
        "pull": pull,
    }


def camera(t):
    z = 1.10 + 0.26 * out_cubic(clamp(t / 3.6)) + 0.24 * smooth(clamp((t - 3.2) / 3.6))
    # keep the band's cut top edge pinned just under the caption while pushing in
    return Cam(SEAM, BAND_TOP + 660.0 / z, z)


# ---------------------------------------------------------------- caption
def caption_for(t):
    if t < 2.10:
        return "التروس"
    if t < 4.35:
        return "بتقفل"
    return "بيشد"


def font(size):
    for p in FONT_CANDIDATES:
        p = os.path.abspath(p)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    raise SystemExit("no Arabic font found")


def draw_caption(im, t):
    txt = caption_for(t)
    idx = 0 if t < 2.10 else (1 if t < 4.35 else 2)
    start = (0.24, 2.10, 4.35)[idx]
    a = smooth((t - start) / 0.22)
    if a <= 0.0:
        return im
    s = lerp(0.88, 1.0, out_cubic(clamp((t - start) / 0.32)))
    f = font(int(round(116 * s)))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((W // 2, 196), txt, font=f, fill=(255, 253, 246), anchor="mm",
           stroke_width=max(3, int(round(10 * s))), stroke_fill=INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- frame
def frame(t):
    cam = camera(t)
    st = state(t)
    base = gradient(cam)

    xl = SEAM - BEAD_OFF - st["off"] - TAPE_W
    xr = SEAM + BEAD_OFF + st["off"] + TAPE_W

    paste_glow(base, cam, SEAM, 1200.0, 640.0, 0.5)
    sun_and_motes(base, cam, t)

    d = ImageDraw.Draw(base)
    # the garment behind the seam: a lining panel, so an open seam shows fabric
    # and shadow rather than a hole through to the backdrop
    lx = SEAM - BEAD_OFF - st["off"]
    rx = SEAM + BEAD_OFF + st["off"]
    d.polygon(cam.poly([(lx - 6.0, BAND_TOP), (rx + 6.0, BAND_TOP),
                        (rx + 6.0, BAND_BOT), (lx - 6.0, BAND_BOT)]), fill=(28, 36, 52))
    gap = max(6.0, (rx - lx) * 0.5)
    d.polygon(cam.poly([(SEAM - gap, BAND_TOP), (SEAM + gap, BAND_TOP),
                        (SEAM + gap, BAND_BOT), (SEAM - gap, BAND_BOT)]), fill=(22, 28, 42))
    for side in (-1, 1):
        x = SEAM + side * gap
        d.line(cam.poly([(x, BAND_TOP), (x, BAND_BOT)]), fill=(16, 20, 30),
               width=int(round(cam.w(10.0))))
    draw_tape(d, cam, SEAM - BEAD_OFF - st["off"], True, st["pull"])
    draw_tape(d, cam, SEAM + BEAD_OFF + st["off"], False, st["pull"])
    base.alpha_composite(draw_rows(cam, t, st))
    d = ImageDraw.Draw(base)
    # the cut face at the top of the section, so the chain reads as sectioned
    x0 = SEAM - BEAD_OFF - st["off"] - TAPE_W
    x1 = SEAM + BEAD_OFF + st["off"] + TAPE_W
    d.line(cam.poly([(x0, BAND_TOP), (x1, BAND_TOP)]), fill=INK,
           width=int(round(cam.w(5.0))))
    d.line(cam.poly([(x0, BAND_TOP + 5.0), (x1, BAND_TOP + 5.0)]),
           fill=mix(TAPE_L, (255, 236, 200), 0.35), width=int(round(cam.w(2.4))))

    im = base.convert("RGB").resize((W, H), Image.LANCZOS)
    return draw_caption(im, t)


# ---------------------------------------------------------------- entry
def render(out, a=None, b=None):
    total = int(round(DUR * FPS))
    a = 0 if a is None else a
    b = total if b is None else b
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
           "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-x264-params", "keyint=%d:min-keyint=%d" % (FPS, FPS), out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(frame(i / float(FPS)).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed writing %s" % out)
    print("wrote %s frames %d-%d of %d" % (out, a, b, total))


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "still":
        frame(float(args[1])).save(args[2])
        print("wrote %s at t=%s" % (args[2], args[1]))
        return
    if args[0] == "sheet":
        times = [0.5, 1.5, 2.5, 3.2, 3.8, 4.9, 6.5]
        thumbs = [frame(t).resize((W // 3, H // 3), Image.LANCZOS) for t in times]
        cols, rows = 4, (len(thumbs) + 3) // 4
        sheet = Image.new("RGB", (cols * W // 3, rows * H // 3), (0, 0, 0))
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * W // 3, (i // cols) * H // 3))
        sheet.save(args[1])
        print("wrote %s" % args[1])
        return
    if args[0] == "render":
        a = int(args[2]) if len(args) > 2 else None
        b = int(args[3]) if len(args) > 3 else None
        render(args[1], a, b)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

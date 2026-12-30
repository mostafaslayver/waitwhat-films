"""The zipper interlock as flat vector, with the slider doing the closing.

The slider is held in frame and the chain travels through it: below the body
the two rows are open and the tapes are apart, through the body the wedge
gathers them, and just above its exit the teeth finish meshing in its wake.
The chain runs the full height of the frame and ends at a top stop, so the
plain tape carries on above the teeth and the caption sits over that tape,
clear of the chain.

The loop is exact: the chain scrolls by exactly SCROLL_PITCHES pitches per
cycle, the tapes' shape is fixed by height, and the camera returns to its
start zoom, so frame 0 and the frame after the last one are the same picture.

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

TAPE_M   = (46, 60, 84)
TAPE_L   = (60, 78, 106)
TAPE_D   = (34, 44, 62)
STITCH   = (104, 124, 152)
CORD_D   = (92, 106, 128)
CORD_L   = (134, 150, 172)
LINING   = (24, 31, 46)

PAL_LIT = ((206, 152, 54), (236, 190, 92), (252, 230, 152), (150, 96, 24), (92, 56, 18))
PAL_DIM = ((148, 108, 66), (176, 134, 84), (204, 166, 112), (104, 70, 32), (70, 42, 20))
SL_F    = (198, 168, 122)
SL_M    = (168, 138, 96)
SL_H    = (238, 218, 174)
SL_D    = (104, 82, 52)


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
K = 5.2
TL = 26.0 * K
TH = 32.0 * K
HH = TH * 0.5
PITCH = 32.0 * K
BEAD_OFF = 13.0 * K
TAPE_W = 30.0 * K

BAND_TOP, BAND_BOT = -420.0, 2460.0
TOP_STOP = -872.0         # the chain runs past the top of frame: no bare channel
SLIDER_Y = 980.0          # the slider is held here while the chain travels
OFF_OPEN = 104.0          # row separation well below the slider
SCROLL_PITCHES = 3        # pitches of travel per loop

MOUTH_Y = SLIDER_Y + 132.0
EXIT_Y = SLIDER_Y - 158.0
MESH_BAND = 120.0         # the last of the mesh, visible above the exit

PROF = [
    (0.00, -0.46), (0.05, -0.68), (0.16, -0.76), (0.56, -0.76), (0.72, -0.80),
    (0.90, -0.78), (1.00, -0.62), (1.05, -0.30), (1.02, 0.10), (0.96, 0.44),
    (0.88, 0.56), (0.82, 0.44), (0.84, 0.10), (0.82, -0.24), (0.60, -0.30),
    (0.56, 0.20), (0.50, 0.52), (0.36, 0.64), (0.16, 0.66), (0.04, 0.58),
    (0.00, 0.40),
]
RIB     = [(0.15, -0.14), (0.56, -0.14), (0.56, 0.10), (0.15, 0.10)]
RIB_BOT = [(0.15, 0.02), (0.56, 0.02), (0.56, 0.10), (0.15, 0.10)]
THROAT_P = [(0.56, -0.26), (0.83, -0.20), (0.83, -0.06), (0.56, -0.12)]
CLAMP    = [(0.050, -0.50), (0.082, -0.50), (0.082, 0.42), (0.050, 0.42)]
SLOT     = [(-0.02, -0.23), (0.048, -0.23), (0.048, 0.23), (-0.02, 0.23)]
CORDBIT  = [(0.008, -0.16), (0.034, -0.16), (0.034, 0.16), (0.008, 0.16)]


def tf(pts, bx, cy, sgn, hs=1.0, xs=1.0):
    return [(bx + sgn * u * TL * xs, cy + sgn * v * HH * hs) for u, v in pts]


def gap_of(y):
    """The tapes are parallel, full height, constant width: only the gap between
    the two rows of teeth changes, never the fabric."""
    return BEAD_OFF


def off_of(y):
    """Lateral separation of the two rows at height y: wide open below the
    slider's mouth, gathered through the body, meshed above its exit."""
    if y >= MOUTH_Y:
        return OFF_OPEN
    if y > EXIT_Y:
        return OFF_OPEN * lerp(1.0, 0.30, smooth((MOUTH_Y - y) / (MOUTH_Y - EXIT_Y)))
    if y > EXIT_Y - MESH_BAND:
        return OFF_OPEN * 0.30 * (1.0 - smooth((EXIT_Y - y) / MESH_BAND))
    return 0.0


def top_band(pts, depth):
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
    sx, sy = cam.pt(SEAM + 6.0, 1520.0)
    r = 150.0 * cam.z * SS
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 216, 162, 110))
    for k in range(16):
        ph = (k * 0.37 + (t / DUR) * (1.0 + (k % 3))) % 1.0
        wx = 120.0 + ((k * 197) % 840)
        wy = BAND_BOT + 380.0 - ph * 1700.0
        px, py = cam.pt(wx, wy)
        rr = (2.0 + (k % 3)) * cam.z * SS * 0.85
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 228, 188, 80))


# ---------------------------------------------------------------- the band
def draw_tape(d, cam, sign, scroll):
    ys = []
    y = BAND_TOP
    while y <= BAND_BOT:
        ys.append(y)
        y += 36.0
    inner = [(SEAM + sign * (gap_of(y) + off_of(y)), y) for y in ys]
    outer = [(x + sign * TAPE_W, y) for x, y in inner]

    d.polygon(cam.poly(inner + list(reversed(outer))), fill=TAPE_M)
    # a lighter fold along the hem, a darker one at the outer edge
    fold_in = [(x + sign * 96.0, y) for x, y in inner]
    d.polygon(cam.poly(inner + list(reversed(fold_in))), fill=TAPE_L)
    edge_out = [(x + sign * 80.0, y) for x, y in outer]
    d.polygon(cam.poly(outer + list(reversed(edge_out))), fill=shade(TAPE_M, 0.84))

    # the weave travels with the chain
    step = SCROLL_PITCHES * PITCH / 15.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step + (scroll % step)
        row = [(SEAM + sign * (gap_of(y) + off_of(y)) + 4.0, y),
               (SEAM + sign * (gap_of(y) + off_of(y)) + sign * (TAPE_W - 8.0), y)]
        d.line(cam.poly(row), fill=shade(TAPE_L, 0.9), width=int(round(cam.w(1.6))))
        k += 1

    d.line(cam.poly(inner + list(reversed(outer))) + [cam.poly(inner)[0]], fill=INK,
           width=int(round(cam.w(4.6))), joint="curve")

    # the cord the teeth clamp onto
    cord_in = [(x + sign * 30.0, y) for x, y in inner]
    d.polygon(cam.poly(inner + list(reversed(cord_in))), fill=CORD_D)
    cord_hi = [(x + sign * 7.0, y) for x, y in inner]
    cord_hi2 = [(x + sign * 23.0, y) for x, y in inner]
    d.polygon(cam.poly(cord_hi + list(reversed(cord_hi2))), fill=CORD_L)
    d.line(cam.poly(inner + list(reversed(cord_in))) + [cam.poly(inner)[0]], fill=INK,
           width=int(round(cam.w(3.0))), joint="curve")

    # stitching, travelling with the weave
    step = SCROLL_PITCHES * PITCH / 4.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step + (scroll % step) + 20.0
        sx = SEAM + sign * (gap_of(y) + off_of(y)) + sign * 74.0
        d.line(cam.poly([(sx, y), (sx + sign * 54.0, y + 8.0)]),
               fill=STITCH, width=int(round(cam.w(3.6))))
        k += 1


def draw_tooth(d, cam, bx, cy, sgn, pal, hs=1.0, xs=1.0):
    body = tf(PROF, bx, cy, sgn, hs, xs)
    fill, mid, hi, lo, thr = pal
    d.polygon(cam.poly([(x + 6.0, y + 11.0) for x, y in body]), fill=(24, 10, 6, 120))
    d.polygon(cam.poly(body), fill=fill)
    d.polygon(cam.poly(top_band(body, 0.10 * HH * hs)), fill=mid)
    d.polygon(cam.poly(top_band(body, 0.045 * HH * hs)), fill=hi)
    d.polygon(cam.poly(tf(RIB, bx, cy, sgn, hs, xs)), fill=mix(fill, hi, 0.16))
    d.polygon(cam.poly(tf(RIB_BOT, bx, cy, sgn, hs, xs)), fill=lo)
    d.polygon(cam.poly(tf(THROAT_P, bx, cy, sgn, hs, xs)), fill=thr)
    d.polygon(cam.poly(tf(CLAMP, bx, cy, sgn, hs, xs)), fill=shade(fill, 0.62))
    d.polygon(cam.poly(tf(SLOT, bx, cy, sgn, hs, xs)), fill=CORD_D)
    d.polygon(cam.poly(tf(CORDBIT, bx, cy, sgn, hs, xs)), fill=CORD_L)
    P = cam.poly(body)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(4.2))), joint="curve")


def draw_rows(cam, scroll):
    items = []
    y0 = TOP_STOP - PITCH * 6
    k = 0
    while y0 + k * PITCH + scroll < BAND_BOT + PITCH * 4:
        y = y0 + k * PITCH + scroll
        items.append((y, -1))
        items.append((y + PITCH * 0.5, +1))
        k += 1
    items = [(y, r) for y, r in items if y > TOP_STOP - PITCH * 0.5]
    items.sort()

    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # above the exit the two rows are closed: a solid backing so the claw
    # hollows read as shadow between teeth, never as an open channel
    back = mix(PAL_DIM[0], PAL_DIM[3], 0.45)
    d.polygon(cam.poly([(SEAM - BEAD_OFF - 3.0, BAND_TOP), (SEAM + BEAD_OFF + 3.0, BAND_TOP),
                        (SEAM + BEAD_OFF + 3.0, EXIT_Y - 40.0), (SEAM - BEAD_OFF - 3.0, EXIT_Y - 40.0)]),
              fill=back)
    for y, row in items:
        o = off_of(y)
        # above the slider the teeth are drawn flat enough to alternate without
        # overlapping; they grow to full size as they leave the slider's mouth
        u = smooth((y - (EXIT_Y - MESH_BAND)) / (MOUTH_Y - (EXIT_Y - MESH_BAND)))
        hs = 0.66 + 0.34 * u      # closed: squat enough that neighbours never overlap
        xs = 0.94                  # closed: each tooth spans the channel to the centre
        if row < 0:
            draw_tooth(d, cam, SEAM - BEAD_OFF - o, y, +1, PAL_LIT, hs, xs)
        else:
            draw_tooth(d, cam, SEAM + BEAD_OFF + o, y, -1, PAL_DIM, hs, xs)
    # above the exit the two rows touch: a thin seam line, not a channel
    d.line(cam.poly([(SEAM, BAND_TOP), (SEAM, EXIT_Y)]), fill=INK,
           width=int(round(cam.w(2.4))))
    return layer


def draw_slider(d, cam):
    """The slider: a wedge that gathers the two rows. Wide mouth at the bottom,
    two channels running up, one narrow exit at the top, and the pull tab."""
    top, bot = EXIT_Y - 26.0, MOUTH_Y + 16.0
    wt, wb = BEAD_OFF + 26.0, BEAD_OFF + 58.0

    body = ([(SEAM - wt, top + 34.0), (SEAM - wt + 14.0, top), (SEAM + wt - 14.0, top),
             (SEAM + wt, top + 34.0), (SEAM + wb, bot - 44.0), (SEAM + wb - 26.0, bot),
             (SEAM - wb + 26.0, bot), (SEAM - wb, bot - 44.0)])
    d.polygon(cam.poly(body), fill=SL_F)
    # the top face catches the light, the flanks fall away
    d.polygon(cam.poly([(SEAM - wt + 10.0, top + 6.0), (SEAM + wt - 10.0, top + 6.0),
                        (SEAM + wt - 16.0, top + 54.0), (SEAM - wt + 16.0, top + 54.0)]),
              fill=SL_H)
    d.polygon(cam.poly([(SEAM + wt - 30.0, top + 60.0), (SEAM + wb - 8.0, bot - 30.0),
                        (SEAM + wb - 26.0, bot), (SEAM + wt - 46.0, top + 80.0)]),
              fill=SL_M)

    # two channels, converging to the single exit
    for s in (-1, 1):
        ch = [(SEAM + s * (wb - 22.0), bot), (SEAM + s * (wb - 58.0), bot),
              (SEAM + s * 26.0, top + 40.0), (SEAM + s * 50.0, top + 40.0)]
        d.polygon(cam.poly(ch), fill=SL_D)
        d.line(cam.poly([(SEAM + s * (wb - 58.0), bot), (SEAM + s * 50.0, top + 40.0)]),
               fill=SL_H, width=int(round(cam.w(3.0))))
    # the exit slot, cut into the body's own top face
    d.polygon(cam.poly(rrect(SEAM - 20.0, top + 12.0, SEAM + 20.0, top + 44.0, 8.0)), fill=SL_D)

    P = cam.poly(body)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(5.0))), joint="curve")

    # the pull tab, hanging off the bridge
    tab = rrect(SEAM - 34.0, bot - 4.0, SEAM + 34.0, bot + 208.0, 20.0)
    cx, cy = SEAM, bot + 20.0
    ang = math.radians(7.0)
    tab = [(cx + (x - cx) * math.cos(ang) - (y - cy) * math.sin(ang),
            cy + (x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)) for x, y in tab]
    d.polygon(cam.poly(tab), fill=SL_F)
    d.polygon(cam.poly([(x + 6.0, y + 10.0) for x, y in tab[:len(tab) // 2]]
                       + [(x - 6.0, y - 10.0) for x, y in reversed(tab[:len(tab) // 2])]),
              fill=SL_H)
    Q = cam.poly(tab)
    d.line(Q + [Q[0]], fill=INK, width=int(round(cam.w(4.6))), joint="curve")
    hole = rrect(SEAM - 18.0, bot + 40.0, SEAM + 18.0, bot + 80.0, 16.0)
    hole = [(cx + (x - cx) * math.cos(ang) - (y - cy) * math.sin(ang),
             cy + (x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)) for x, y in hole]
    d.polygon(cam.poly(hole), fill=SL_D)
    d.line(cam.poly(hole) + [cam.poly(hole)[0]], fill=INK,
           width=int(round(cam.w(2.6))), joint="curve")


# ---------------------------------------------------------------- timing
def state(t):
    """The chain travels; the slider and the tapes' shape stay put. Exactly
    SCROLL_PITCHES pitches per cycle, so the loop closes on itself."""
    return {"scroll": (t / DUR) * SCROLL_PITCHES * PITCH}


def camera(t):
    z = 1.52 + 0.05 * (0.5 - 0.5 * math.cos(2.0 * math.pi * t / DUR))
    return Cam(SEAM, SLIDER_Y - 190.0 / z, z)


# ---------------------------------------------------------------- caption
def caption_for(t):
    if t < 2.05:
        return "التروس"
    if t < 4.40:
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
    idx = 0 if t < 2.05 else (1 if t < 4.40 else 2)
    start = (0.22, 2.05, 4.40)[idx]
    a = smooth((t - start) / 0.22)
    if idx == 2:
        a *= 1.0 - smooth((t - 6.55) / 0.30)
    if a <= 0.001:
        return im
    s = lerp(0.9, 1.0, out_cubic(clamp((t - start) / 0.30)))
    f = font(int(round(116 * s)))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((W // 2, 200), txt, font=f, fill=(255, 253, 246), anchor="mm",
           stroke_width=max(3, int(round(10 * s))), stroke_fill=INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- frame
def frame(t):
    cam = camera(t)
    st = state(t)
    base = gradient(cam)

    paste_glow(base, cam, SEAM, 1200.0, 620.0, 0.45)
    sun_and_motes(base, cam, t)

    d = ImageDraw.Draw(base)
    # the garment behind the seam
    xl = SEAM - BEAD_OFF - OFF_OPEN - TAPE_W
    xr = SEAM + BEAD_OFF + OFF_OPEN + TAPE_W
    d.polygon(cam.poly([(SEAM - BEAD_OFF - OFF_OPEN - 8.0, BAND_TOP),
                        (SEAM + BEAD_OFF + OFF_OPEN + 8.0, BAND_TOP),
                        (SEAM + BEAD_OFF + OFF_OPEN + 8.0, BAND_BOT),
                        (SEAM - BEAD_OFF - OFF_OPEN - 8.0, BAND_BOT)]), fill=LINING)

    draw_tape(d, cam, -1, st["scroll"])
    draw_tape(d, cam, +1, st["scroll"])
    base.alpha_composite(draw_rows(cam, st["scroll"]))
    d = ImageDraw.Draw(base)

    draw_slider(d, cam)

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
        times = [0.0, 1.2, 2.6, 3.6, 4.8, 6.0, 6.97]
        thumbs = [frame(t).resize((W // 3, H // 3), Image.LANCZOS) for t in times]
        cols, rows = 4, (len(thumbs) + 3) // 4
        sheet = Image.new("RGB", (cols * W // 3, rows * H // 3), (0, 0, 0))
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * W // 3, (i // cols) * H // 3))
        sheet.save(args[1])
        print("wrote %s" % args[1])
        return
    if args[0] == "render":
        a = int(args[2]) if len(args) > 2 and args[2] else None
        b = int(args[3]) if len(args) > 3 and args[3] else None
        render(args[1], a, b)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

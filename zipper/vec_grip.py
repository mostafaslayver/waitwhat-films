"""The grip, at close-up: two teeth of one row with a real gap between them, and
one tooth of the other row whose head goes into that gap. The gap is the socket;
its walls are the two teeth's facing flanks, and they close onto the head.

Two bands of tape run the full height, the cord lies along each band's inner
edge, and every tooth is crimped onto the cord with two staples.

usage:
  python vec_grip.py still T OUT.png
  python vec_grip.py render OUT.mp4 [START END]
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vec_film as vf

SEAM = vf.SEAM
W, H, FPS = vf.W, vf.H, vf.FPS
DUR = 12.0
LANG = os.environ.get("GRIP_LANG", "en")
Cam = vf.Cam
INK = vf.INK
PAL_LIT, PAL_DIM = vf.PAL_LIT, vf.PAL_DIM
CORD_L, CORD_D = vf.CORD_D, (80, 94, 116)
TAPE_M, TAPE_D, TAPE_L, STITCH = vf.TAPE_M, vf.TAPE_D, vf.TAPE_L, vf.STITCH
mix, shade = vf.mix, vf.shade
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

JY = 1080.0
ZOOM = 1.02
CAM_DX, CAM_DY = 40.0, -50.0
CY = 245.0          # the two orange teeth sit this far above and below the joint
X_OUT = 160.0       # the brown head waits this far out of the socket
SEAT_SP = 58.0      # how far the orange teeth sit apart while the head is in
PEAK_SP = 68.0      # and how far they give while it passes
TAPE_IN = 262.0
CORD_X = 278.0
BEAD_W = 32.0

T_IN0, T_IN1 = 0.90, 2.60
T_PULL0, T_PULL1 = 5.30, 6.80
T_REL0, T_REL1 = 8.50, 8.75
T_OUT0, T_OUT1 = 8.75, 10.90
ROW_PULL = 110.0     # how far the brown row is dragged away under load
STRETCH = 170.0      # and how far the fabric beyond it goes: the tape takes the load


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def back(v, k=0.30):
    v = clamp(v)
    return 1.0 - (1.0 - v) ** 2 * (1.0 + k * (1.0 - v))


# ---------------------------------------------------------------- motion
def insert(t):
    """0 while the head is out, 1 when it is home."""
    if t < T_IN0:
        return 0.0
    if t < T_IN1:
        return smooth((t - T_IN0) / (T_IN1 - T_IN0))
    if t < T_OUT0:
        return 1.0
    if t < T_OUT1:
        return 1.0 - smooth((t - T_OUT0) / (T_OUT1 - T_OUT0))
    return 0.0


def pull(t):
    if t < T_PULL0:
        return 0.0
    if t < T_PULL1:
        return smooth((t - T_PULL0) / (T_PULL1 - T_PULL0))
    if t < T_REL0:
        return 1.0
    if t < T_REL1:
        return 1.0 - smooth((t - T_REL0) / (T_REL1 - T_REL0))
    return 0.0


def idle_fade(t):
    """The breath the pair keeps while the shot waits."""
    f = clamp((T_IN0 + 0.55 - t) / 0.55)
    g = clamp((t - (T_OUT1 - 0.55)) / 0.55)
    return max(f, g)


def spread(t):
    """The two orange teeth give while the head passes, then close onto its
    faces. Under load they grip a little harder."""
    q = insert(t)
    if q <= 0.0:
        return (7.0 * math.sin(2.0 * math.pi * t / 3.0)
                + 3.0 * math.sin(2.0 * math.pi * t / 1.5)) * idle_fade(t)
    if q < 0.40:
        base = 0.0
    elif q < 0.77:
        base = PEAK_SP * smooth((q - 0.40) / 0.37)
    else:
        base = PEAK_SP + (SEAT_SP - PEAK_SP) * back((q - 0.77) / 0.23, 0.55)
    d = t - T_IN1
    if T_IN1 <= t < T_OUT0:
        base += 5.0 * math.sin(2.0 * math.pi * d / 0.62) * math.exp(-d / 0.55)
        gate = smooth((t - T_IN1) / 0.60) * (1.0 - smooth((t - T_OUT0) / 0.60))
        base += 5.5 * math.sin(2.0 * math.pi * t / 1.70) * gate
    base -= 10.0 * pull(t)
    return base


def seat(t):
    """The head sits a hair deeper under load, and breathes while it is held."""
    p = pull(t)
    if p <= 0.0:
        return 0.0
    return p * (2.0 + 1.6 * math.sin(2.0 * math.pi * (t - T_PULL1) / 0.85))


# ---------------------------------------------------------------- shapes
def round_path(pts, r):
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        v1 = (p0[0] - p1[0], p0[1] - p1[1])
        v2 = (p2[0] - p1[0], p2[1] - p1[1])
        l1 = math.hypot(*v1) or 1.0
        l2 = math.hypot(*v2) or 1.0
        rr = min(r, l1 * 0.45, l2 * 0.45)
        a1 = (p1[0] + v1[0] / l1 * rr, p1[1] + v1[1] / l1 * rr)
        a2 = (p1[0] + v2[0] / l2 * rr, p1[1] + v2[1] / l2 * rr)
        out.append(a1)
        for k in (1, 2, 3, 4):
            u = k / 5.0
            out.append(((1 - u) ** 2 * a1[0] + 2 * (1 - u) * u * p1[0] + u * u * a2[0],
                        (1 - u) ** 2 * a1[1] + 2 * (1 - u) * u * p1[1] + u * u * a2[1]))
        out.append(a2)
    return out


def clip_halfplane(pts, axis, val, keep_above):
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        fa = (a[axis] - val) if keep_above else (val - a[axis])
        fb = (b[axis] - val) if keep_above else (val - b[axis])
        if fa >= 0:
            out.append(a)
        if (fa >= 0) != (fb >= 0):
            k = fa / (fa - fb) if (fa - fb) != 0 else 0.0
            out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
    return out


def band(d, cam, pts, colour, depth):
    top = min(y for x, y in pts)
    strip = clip_halfplane(pts, 1, top + depth, False)
    if len(strip) >= 3:
        d.polygon(cam.poly(strip), fill=colour)


def piece(d, cam, pts, pal, depth=380.0, outline=7.0):
    fill, mid, hi, lo, thr = pal
    d.polygon(cam.poly([(x + 11.0, y + 20.0) for x, y in pts]), fill=(18, 8, 3, 120))
    d.polygon(cam.poly(pts), fill=fill)
    band(d, cam, pts, mid, 0.15 * depth)
    band(d, cam, pts, hi, 0.06 * depth)
    P = cam.poly(pts)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(outline))), joint="curve")


def tooth_path(sgn, body_out, body_in, body_h, neck_end, neck_h, head_tip, head_h, dome=44.0):
    """sgn +1: the head points left (the right-hand row). -1: right.
    A block body, a narrow neck that passes between the other row's teeth, then
    a bulb head: a straight flank and a shallow dome on the front."""
    def X(v):
        return sgn * v
    pts = [(X(body_out), -body_h), (X(body_in), -body_h), (X(body_in), -neck_h),
           (X(neck_end), -neck_h), (X(neck_end), -head_h), (X(head_tip), -head_h)]
    for k in range(1, 12):
        a = math.radians(-90.0 + 180.0 * k / 12.0)
        pts.append((X(head_tip - dome * math.cos(a)), head_h * math.sin(a)))
    pts += [(X(head_tip), head_h), (X(neck_end), head_h), (X(neck_end), neck_h),
            (X(body_in), neck_h), (X(body_in), body_h), (X(body_out), body_h)]
    return pts


ORANGE = tooth_path(-1, body_out=310.0, body_in=210.0, body_h=190.0,
                    neck_end=150.0, neck_h=64.0, head_tip=-50.0, head_h=145.0)
def brown_path(head_h, dome):
    return tooth_path(1, body_out=310.0, body_in=210.0, body_h=200.0,
                      neck_end=150.0, neck_h=66.0, head_tip=-50.0, head_h=head_h,
                      dome=dome)


def draw_tooth(d, cam, path, pal, dx, dy):
    pts = [(SEAM + x + dx, JY + y + dy) for x, y in round_path(path, 26.0)]
    piece(d, cam, pts, pal)
    return pts


def tape_band(d, cam, x_in, x_out, top, bot, inner_move=0.0, outer_move=0.0):
    """A band of fabric: the cloth, its weave, a stitched seam, and the cord
    lying along its inner edge."""
    span = (x_out - x_in) or 1.0

    def off(x):
        u = clamp((x - x_in) / span)
        return inner_move + (outer_move - inner_move) * u

    xi, xo = x_in + inner_move, x_out + outer_move
    d.polygon(cam.poly([(xi, top), (xo, top), (xo, bot), (xi, bot)]), fill=(28, 36, 52))
    lo, hi = min(x_in, x_out), max(x_in, x_out)
    warp, weft = (22, 29, 42), (23, 30, 44)
    x = lo + 20.0
    while x < hi:
        d.line(cam.poly([(x + off(x), top), (x + off(x), bot)]), fill=warp,
               width=int(round(cam.w(5.0))))
        x += 20.0
    y = top
    while y < bot:
        d.line(cam.poly([(x_in + inner_move, y), (x_out + outer_move, y)]), fill=weft,
               width=int(round(cam.w(5.0))))
        y += 20.0
    # the selvedge just inside the edge, and a stitched seam
    near = x_in + (16.0 if x_out > x_in else -16.0)
    d.polygon(cam.poly([(xi, top), (near + off(near), top), (near + off(near), bot),
                        (xi, bot)]), fill=TAPE_M)
    sx = x_in + (74.0 if x_out > x_in else -74.0)
    sx += off(sx)
    dim = mix(STITCH, (28, 36, 52), 0.55)
    y = top
    while y < bot:
        d.line(cam.poly([(sx, y), (sx, min(y + 24.0, bot))]), fill=dim,
               width=int(round(cam.w(6.0))))
        y += 44.0
    d.line(cam.poly([(xi, top), (xi, bot)]), fill=INK, width=int(round(cam.w(5.0))))


def bead(d, cam, x, top, bot):
    """The cord: a rounded bead, not a line."""
    d.line(cam.poly([(x, top), (x, bot)]), fill=INK, width=int(round(cam.w(BEAD_W + 10.0))))
    d.line(cam.poly([(x, top), (x, bot)]), fill=CORD_D, width=int(round(cam.w(BEAD_W))))
    d.line(cam.poly([(x - 5.0, top), (x - 5.0, bot)]), fill=CORD_L,
           width=int(round(cam.w(BEAD_W * 0.30))))


def staple(d, cam, x, y, pal, up):
    """A staple folding over the cord: a bar across it and two legs turning
    back around it."""
    hw, hh = BEAD_W * 0.5 + 24.0, 18.0
    outer = [(x - hw, y - hh), (x + hw, y - hh), (x + hw, y + hh), (x - hw, y + hh)]
    d.polygon(cam.poly(outer), fill=pal[3])
    P = cam.poly(outer)
    d.line(P + [P[0]], fill=INK, width=int(round(cam.w(6.0))), joint="curve")
    w = BEAD_W * 0.36
    inner = [(x - w, y - hh + 6.0), (x + w, y - hh + 6.0),
             (x + w, y + hh - 6.0), (x - w, y + hh - 6.0)]
    d.polygon(cam.poly(inner), fill=CORD_D)


def crimp(d, cam, x, yc, pal, h=190.0):
    """The cord seen through the tooth's body, clamped by two staples."""
    staple(d, cam, x, yc - (h - 44.0), pal, True)
    staple(d, cam, x, yc + (h - 44.0), pal, False)


# ---------------------------------------------------------------- caption
CAPTIONS = [
    (0.60, 2.10, ("The head", "enters the socket"), ("الرأس", "يدخل الجيب")),
    (2.85, 5.00, ("The teeth close", "behind it"), ("الأسنان تُغلق", "من خلفه")),
    (5.70, 8.50, ("The join", "holds"), ("الوصل", "يصمد")),
]


def cap_font(size, lang):
    if lang == "en":
        return ImageFont.truetype(LATIN, size)
    return vf.font(size)


def caption(im, t, lang="en"):
    idx = None
    for i, (a, b, en, ar) in enumerate(CAPTIONS):
        if a - 0.35 <= t <= b + 0.35:
            idx = i
            break
    if idx is None:
        return im
    a0, b0, en, ar = CAPTIONS[idx]
    lines = en if lang == "en" else ar
    alpha = smooth((t - (a0 - 0.35)) / 0.35) * (1.0 - smooth((t - b0) / 0.35))
    if alpha <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = cap_font(84 if lang == "en" else 126, lang)
    for i, txt in enumerate(lines):
        y = (200 + i * 132) if lang == "en" else (196 + i * 152)
        d.text((W // 2, y), txt, font=f, fill=(255, 253, 246), anchor="mm",
               stroke_width=10, stroke_fill=INK)
    if alpha < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- frame
def frame(t):
    cam = Cam(SEAM + CAM_DX, JY + CAM_DY, ZOOM)
    # the same blue fabric as the wide shot, closer and darker by light: the same
    # slate weave, the same thread rows running across it, only the light is lower
    base = Image.new("RGBA", (vf.CW, vf.CH), vf.shade(vf.TAPE_M, 0.88) + (255,))
    vf.paste_glow(base, cam, SEAM + CAM_DX, JY + CAM_DY, 1500.0, 0.26)
    d = ImageDraw.Draw(base)
    weave = vf.shade(vf.TAPE_M, 1.10)
    weave_d = vf.shade(vf.TAPE_M, 0.80)
    step = 34.0
    k = -40
    while k < 40:
        y = JY + k * step
        d.line(cam.poly([(SEAM + CAM_DX - 1600.0, y),
                         (SEAM + CAM_DX + 1600.0, y)]), fill=weave,
               width=int(round(cam.w(1.7))))
        y2 = y + step * 0.5
        d.line(cam.poly([(SEAM + CAM_DX - 1600.0, y2),
                         (SEAM + CAM_DX + 1600.0, y2)]), fill=weave_d,
               width=int(round(cam.w(1.0))))
        k += 1
    # the short thread marks the wide shot scatters over the same panels
    dash = vf.shade(vf.TAPE_M, 2.35)
    for gy in range(-13, 14):
        for gx in range(-6, 7):
            if (gx * 7 + gy * 13) % 3 != 0:
                continue
            cx = SEAM + CAM_DX + gx * 232.0 + ((gy * 37) % 88) - 44
            cy = JY + gy * 208.0 + ((gx * 53) % 66) - 33
            d.line(cam.poly([(cx - 74.0, cy + 27.0), (cx + 74.0, cy - 27.0)]),
                   fill=dash, width=int(round(cam.w(4.6))))

    p = pull(t)
    q = insert(t)
    sp = spread(t)
    bx = X_OUT * (1.0 - q) + ROW_PULL * p - seat(t)
    top, bot = JY - 1200.0, JY + 1200.0

    # the left row is planted; the right row is dragged and its tape takes the load
    tape_band(d, cam, SEAM - TAPE_IN, SEAM - 900.0, top, bot)
    tape_band(d, cam, SEAM + TAPE_IN, SEAM + 900.0, top, bot,
              inner_move=ROW_PULL * p, outer_move=STRETCH * p)

    # the two orange teeth, giving while the head passes, planted under load
    draw_tooth(d, cam, ORANGE, PAL_LIT, 0.0, -CY - sp)
    draw_tooth(d, cam, ORANGE, PAL_LIT, 0.0, +CY + sp)

    # the brown tooth, its head going into the gap between them; under load the
    # head is squeezed a little between the teeth that hold it
    draw_tooth(d, cam, brown_path(158.0 - 10.0 * p, 44.0 - 8.0 * p), PAL_DIM, bx, 0.0)

    # the cord, running over everything, and each tooth's straps on it
    bead(d, cam, SEAM - CORD_X, top, bot)
    bead(d, cam, SEAM + CORD_X + bx, top, bot)
    for yy in (-CY - sp, +CY + sp):
        crimp(d, cam, SEAM - CORD_X, JY + yy, PAL_LIT)
    crimp(d, cam, SEAM + CORD_X + bx, JY, PAL_DIM)

    im = base.convert("RGB").resize((W, H), Image.LANCZOS)
    return caption(im, t, LANG)


# ---------------------------------------------------------------- entry
def render(out, a=None, b=None):
    a = 0 if a is None else a
    b = int(round(DUR * FPS)) if b is None else b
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
        render(args[1], a, b)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

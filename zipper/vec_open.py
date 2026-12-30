"""The opening: the zip snaps shut, holds, and the question lands.

Frame one is the open zip: the slider sits low, the rows are apart above it.
Inside the first half second the slider races up and slams into the top stop,
closing the seam hard behind it. The garment takes the strain, the seam does
not give, and the question lands on the closed seam. The slider then travels
back down so the loop returns to the open state it started from.

The loop is exact: frame 0 and frame DUR are the same open state, the strain
and the recoil are zero at both ends, and the camera does not move.

usage:
  python vec_open.py render OUT.mp4 [START END]
  python vec_open.py still T OUT.png
  python vec_open.py sheet OUT.png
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
PITCH = vf.PITCH
HH = vf.HH
TL = vf.TL
BEAD_OFF = vf.BEAD_OFF
TAPE_W = vf.TAPE_W
OFF_OPEN = vf.OFF_OPEN
BAND_TOP, BAND_BOT = vf.BAND_TOP, vf.BAND_BOT
W, H, DUR, FPS = vf.W, vf.H, vf.DUR, vf.FPS
Cam = vf.Cam
INK = vf.INK
PAL_LIT, PAL_DIM = vf.PAL_LIT, vf.PAL_DIM
TAPE_M, TAPE_L, TAPE_D = vf.TAPE_M, vf.TAPE_L, vf.TAPE_D
STITCH, CORD_D, CORD_L, LINING = vf.STITCH, vf.CORD_D, vf.CORD_L, vf.LINING

ZOOM = 1.55
CHAIN_TOP = 820.0            # the top stops: where the slider parks
BODY_UP, BODY_DN = 62.0, 46.0   # mouth above the origin, exit below: a short block
Y_LAND = CHAIN_TOP + BODY_UP
Y_OPEN = 1440.0              # where the slider sits with the zip open
T_SNAP = 0.46                # the slider reaches the stop here
T_DOWN0, T_DOWN1 = 4.90, 6.42
PULL = 42.0
PANEL_PULL = 0.0      # how far each tape panel is dragged outward under load


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def ease_out(v):
    v = clamp(v)
    return 1.0 - (1.0 - v) ** 3


# ---------------------------------------------------------------- the action
def slider_y(t):
    """Up fast, slam, recoil, creep against the stops, then pulled back down."""
    if t < T_SNAP:
        return Y_OPEN + (Y_LAND - Y_OPEN) * smooth(t / T_SNAP)
    if t < 0.72:
        u = (t - T_SNAP) / (0.72 - T_SNAP)
        return Y_LAND + 13.0 * math.sin(math.pi * u) * (1.0 - u)
    if t < T_DOWN0:
        # it never sits perfectly still: two small creeps against the stop
        u = (t - 0.72) / (T_DOWN0 - 0.72)
        env = smooth(u / 0.12) * (1.0 - smooth((u - 0.80) / 0.20))
        creep = 9.0 * math.sin(2.0 * math.pi * u * 2.6) * env
        return Y_LAND + creep
    if t < T_DOWN1:
        u = (t - T_DOWN0) / (T_DOWN1 - T_DOWN0)
        # pulled away fast, then settles into the open state
        return Y_LAND + (Y_OPEN - Y_LAND) * (1.0 - (1.0 - u) ** 2.4)
    # the slider comes to rest with a short wobble, so the loop never freezes
    d = t - T_DOWN1
    return Y_OPEN + 5.0 * math.sin(2.0 * math.pi * d / 0.29) * math.exp(-d / 0.22)


def strain(t):
    """The garment under load: a first pull, a smaller second one, a release."""
    if t < T_SNAP:
        return 0.0
    if t < 1.05:
        base = smooth((t - T_SNAP) / (1.05 - T_SNAP))
    elif t < 4.40:
        base = 1.0
    elif t < T_DOWN0:
        base = 1.0 - 0.7 * smooth((t - 4.40) / (T_DOWN0 - 4.40))
    else:
        base = 0.0
    # a smaller secondary pull at 2.6 s, then a slow load cycle
    second = 0.42 * math.exp(-((t - 2.62) ** 2) / (2 * 0.20 ** 2))
    breath = 0.0
    if 0.9 < t < 4.9:
        breath = 0.20 * math.sin(2.0 * math.pi * (t - 0.9) / 1.75)
    v = base * (0.86 + breath) + second * base
    return max(0.0, min(1.45, v))


def off_at(y, ys):
    """Row separation at height y for a slider at ys: open above the mouth,
    gathered through the body, closed below the exit."""
    mouth = ys - BODY_UP
    exit_y = ys + BODY_DN
    if y <= mouth:
        return OFF_OPEN
    if y >= exit_y:
        return 0.0
    return OFF_OPEN * (1.0 - (y - mouth) / (exit_y - mouth))


def bulge(y, ys):
    v = 1.0 - clamp(abs(y - (ys + 260.0)) / 1000.0)
    return v * v


# ---------------------------------------------------------------- pieces
def draw_tape(d, cam, sign, ys, s):
    ys_list = []
    y = BAND_TOP
    while y <= BAND_BOT:
        ys_list.append(y)
        y += 36.0
    inner = [(SEAM + sign * (BEAD_OFF + off_at(y, ys)), y) for y in ys_list]
    outer = [(x + sign * (TAPE_W + PANEL_PULL), y) for x, y in inner]

    d.polygon(cam.poly(inner + list(reversed(outer))), fill=TAPE_M)
    fold_in = [(x + sign * 96.0, y) for x, y in inner]
    d.polygon(cam.poly(inner + list(reversed(fold_in))), fill=TAPE_L)
    edge_out = [(x + sign * 80.0, y) for x, y in outer]
    d.polygon(cam.poly(outer + list(reversed(edge_out))), fill=vf.shade(TAPE_M, 0.84))

    step = PITCH / 5.0
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step
        row = [(SEAM + sign * (BEAD_OFF + off_at(y, ys)) + 4.0, y),
               (SEAM + sign * (BEAD_OFF + off_at(y, ys)) + sign * (TAPE_W - 8.0 + PANEL_PULL), y)]
        d.line(cam.poly(row), fill=vf.shade(TAPE_L, 0.9), width=int(round(cam.w(1.6))))
        k += 1

    d.line(cam.poly(inner + list(reversed(outer))) + [cam.poly(inner)[0]], fill=INK,
           width=int(round(cam.w(4.6))), joint="curve")

    cord_in = [(x + sign * 30.0, y) for x, y in inner]
    d.polygon(cam.poly(inner + list(reversed(cord_in))), fill=CORD_D)
    hi1 = [(x + sign * 7.0, y) for x, y in inner]
    hi2 = [(x + sign * 23.0, y) for x, y in inner]
    d.polygon(cam.poly(hi1 + list(reversed(hi2))), fill=CORD_L)
    d.line(cam.poly(inner + list(reversed(cord_in))) + [cam.poly(inner)[0]], fill=INK,
           width=int(round(cam.w(3.0))), joint="curve")

    step = PITCH / 1.6
    k = int(BAND_TOP // step) - 1
    while k * step < BAND_BOT:
        y = k * step + 20.0
        sx = SEAM + sign * (BEAD_OFF + off_at(y, ys)) + sign * 74.0
        d.line(cam.poly([(sx, y), (sx + sign * 54.0, y + 8.0)]),
               fill=STITCH, width=int(round(cam.w(3.6))))
        k += 1


def draw_rows(cam, ys):
    items = []
    y0 = BAND_TOP - PITCH * 4
    k = 0
    while y0 + k * PITCH < BAND_BOT + PITCH * 2:
        y = y0 + k * PITCH
        items.append((y, -1))
        items.append((y + PITCH * 0.5, +1))
        k += 1
    items.sort()

    layer = Image.new("RGBA", (vf.CW, vf.CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    mouth = ys - BODY_UP
    exit_y = ys + BODY_DN

    # the closed stretch below the exit: solid backing, so the claw hollows read
    # as shadow between teeth and never as an open channel
    if exit_y < BAND_BOT:
        back = vf.mix(PAL_DIM[0], PAL_DIM[3], 0.45)
        d.polygon(cam.poly([(SEAM - BEAD_OFF - 3.0, exit_y), (SEAM + BEAD_OFF + 3.0, exit_y),
                            (SEAM + BEAD_OFF + 3.0, BAND_BOT), (SEAM - BEAD_OFF - 3.0, BAND_BOT)]),
                  fill=back)

    for y, row in items:
        if mouth - 34.0 <= y <= exit_y + 6.0:
            continue                      # inside the body: the body hides it
        off = off_at(y, ys)
        u = clamp(off / OFF_OPEN)
        hs = 0.66 + 0.34 * u
        xs = 0.94 + 0.06 * u
        bx = SEAM + row * (BEAD_OFF + off)
        sgn = +1 if row < 0 else -1
        pal = PAL_LIT if row < 0 else PAL_DIM
        vf.draw_tooth(d, cam, bx, y, sgn, pal, hs, xs)

    if exit_y < BAND_BOT:
        d.line(cam.poly([(SEAM, exit_y), (SEAM, BAND_BOT)]), fill=INK,
               width=int(round(cam.w(2.4))))
    return layer


def draw_slider(d, cam, ys):
    """A short block: wide mouth at the top where the open rows enter, a bridge
    at the bottom where the meshed teeth leave, a bail across the top and a flat
    tab lying over the body."""
    top = ys - BODY_UP
    bot = ys + BODY_DN
    wm = BEAD_OFF + 34.0          # half width at the mouth
    we = BEAD_OFF - 6.0           # half width at the bridge

    body = [(SEAM - wm, top), (SEAM + wm, top),
            (SEAM + we, bot - 14.0), (SEAM + we - 14.0, bot),
            (SEAM - we + 14.0, bot), (SEAM - we, bot - 14.0)]

    # one soft shadow, the body's own shape, offset away from the light
    cen_x = sum(x for x, y in body) / 6.0
    cen_y = sum(y for x, y in body) / 6.0
    sh = [(cen_x + (x - cen_x) * 0.94 + 7.0, cen_y + (y - cen_y) * 0.94 + 10.0) for x, y in body]
    d.polygon(cam.poly(sh), fill=(14, 8, 4, 95))

    d.polygon(cam.poly(body), fill=vf.SL_M)

    # two channels converging to the bridge: one V, narrowing downward
    for sign in (-1, 1):
        ch = [(SEAM + sign * (BEAD_OFF + 4.0), top + 4.0),
              (SEAM + sign * (BEAD_OFF + 16.0), top + 4.0),
              (SEAM + sign * 20.0, bot - 14.0),
              (SEAM + sign * 8.0, bot - 14.0)]
        d.polygon(cam.poly(ch), fill=vf.SL_D)
    # the ridge between the two channels
    ridge = [(SEAM - 8.0, top + 4.0), (SEAM + 8.0, top + 4.0),
             (SEAM + 6.0, bot - 14.0), (SEAM - 6.0, bot - 14.0)]
    d.polygon(cam.poly(ridge), fill=vf.SL_F)

    # the bridge at the narrow end: the two channels end on it, and it is only
    # a shade lighter than the body, so it reads as a bridge and not a lid
    brg = [(SEAM - we + 4.0, bot - 16.0), (SEAM + we - 4.0, bot - 16.0),
           (SEAM + we - 8.0, bot), (SEAM - we + 8.0, bot)]
    d.polygon(cam.poly(brg), fill=vf.SL_F)

    # the tab: a flat plate hinged at the bail, lying over the body, narrow and
    # stopping halfway so the two channels converge visibly below it
    tab = [(SEAM - 22.0, top - 6.0), (SEAM + 22.0, top - 6.0),
           (SEAM + 20.0, bot - 50.0), (SEAM - 20.0, bot - 50.0)]
    d.polygon(cam.poly(tab), fill=vf.SL_F)
    slot = vf.rrect(SEAM - 7.0, top + 12.0, SEAM + 7.0, bot - 62.0, 7.0)
    d.polygon(cam.poly(slot), fill=vf.SL_D)
    d.line(cam.poly(tab) + [cam.poly(tab)[0]], fill=INK,
           width=int(round(cam.w(4.0))), joint="curve")

    # the bail: a narrow loop on the top face, about a quarter of the body's
    # width, that the tab hinges through
    bail_o = vf.rrect(SEAM - 27.0, top - 26.0, SEAM + 27.0, top + 8.0, 13.0)
    d.polygon(cam.poly(bail_o), fill=vf.SL_H)
    d.line(cam.poly(bail_o) + [cam.poly(bail_o)[0]], fill=INK,
           width=int(round(cam.w(3.6))), joint="curve")
    bail_i = vf.rrect(SEAM - 16.0, top - 18.0, SEAM + 16.0, top + 2.0, 9.0)
    d.polygon(cam.poly(bail_i), fill=vf.SL_M)
    d.line(cam.poly(bail_i) + [cam.poly(bail_i)[0]], fill=INK,
           width=int(round(cam.w(2.6))), joint="curve")

    d.line(cam.poly(body) + [cam.poly(body)[0]], fill=INK,
           width=int(round(cam.w(4.6))), joint="curve")


def strain_marks(d, cam, ys, s, t):
    """The load shows as movement: the darts lengthen and breathe with the
    strain. No travelling highlight: a light that caught only one row read as
    belonging to that row."""
    if s > 0.03:
        a = int(round(225 * min(1.0, s)))
        for sign in (-1, 1):
            for k in range(5):
                y = ys + 120.0 + k * 190.0
                if y > BAND_BOT - 60.0:
                    break
                x0 = SEAM + sign * (BEAD_OFF + TAPE_W + 26.0 + PULL * 0.55 * s * bulge(y, ys))
                x1 = x0 + sign * (52.0 + 62.0 * s)
                d.line(cam.poly([(x0, y), (x1, y - 16.0)]),
                       fill=STITCH + (a,), width=int(round(cam.w(4.2))))


# ---------------------------------------------------------------- caption
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAPTION = {"en": ("How does the", "zipper hold?"), "ar": ("كيف يثبت", "السحّاب؟")}
LANG = os.environ.get("OPEN_LANG", "ar")


def caption(im, t):
    a = smooth((t - 0.86) / 0.30) * (1.0 - smooth((t - 4.42) / 0.30))
    if a <= 0.002:
        return im
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    en = LANG == "en"
    f = ImageFont.truetype(LATIN, 96) if en else vf.font(132)
    for i, txt in enumerate(CAPTION[LANG]):
        d.text((W // 2, (200 + i * 130) if en else (186 + i * 160)), txt, font=f,
               fill=(255, 253, 246), anchor="mm", stroke_width=11, stroke_fill=INK)
    if a < 1.0:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
    return Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


# ---------------------------------------------------------------- frame
def push(t):
    if t < 0.52:
        return 0.0
    if t < 1.45:
        return smooth((t - 0.52) / 0.93)
    if t < 4.30:
        return 1.0
    if t < 4.90:
        return 1.0 - smooth((t - 4.30) / 0.60)
    return 0.0


def camera(t):
    # the frame is locked: no push-in. His rule - fix the frame, keep the
    # motion inside the picture.
    return Cam(SEAM, 1080.0, ZOOM)


def frame(t, ys=None, s=None, overlay=None, cap=True):
    cam = camera(t)
    ys = slider_y(t) if ys is None else ys
    s = strain(t) if s is None else s

    base = vf.gradient(cam)
    vf.paste_glow(base, cam, SEAM, 1000.0, 620.0, 0.45)
    vf.sun_and_motes(base, cam, t)

    d = ImageDraw.Draw(base)
    d.polygon(cam.poly([(SEAM - 950.0, BAND_TOP), (SEAM + 950.0, BAND_TOP),
                        (SEAM + 950.0, BAND_BOT), (SEAM - 950.0, BAND_BOT)]), fill=LINING)

    # quilting on the garment
    hatch = vf.shade(LINING, 1.45)
    k = -44
    while k < 64:
        x0 = SEAM + k * 92.0
        d.line(cam.poly([(x0, BAND_TOP), (x0 + 1500.0, BAND_BOT)]), fill=hatch,
               width=int(round(cam.w(2.0))))
        d.line(cam.poly([(x0, BAND_BOT), (x0 + 1500.0, BAND_TOP)]), fill=hatch,
               width=int(round(cam.w(2.0))))
        k += 1

    draw_tape(d, cam, -1, ys, s)
    draw_tape(d, cam, +1, ys, s)
    base.alpha_composite(draw_rows(cam, ys))
    d = ImageDraw.Draw(base)
    strain_marks(d, cam, ys, s, t)
    draw_slider(d, cam, ys)

    # the garment above the zip's top end covers the tapes, then the yoke seam
    d.polygon(cam.poly([(SEAM - 950.0, BAND_TOP), (SEAM + 950.0, BAND_TOP),
                        (SEAM + 950.0, CHAIN_TOP), (SEAM - 950.0, CHAIN_TOP)]), fill=LINING)
    d.line(cam.poly([(SEAM - 950.0, CHAIN_TOP - 30.0), (SEAM + 950.0, CHAIN_TOP - 30.0)]),
           fill=vf.shade(LINING, 1.30), width=int(round(cam.w(3.0))))
    d.line(cam.poly([(SEAM - 950.0, CHAIN_TOP - 10.0), (SEAM + 950.0, CHAIN_TOP - 10.0)]),
           fill=vf.shade(LINING, 1.12), width=int(round(cam.w(2.0))))

    # the top stops: one crimped on each tape, where the slider parks
    off_top = off_at(CHAIN_TOP, ys)
    for sign in (-1, 1):
        cx = SEAM + sign * (BEAD_OFF + off_top)
        st_w = 34.0
        top, bot = CHAIN_TOP - 30.0, CHAIN_TOP + 22.0
        d.polygon(cam.poly([(cx - st_w, top + 12.0), (cx - st_w + 12.0, top),
                            (cx + st_w - 12.0, top), (cx + st_w, top + 12.0),
                            (cx + st_w, bot), (cx - st_w, bot)]), fill=vf.SL_M)
        d.polygon(cam.poly([(cx - st_w, top + 12.0), (cx - st_w + 12.0, top),
                            (cx + st_w - 12.0, top), (cx + st_w, top + 12.0),
                            (cx + st_w, top + 24.0), (cx - st_w, top + 24.0)]), fill=vf.SL_H)
        d.line(cam.poly([(cx - st_w, top + 12.0), (cx - st_w + 12.0, top),
                         (cx + st_w - 12.0, top), (cx + st_w, top + 12.0),
                         (cx + st_w, bot), (cx - st_w, bot), (cx - st_w, top + 12.0)]),
               fill=INK, width=int(round(cam.w(4.0))), joint="curve")

    if overlay is not None:
        overlay(base, cam, d)
    im = base.convert("RGB").resize((W, H), Image.LANCZOS)
    return caption(im, t) if cap else im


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
        times = [0.0, 0.2, 0.5, 0.9, 2.5, 4.5, 5.6, 6.97]
        thumbs = [frame(t).resize((W // 4, H // 4), Image.LANCZOS) for t in times]
        cols = 4
        rows_n = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * W // 4, rows_n * H // 4), (0, 0, 0))
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * W // 4, (i // cols) * H // 4))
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

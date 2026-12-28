"""A zip fastener: the jacket close-up, the cutaway, and three detail panels.

Canvas 540x960 art pixels; px.SCALE = 2, so the film is 1080x1920.

Geometry (in art units, before a scene's own scale k):
  the seam runs vertically at x = cx
  a tooth is L long (bead end to tip) and H tall; the tip crosses the centre
  the two rows share the pitch RP and are offset by RP/2
  the bead sits BEAD_OFF from the centre; the tape runs out from it
  o(y) is the lateral separation of the two rows at height y: 0 where the
  teeth are meshed, growing above the slider's mouth where they are open.
"""
import numpy as np
from PIL import Image
import px as P

# ---------------------------------------------------------------- palette
FAB_D = (16, 19, 29)
FAB_M = (34, 40, 56)
FAB_L = (46, 54, 74)
FAB_H = (62, 72, 98)
FAB_X = (66, 78, 102)
STITCH = (88, 98, 122)
TAPE_D = (26, 30, 42)
TAPE_M = (40, 46, 62)
TAPE_L = (58, 66, 86)
CORD_D = (96, 86, 66)
CORD_L = (146, 132, 100)
BR_D = (104, 66, 20)
BR_M = (186, 134, 40)
BR_L = (232, 184, 76)
BR_H = (252, 230, 152)
ST_D = (38, 46, 60)
ST_M = (62, 72, 88)
ST_L = (96, 110, 128)
ST_H = (150, 166, 186)
ST_X = (204, 218, 234)
DARK = (10, 12, 18)
LINING = (26, 22, 24)

L, H, RP, BEAD_OFF = 26.0, 32.0, 32.0, 13.0
TAPE_W = 38.0


# ---------------------------------------------------------------- helpers
def _grade(a, s=1.0):
    yy = (1.0 + (np.linspace(1.06, 0.88, P.H) - 1.0) * s)[:, None, None]
    xx = (1.0 + (np.linspace(0.97, 1.05, P.W) - 1.0) * s)[None, :, None]
    a[:] = np.clip(a.astype(np.float32) * yy * xx, 0, 255).astype(np.uint8)


def _bg(a, t, glow_at=None, glow_amt=0.0, top_fade=140):
    a[:] = np.array((15, 18, 26), np.uint8)
    for x in range(0, P.W, 36):
        P.blend(a, P.mask_rect(x, 0, x + 1, P.H), (27, 34, 46), 0.5)
    for y in range(0, P.H, 36):
        P.blend(a, P.mask_rect(0, y, P.W, y + 1), (27, 34, 46), 0.5)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    d = np.sqrt(((xx - 270) / 420.0) ** 2 + ((yy - 520) / 640.0) ** 2)
    a[:] = np.clip(a.astype(np.float32) * (1.0 - 0.45 * np.clip(d, 0, 1)[..., None]), 0, 255).astype(np.uint8)
    if glow_at is not None and glow_amt > 0:
        P.glow(a, glow_at[0], glow_at[1], 200, (255, 168, 78), 0.30 * glow_amt, 2.2)
    if top_fade:
        for i in range(top_fade):
            al = 0.92 * (1 - i / float(top_fade)) ** 1.25
            P.blend(a, P.mask_rect(0, i, P.W, i + 1), (11, 14, 20), al)


def _dust(a, t, n=26):
    for i in range(n):
        x = (i * 47 + t * (5 + i % 5)) % P.W
        y = (i * 83 + 70 + np.sin(t * 0.8 + i) * 14) % P.H
        P.blend(a, P.mask_rect(x, y, x + 1, y + 1), (150, 165, 185), 0.16)


def _vgrad_on(a, m, c_top, c_bot, alpha=0.6):
    ys, xs = np.where(m)
    if len(ys) == 0:
        return
    y0, y1 = int(ys.min()), int(ys.max())
    t = np.clip((np.arange(P.H) - y0) / max(1.0, (y1 - y0)), 0, 1)[:, None, None]
    ct = np.array(c_top, np.float32)
    cb = np.array(c_bot, np.float32)
    grad = np.broadcast_to(ct * (1 - t) + cb * t, (P.H, P.W, 3))
    a[m] = np.clip(a[m].astype(np.float32) * (1 - alpha) + grad[m] * alpha, 0, 255).astype(np.uint8)


def hatch(a, m, color=(120, 136, 158), step=7, alpha=0.24, slope=-1):
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, m & (((xx + slope * yy) % step) == 0), color, alpha)


def _metal(a, m, base=ST_M, hi=ST_H, lo=ST_D, edge=DARK):
    P.paint(a, m, base)
    P.paint(a, P.edge_top(m), hi)
    P.paint(a, P.edge_bottom(m), lo)
    P.outline(a, m, edge)


# ---------------------------------------------------------------- tooth sprite
def _poly_mask(pts, w, h):
    m = np.zeros((h, w), bool)
    if len(pts) < 3:
        return m
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(np.floor(min(ys)))), min(h - 1, int(np.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            xa, ya = pts[i]
            xb, yb = pts[(i + 1) % n]
            if (ya <= yc < yb) or (yb <= yc < ya):
                t = (yc - ya) / (yb - ya)
                xs.append(xa + t * (xb - xa))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            a0 = max(0, int(np.ceil(xs[i] - 0.5)))
            a1 = min(w, int(np.ceil(xs[i + 1] - 0.5)))
            if a1 > a0:
                m[y, a0:a1] = True
    return m


def _e_top(m):
    e = m.copy()
    e[1:] &= ~m[:-1]
    e[0] = m[0]
    return e


def _e_bot(m):
    e = m.copy()
    e[:-1] &= ~m[1:]
    e[-1] = m[-1]
    return e


def _erode(m, n=1):
    out = m.copy()
    for _ in range(n):
        e = out.copy()
        e[1:, :] &= out[:-1, :]
        e[:-1, :] &= out[1:, :]
        e[:, 1:] &= out[:, :-1]
        e[:, :-1] &= out[:, 1:]
        out = e
    return out


def _ring(m):
    g = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        s = np.zeros_like(m)
        ys = slice(max(0, dy), m.shape[0] + min(0, dy))
        yd = slice(max(0, -dy), m.shape[0] + min(0, -dy))
        xs = slice(max(0, dx), m.shape[1] + min(0, dx))
        xd = slice(max(0, -dx), m.shape[1] + min(0, -dx))
        s[yd, xd] = m[ys, xs]
        g |= s
    return g & ~m


def tooth_sprite(L, Hh, side=1, lit=0.0, big=False):
    """One tooth in profile: a bead clamped on the cord, a chunky body, a neck
    and a claw that crosses the seam and turns down into a point, with the
    throat notched out behind it.

    The opposite row is the same tooth rotated 180 degrees (mirror x and y):
    one row's claw turns down, the other's turns up, and half a pitch apart
    each claw lies in the other's throat.

    Local frame: x 0 at the bead, 1 at the tip; y -1 top, +1 bottom."""
    pad = 12
    w = int(np.ceil(L * 1.08)) + pad * 2
    h = int(np.ceil(Hh * 2.20)) + pad * 2
    ox = pad + (0.0 if side > 0 else L)
    oy = h / 2.0
    sgn = 1.0 if side > 0 else -1.0
    flip = -1.0 if side < 0 else 1.0
    hh = Hh / 2.0

    def tf(pts):
        return [(ox + sgn * x * L, oy + flip * y * hh) for x, y in pts]

    prof = [
        (0.00, -0.46), (0.05, -0.68), (0.16, -0.76), (0.56, -0.76),
        (0.72, -0.80), (0.90, -0.78), (1.00, -0.62), (1.05, -0.30),
        (1.02, 0.10), (0.96, 0.44), (0.88, 0.56), (0.82, 0.44),
        (0.84, 0.10), (0.82, -0.24), (0.60, -0.30), (0.56, 0.20),
        (0.50, 0.52), (0.36, 0.64), (0.16, 0.66), (0.04, 0.58), (0.00, 0.40),
    ]
    sil = _poly_mask(tf(prof), w, h)
    rgb = np.zeros((h, w, 3), np.uint8)
    ys = np.arange(h)[:, None, None]
    tone = np.array(BR_M, np.float32)[None, None, :] * (
        1.10 - 0.15 * np.clip((ys - (oy - hh * 0.75)) / (hh * 1.6), 0, 1))
    rgb[sil] = np.clip(np.broadcast_to(tone, (h, w, 3))[sil], 0, 255).astype(np.uint8)
    px2 = max(2, int(round(2.0)))
    # the throat behind the claw: a dark notch, not a shape
    th = _poly_mask(tf([(0.56, -0.26), (0.83, -0.20), (0.83, -0.06), (0.56, -0.12)]), w, h)
    rgb[th & sil] = np.array((96, 62, 20) if big else (58, 34, 10), np.uint8)
    # the rib forged along the body: one raised band, lit on top, dark beneath
    rib = _poly_mask(tf([(0.15, -0.14), (0.56, -0.14), (0.56, 0.10), (0.15, 0.10)]), w, h)
    rgb[rib & sil] = np.clip(rgb[rib & sil].astype(np.float32) * 1.07 + 6, 0, 255).astype(np.uint8)
    rgb[_e_top(rib) & sil] = np.array(BR_H, np.uint8)
    rgb[_e_top(_e_top(rib)) & sil] = np.array(BR_H, np.uint8)
    rb = _e_bot(rib) | _e_bot(_e_bot(rib))
    rgb[rb & sil] = np.array(BR_D, np.uint8)
    # the clamp: the seam where the bead's halves meet, and the cord in the slot
    seam = _poly_mask(tf([(0.050, -0.50), (0.082, -0.50), (0.082, 0.42), (0.050, 0.42)]), w, h)
    rgb[seam & sil] = np.array((72, 46, 16), np.uint8)
    slot = _poly_mask(tf([(-0.02, -0.23), (0.048, -0.23), (0.048, 0.23), (-0.02, 0.23)]), w, h)
    rgb[slot & sil] = np.array(CORD_D, np.uint8)
    cordbit = _poly_mask(tf([(0.008, -0.16), (0.034, -0.16), (0.034, 0.16), (0.008, 0.16)]), w, h)
    rgb[cordbit & sil] = np.array(CORD_L, np.uint8)
    # edges: a lit top, a dark bottom, then the outline
    rgb[_e_top(sil) & sil] = np.array(BR_H, np.uint8)
    rgb[_e_top(_e_top(sil)) & sil] = np.array(BR_L, np.uint8)
    rgb[_e_bot(sil) & sil] = np.array(BR_D, np.uint8)
    rgb[_e_bot(_e_bot(sil)) & sil] = np.array(BR_D, np.uint8)
    rgb[_e_bot(_e_bot(_e_bot(sil))) & sil] = np.array((96, 62, 18), np.uint8)
    if big:
        # the claw rests on the tooth opposite: the face it bears on is lit, and
        # the seam either side of it is warm shadow, not a hole
        face = _poly_mask(tf([(0.795, -0.30), (0.865, -0.30), (0.865, 0.50), (0.795, 0.50)]), w, h) & sil
        rgb[face] = np.array(BR_H, np.uint8)
        seat = _poly_mask(tf([(0.865, -0.26), (0.945, -0.26), (0.945, 0.46), (0.865, 0.46)]), w, h)
        rgb[seat] = np.where(sil[seat][:, None], rgb[seat],
                             np.array((120, 82, 26), np.uint8))
        rgb[_ring(sil) & ~_ring(_ring(sil))] = np.array((46, 28, 8), np.uint8)
        lip = _poly_mask(tf([(0.74, -0.80), (0.92, -0.82), (1.00, -0.64), (0.95, -0.58)]), w, h)
        rgb[lip & sil] = np.array((255, 246, 200), np.uint8)
        tip = _poly_mask(tf([(0.955, 0.26), (0.975, 0.38), (0.90, 0.50), (0.87, 0.40)]), w, h)
        rgb[tip & sil] = np.array(BR_H, np.uint8)
    if big:
        rgb[_ring(_ring(sil))] = np.array((52, 32, 9), np.uint8)
    else:
        rgb[_ring(_ring(sil))] = np.array((16, 10, 4), np.uint8)
    claw_m = _poly_mask(tf([(0.585, -1.0), (1.10, -1.0), (1.10, 1.0), (0.585, 1.0)]), w, h) & sil
    # relief: the tooth is a forged lump, not a decal. Its body stands proud of
    # the tape, the rib is a raised band, the claw sits a little lower, and the
    # throat is a notch. This field is what the light pass reads.
    zh = P.relief(sil, soft=max(2.0, 2.2 * (1.0 if not big else 2.0)), cap=6.0 if big else 4.5)
    zh[rib & sil] += 1.4
    zh[claw_m & sil] *= 0.86
    zh[th & sil] = np.maximum(0.0, zh[th & sil] - 1.6)
    if lit > 0:
        yy, xx = np.mgrid[0:h, 0:w]
        gl = (np.clip(1 - np.abs(xx - (ox + sgn * 0.45 * L)) / (0.5 * L), 0, 1) ** 2) * lit
        rgb = np.clip(rgb.astype(np.float32) + gl[..., None] * np.array((100, 66, 20), np.float32), 0, 255).astype(np.uint8)
    return rgb, sil, claw_m, zh


_SPR = {}


def sprite(L, Hh, side, lit=0.0, big=False):
    key = (round(L, 2), round(Hh, 2), side, round(lit, 2), big)
    if key not in _SPR:
        _SPR[key] = tooth_sprite(L, Hh, side, lit, big)
    return _SPR[key]


def blit_sprite(a, sp, x, y, alpha=1.0, part=None):
    """Composite one tooth sprite onto the canvas with alpha and relief.

    The sprite carries its own height field, so the light pass shades it like
    any painted shape: rim on the silhouette, occlusion where it meets the tape,
    a glint on the rib.
    """
    rgb, m, claw_m, zh = sp[0], sp[1], sp[2], sp[3]
    part_m = None
    if part == 'body':
        m = m & ~claw_m
    elif part == 'claw':
        m = claw_m
        part_m = None
    P.blit_alpha(a, rgb, m.astype(np.float32) * float(alpha), x, y, zh=zh, part=part_m)


# ---------------------------------------------------------------- the chain
def draw_tooth(a, cx, cy, k, side, off=0.0, lit=0.0, big=False, shadow=True, part=None, dim=1.0):
    """side -1 = left row (its teeth point right, +x); +1 = right row."""
    Lk, Hk = L * k, H * k
    if side < 0:
        bx = cx - BEAD_OFF * k - off
        sp = sprite(Lk, Hk, +1, lit, big)
        px0 = bx
    else:
        bx = cx + BEAD_OFF * k + off
        sp = sprite(Lk, Hk, -1, lit, big)
        px0 = bx - Lk
    if dim != 1.0:
        sp = (np.clip(sp[0].astype(np.float32) * dim, 0, 255).astype(np.uint8), sp[1], sp[2], sp[3])
    rgb, m = sp[0], sp[1]
    sy = int(round(cy - m.shape[0] / 2.0))
    sx = int(round(px0))
    if shadow:
        if part == 'claw':
            steps = ((1, max(1, int(round(1.5 * k))), 0.60),)
        else:
            steps = ((1, max(1, int(round(1.6 * k))), 0.62),)
        for dx, dy, fac in steps:
            x0, y0 = max(0, sx + dx), max(0, sy + dy)
            x1, y1 = min(P.W, sx + dx + m.shape[1]), min(P.H, sy + dy + m.shape[0])
            if x1 > x0 and y1 > y0:
                sub = m[y0 - (sy + dy):y1 - (sy + dy), x0 - (sx + dx):x1 - (sx + dx)]
                a[y0:y1, x0:x1][sub] = np.clip(
                    a[y0:y1, x0:x1][sub].astype(np.float32) * fac, 0, 255).astype(np.uint8)
    blit_sprite(a, sp, px0, cy - sp[1].shape[0] / 2.0, part=part)


def chain(a, cx, y0, y1, k, off_fn, lit_fn=None, big=False, skip_fn=None):
    """Both rows, drawn in height order so each tooth lies over the one above
    it and its claw reads as hooked round the neighbour."""
    Lk, Rk = L * k, RP * k
    items = []
    for row in (1, -1):
        start = y0 + (Rk / 2.0 if row > 0 else 0.0)
        i = 0
        y = start
        while y < y1:
            if y >= y0 - Rk:
                items.append((y, row))
            i += 1
            y = start + i * Rk
    items.sort()
    if skip_fn is not None:
        items = [(y, row) for (y, row) in items if not skip_fn(y, row)]
    for y, row in items:
        lit = lit_fn(y) if lit_fn else 0.0
        draw_tooth(a, cx, y, k, row, off_fn(y), lit, big, part='body')
    for y, row in items:
        lit = lit_fn(y) if lit_fn else 0.0
        draw_tooth(a, cx, y, k, row, off_fn(y), lit, big, part='claw')


def off_of(slider_y, k, mouth_off=0.0, slope=0.17, cap=19.0, exit_frac=0.9, half=20.0):
    """Lateral separation of the two rows at height y: 0 where they are meshed
    (above the slider's exit), growing from the exit down through the body and
    on below the mouth, where the chains are free."""
    exit_y = slider_y - half * k

    def f(y):
        if y <= exit_y:
            return mouth_off * k
        return min(cap * k, mouth_off * k + slope * (y - exit_y) * k)

    return f


def tape(a, cx, y0, y1, k, off_fn, side, w=None, cut_edge=False):
    w = (TAPE_W * k) if w is None else w
    bead = BEAD_OFF * k
    ys = np.arange(int(y0), int(y1) + 1, 5)
    inner = [(cx + side * (bead + off_fn(y) - 2 * k), y) for y in ys]
    outer = [(x + side * w, y) for x, y in reversed(inner)]
    m = P.mask_poly(inner + outer)
    if not m.any():
        return m
    P.paint(a, m, TAPE_M)
    _vgrad_on(a, m, TAPE_L, TAPE_D, 0.55)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, m & ((yy % 3) == 0), TAPE_L, 0.20)
    P.blend(a, m & ((yy % 3) == 1), TAPE_D, 0.18)
    for y in ys:
        o = off_fn(y)
        x = cx + side * (bead + o + 4 * k)
        P.blend(a, P.mask_rect(min(x, x + side * 9 * k), y - 3, max(x, x + side * 9 * k), y + 3),
                (0, 0, 0), 0.22)
    for y in ys:
        o = off_fn(y)
        for fr in (0.10, 0.86):
            x = cx + side * (bead + o + w * fr)
            P.paint(a, P.mask_rect(min(x, x + side * 2), y - 3, max(x, x + side * 2), y + 3),
                    (96, 106, 130))
    P.outline(a, m, (12, 12, 16))
    cord = [(cx + side * (bead + off_fn(y)), y) for y in ys]
    for (x0_, y0_), (x1_, y1_) in zip(cord[:-1], cord[1:]):
        P.paint(a, P.mask_line(x0_, y0_, x1_, y1_, max(2.0, 3.4 * k)), CORD_D)
        P.paint(a, P.mask_line(x0_ - side * 0.5 * k, y0_, x1_ - side * 0.5 * k, y1_, max(1.2, 1.8 * k)), CORD_L)
    if cut_edge:
        for y in ys:
            o = off_fn(y)
            x = cx + side * (bead + o + w - 4 * k)
            P.paint(a, P.mask_rect(x, y - 3, x + 1, y + 3), (160, 160, 164))
    return m


def chain_and_tapes(a, cx, y0, y1, k, slider_y, lit_fn=None, big=False, cut_edge=False, mouth_off=20.0):
    off_fn = off_of(slider_y, k, mouth_off=mouth_off)
    tape(a, cx, y0, y1, k, off_fn, -1, cut_edge=cut_edge)
    tape(a, cx, y0, y1, k, off_fn, +1, cut_edge=cut_edge)
    chain(a, cx, y0, y1, k, off_fn, lit_fn, big)
    return off_fn


# ---------------------------------------------------------------- slider
def slider_body(a, cx, sy, k=1.0, tab=0.0, glow=0.0, cut=True, hatch_cut=True,
                mouth_down=False):
    """The slider: a stamped metal body, wide at the mouth, narrow at the exit.
    With cut=True a window is opened through it so the channels, the wedge and
    the teeth inside can be seen."""
    mw, ew = 70.0 * k, 48.0 * k
    if mouth_down:
        top, bot = sy + 76 * k, sy - 80 * k
    else:
        top, bot = sy - 76 * k, sy + 80 * k
    lo = max(top, bot)
    neck = min(top, bot)
    def P_(fx, fy):
        return (cx + fx * mw, top + fy * (bot - top))

    sil = P.mask_poly([
        P_(-0.84, 0.00), P_(-1.00, 0.14), P_(-1.00, 0.44), P_(-0.88, 0.70),
        P_(-0.74, 0.90), P_(-0.60, 1.00), P_(0.60, 1.00), P_(0.74, 0.90),
        P_(0.88, 0.70), P_(1.00, 0.44), P_(1.00, 0.14), P_(0.84, 0.00),
    ])
    for i, al in ((0, 0.42), (6, 0.30), (12, 0.18), (18, 0.08)):
        sh = P.mask_poly([
            (cx - ew - 2 * k, lo + i * k), (cx + ew + 2 * k, lo + i * k),
            (cx + ew + 8 * k, lo + (i + 7) * k), (cx - ew - 8 * k, lo + (i + 7) * k),
        ])
        P.blend(a, sh, (0, 0, 0), al)
    if cut:
        win = P.mask_poly([
            (cx - 58 * k, top + 15 * k), (cx + 58 * k, top + 15 * k),
            (cx + 32 * k, bot - 20 * k), (cx - 32 * k, bot - 20 * k),
        ])
        body = sil & ~win
    else:
        win = np.zeros((P.H, P.W), bool)
        body = sil
    # thickness: the body's side wall, offset down-right, behind the face
    thick = np.zeros_like(sil)
    dx, dy = max(2, int(round(4 * k))), max(2, int(round(5 * k)))
    thick[dy:, dx:] = sil[:-dy, :-dx]
    P.paint(a, thick & ~sil, ST_D)
    P.outline(a, thick & ~sil, (18, 22, 30))
    ch = max(2, int(round(4 * k)))
    face = _erode(body, ch)
    edge = body & ~face
    P.paint(a, edge, ST_L)
    P.paint(a, P.edge_top(edge), ST_H)
    P.paint(a, P.edge_left(edge) & ~P.edge_top(edge), ST_H)
    P.paint(a, P.edge_bottom(edge), ST_D)
    P.paint(a, P.edge_right(edge), ST_D)
    P.paint(a, face, ST_D)
    yy0, xx0 = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, face & ((xx0 % 3) == 0), ST_M, 0.55)
    P.blend(a, face & ((xx0 % 3) == 1), ST_L, 0.18)
    hatch(a, face, (150, 166, 188), step=max(4, int(7 * k)), alpha=0.10)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    dome = face & (yy > top + 8 * k) & (yy < top + 40 * k)
    P.blend(a, dome, ST_X, 0.12)
    sx0 = int(cx - mw + 10 * k)
    P.blend(a, face & (xx >= sx0) & (xx < sx0 + max(2, int(4 * k))), ST_X, 0.20)
    P.blend(a, face & (xx >= sx0 + max(2, int(4 * k))) & (xx < sx0 + max(4, int(9 * k))), ST_H, 0.10)
    P.paint(a, P.edge_bottom(face), ST_D)
    P.outline(a, face, (24, 29, 38))
    # the raised centre panel of a stamped slider body
    pan = _erode(face, max(3, int(round(7 * k))))
    if pan.any():
        P.blend(a, pan, ST_L, 0.26)
        P.paint(a, P.edge_top(pan), ST_X)
        P.paint(a, P.edge_left(pan), ST_H)
        P.paint(a, P.edge_bottom(pan), (24, 29, 38))
        P.paint(a, P.edge_right(pan), (24, 29, 38))
        P.paint(a, P.edge_bottom(_e_bot(pan) & pan), (20, 24, 32))
        # the stamped groove inside the panel edge
        groove = _erode(pan, max(2, int(round(3 * k)))) & ~_erode(pan, max(3, int(round(6 * k))))
        P.blend(a, groove, (26, 31, 40), 0.45)
        P.blend(a, P.edge_top(_e_top(pan) & pan), ST_X, 0.30)
        # two stamped ridges across the lower half
        ys, xs = np.where(pan)
        y0p, y1p = int(ys.min()), int(ys.max())
        for fr in (0.62, 0.70):
            yy_ = int(y0p + (y1p - y0p) * fr)
            P.blend(a, pan & P.mask_rect(cx - 40 * k, yy_, cx + 40 * k, yy_ + max(2, int(2 * k))),
                    ST_D, 0.35)
            P.blend(a, pan & P.mask_rect(cx - 40 * k, yy_ + max(2, int(2 * k)), cx + 40 * k,
                                         yy_ + max(3, int(4 * k))), ST_H, 0.18)
    if not cut:
        mo = P.mask_rrect(cx - 44 * k, lo - 13 * k, cx + 44 * k, lo + 2 * k, 5 * k)
        P.paint(a, mo, (15, 17, 23))
        P.paint(a, P.edge_bottom(mo) & ~P.edge_top(mo), (8, 9, 12))
        P.blend(a, P.mask_rect(cx - 44 * k, lo - 18 * k, cx + 44 * k, lo - 13 * k), ST_D, 0.55)
        P.paint(a, P.mask_rect(cx - 12 * k, lo - 11 * k, cx + 12 * k, lo - 4 * k), (34, 40, 52))
    if cut:
        if hatch_cut:
            hatch(a, body, (170, 186, 206), step=max(4, int(5 * k)), alpha=0.16, slope=1)
        P.outline(a, win, DARK)
        P.blend(a, win, (16, 19, 27), 0.08)
        merge_y = bot - 38 * k
        wg = P.mask_poly([
            (cx - 13 * k, top + 17 * k), (cx + 13 * k, top + 17 * k),
            (cx + 3 * k, merge_y), (cx - 3 * k, merge_y),
        ])
        _metal(a, wg, ST_M, ST_X, ST_D)
        hatch(a, wg, (160, 176, 198), step=max(3, int(4 * k)), alpha=0.22)
        P.paint(a, P.edge_left(wg), ST_H)
        if glow > 0:
            P.glow(a, cx, merge_y - 12 * k, 70 * k, (255, 190, 110), 0.7 * glow, 1.8)
        for s_ in (-1, 1):
            P.blend(a, win & P.mask_rect(min(cx + s_ * 50 * k, cx), top + 18 * k,
                                         max(cx + s_ * 50 * k, cx), merge_y), (8, 9, 12), 0.30)
            lip = P.mask_line(cx + s_ * 50 * k, top + 18 * k, cx + s_ * 28 * k, merge_y, max(2, 2.0 * k))
            P.blend(a, lip, (150, 166, 190), 0.35)
            gl = P.mask_line(cx + s_ * 15 * k, top + 18 * k, cx + s_ * 3 * k, merge_y, max(2, 2.0 * k))
            P.blend(a, gl, (8, 9, 12), 0.55)
    br = P.mask_rrect(cx - 26 * k, neck - 14 * k, cx + 26 * k, neck + 8 * k, 6 * k)
    _metal(a, br, ST_L, ST_X, ST_D)
    hatch(a, br, (176, 192, 212), step=max(3, int(5 * k)), alpha=0.14)
    P.paint(a, P.mask_rect(cx - 16 * k, neck + 5 * k, cx + 16 * k, neck + 10 * k), (22, 26, 34))
    if tab is not None:
        pull_tab(a, cx, neck - 4 * k, k, tab, thick=15.0, length=92.0)
    P.outline(a, sil, DARK)
    return sil


def pull_tab(a, hx, hy, k=1.0, angle=0.0, thick=13.0, length=74.0):
    """Rounded pull hanging from (hx, hy); angle 0 = hanging straight down."""
    th = float(angle)
    ca, sa = np.cos(th), np.sin(th)
    w = thick * k
    ln = length * k

    def rot(x, y):
        return (hx + x * ca - y * sa, hy + x * sa + y * ca)

    body = [rot(-w / 2, 2 * k), rot(w / 2, 2 * k), rot(w * 0.62, ln - 22 * k),
            rot(w * 0.86, ln - 8 * k), rot(w * 0.74, ln), rot(-w * 0.74, ln),
            rot(-w * 0.86, ln - 8 * k), rot(-w * 0.62, ln - 22 * k)]
    m = P.mask_poly(body)
    eye_c = rot(0, ln * 0.70)
    m &= ~P.mask_disc(eye_c[0], eye_c[1], 3.6 * k)
    _metal(a, m, ST_L, ST_X, ST_D)
    hatch(a, m, (176, 192, 212), step=max(3, int(5 * k)), alpha=0.16)
    P.paint(a, P.mask_disc(eye_c[0], eye_c[1], 4.8 * k) & ~m, DARK)
    hb = P.mask_disc(hx, hy, 5.0 * k)
    P.paint(a, hb, ST_H)
    P.paint(a, P.mask_disc(hx, hy, 2.2 * k), ST_D)
    P.outline(a, hb, DARK)
    return m


# ---------------------------------------------------------------- jacket close-up
def _fabric(a, x0, y0, x1, y1):
    """Wool panel: twill weave, a fold with a lit edge, a soft shadow."""
    m = P.mask_rect(x0, y0, x1, y1)
    P.paint(a, m, FAB_M)
    _vgrad_on(a, m, FAB_L, FAB_D, 0.5)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, m & (((xx + 2 * yy) % 4) == 0) & ((yy % 3) != 0), FAB_H, 0.22)
    P.blend(a, m & (((xx + 2 * yy) % 4) == 2) & ((yy % 3) != 1), FAB_D, 0.30)
    rng = np.random.RandomState(7)
    for i in range(90):
        fx = x0 + rng.rand() * (x1 - x0)
        fy = y0 + rng.rand() * (y1 - y0)
        P.blend(a, m & P.mask_rect(fx, fy, fx + 1, fy + 1), FAB_H, 0.30)
    fx = x0 + (x1 - x0) * 0.62
    P.blend(a, m & P.mask_rect(fx, y0, fx + 3, y1), FAB_X, 0.30)
    P.blend(a, m & P.mask_rect(fx + 3, y0, fx + 13, y1), (0, 0, 0), 0.34)
    P.blend(a, m & P.mask_rect(fx - 12, y0, fx - 4, y1), FAB_H, 0.10)
    return m


def _fabric_plain(a, x0, y0, x1, y1):
    m = P.mask_rect(x0, y0, x1, y1)
    P.paint(a, m, FAB_M)
    _vgrad_on(a, m, FAB_L, FAB_D, 0.45)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, m & (((xx + 2 * yy) % 4) == 0) & ((yy % 3) != 0), FAB_H, 0.20)
    P.blend(a, m & (((xx + 2 * yy) % 4) == 2) & ((yy % 3) != 1), FAB_D, 0.26)
    return m


def _fabric_on(a, m):
    """Wool weave laid on an arbitrary mask, so a panel can follow a curve."""
    if not m.any():
        return m
    P.paint(a, m, FAB_M)
    _vgrad_on(a, m, FAB_L, FAB_D, 0.5)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, m & (((xx + 2 * yy) % 4) == 0) & ((yy % 3) != 0), FAB_H, 0.20)
    P.blend(a, m & (((xx + 2 * yy) % 4) == 2) & ((yy % 3) != 1), FAB_D, 0.28)
    rng = np.random.RandomState(7)
    ys, xs = np.where(m)
    if len(ys):
        for i in range(120):
            j = rng.randint(len(ys))
            y, x = ys[j], xs[j]
            P.blend(a, m & P.mask_rect(x, y, x + 1, y + 1), FAB_H, 0.30)
    return m


def jacket(a, st, t):
    """The fastener on the garment, endless: the closed column runs in from the
    top of frame, the slider sits mid-run, the two chains leave it open and run
    out of the bottom. No stops anywhere in frame."""
    cx = 270.0
    k = st.get("k", 1.70)
    sy = st["slider_y"]
    off_fn = off_of(sy, k)
    a[:] = np.array((10, 11, 17), np.uint8)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    vig = float(st.get("vig", 1.0))
    d = np.sqrt(((xx - cx) / 310.0) ** 2 + ((yy - 480) / 660.0) ** 2)
    a[:] = np.clip(a.astype(np.float32) * (1 - 0.52 * vig * np.clip(d, 0, 1)[..., None]),
                   0, 255).astype(np.uint8)

    ys = list(np.arange(-24.0, P.H + 30.0, 6.0))

    def ex(side, y):
        return cx + side * (BEAD_OFF * k + off_fn(y) + TAPE_W * k)

    # the lining behind the seam
    lin = P.mask_poly([(cx - BEAD_OFF * k - off_fn(y), y) for y in ys] +
                      [(cx + BEAD_OFF * k + off_fn(y), y) for y in reversed(ys)])
    P.paint(a, lin, LINING)
    _vgrad_on(a, lin, (38, 34, 34), (13, 12, 14), 0.6)

    # the garment, its edge following the tape
    left = P.mask_poly([(-30.0, -30.0)] + [(ex(-1, y), y) for y in ys] + [(-30.0, P.H + 30.0)])
    right = P.mask_poly([(P.W + 30.0, -30.0)] + [(ex(1, y), y) for y in ys] +
                        [(P.W + 30.0, P.H + 30.0)])
    _fabric_on(a, left)
    _fabric_on(a, right)
    # the fold of the garment along the tape, and the shadow it throws
    for s_ in (-1, 1):
        band = P.mask_poly([(ex(s_, y), y) for y in ys] +
                           [(ex(s_, y) + s_ * 5 * k, y) for y in reversed(ys)])
        P.blend(a, band, (0, 0, 0), 0.42)
        band2 = P.mask_poly([(ex(s_, y) + s_ * 5 * k, y) for y in ys] +
                            [(ex(s_, y) + s_ * 14 * k, y) for y in reversed(ys)])
        P.blend(a, band2, FAB_H, 0.16)
        for i, al in ((8, 0.16), (20, 0.10), (34, 0.06)):
            sh = P.mask_poly([(ex(s_, y) + s_ * i * k, y) for y in ys] +
                             [(ex(s_, y) + s_ * (i + 12) * k, y) for y in reversed(ys)])
            P.blend(a, sh, (0, 0, 0), al)

    sc = float(st.get("scroll", 0.0))
    tape(a, cx, -24 - sc, P.H + 24 - sc, k, off_fn, -1)
    tape(a, cx, -24 - sc, P.H + 24 - sc, k, off_fn, +1)
    # stitching on the garment either side of the tape
    for s_ in (-1, 1):
        for dy in (6 * k, 12 * k):
            y = -20.0
            while y < P.H + 20:
                x = ex(s_, y) + s_ * dy
                P.paint(a, P.mask_rect(min(x, x + s_ * 2), y, max(x, x + s_ * 2), y + 7), STITCH)
                y += 13
    chain(a, cx, -32 - sc, P.H + 32 - sc, k, off_fn)

    # the slider, mid-run, and the shadow it lays on the garment
    for i, al in ((0, 0.30), (5, 0.18), (10, 0.09)):
        P.blend(a, P.mask_rect(cx - 74 * k, sy + 74 * k + i * k, cx + 74 * k,
                               sy + 90 * k + i * k), (0, 0, 0), al)
    slider_body(a, cx, sy, k * st.get("sk", 0.62), tab=st.get("tab", 0.0), cut=False,
                mouth_down=True)
    _grade(a, float(st.get("grade", 1.0)))
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    key = np.clip(1 - (np.sqrt(((xx - 40) / 420.0) ** 2 + ((yy - 60) / 520.0) ** 2)), 0, 1) ** 2
    a[:] = np.clip(a.astype(np.float32) + key[..., None] * np.array((18, 13, 6), np.float32),
                   0, 255).astype(np.uint8)
    shade = np.clip(1 - (np.sqrt(((xx - 470) / 380.0) ** 2 + ((yy - 900) / 480.0) ** 2)), 0, 1) ** 2
    a[:] = np.clip(a.astype(np.float32) - shade[..., None] * np.array((6, 8, 14), np.float32),
                   0, 255).astype(np.uint8)
    return a


# ---------------------------------------------------------------- cutaway
def slider_cut(a, cx, sy, k=1.0, tab=0.0, glow=0.0, part="all"):
    """The slider in section, mouth down: a body whose front wall is cut away,
    two channel floors, and the wedge island between them with its point at the
    exit where the teeth mesh."""
    mw, ew = 62.0 * k, 40.0 * k
    bot, top = sy + 74.0 * k, sy - 74.0 * k
    sil = P.mask_poly([
        (cx - mw, bot), (cx - mw, bot - 26 * k), (cx - ew - 6 * k, top + 12 * k),
        (cx - ew, top), (cx + ew, top), (cx + ew + 6 * k, top + 12 * k),
        (cx + mw, bot - 26 * k), (cx + mw, bot),
    ])
    # the cavity behind the cut (only when this pass owns the interior)
    if part != "front":
        P.paint(a, sil, (18, 21, 29))
        _vgrad_on(a, sil, (34, 39, 52), (16, 18, 25), 0.55)
    if part != "front":
        # the channel floors, following the chains
        off_fn = off_of(sy, k, half=20.0)
        ys = list(np.arange(top + 6 * k, bot, 4.0 * k))
        for s_ in (-1, 1):
            floor = P.mask_poly(
                [(cx + s_ * (BEAD_OFF * k + off_fn(y) - 16 * k), y) for y in ys] +
                [(cx + s_ * (BEAD_OFF * k + off_fn(y) + 14 * k), y) for y in reversed(ys)])
            P.blend(a, floor & sil, (58, 66, 84), 0.55)
            lip = P.mask_poly(
                [(cx + s_ * (BEAD_OFF * k + off_fn(y) + 14 * k), y) for y in ys] +
                [(cx + s_ * (BEAD_OFF * k + off_fn(y) + 17 * k), y) for y in reversed(ys)])
            P.blend(a, lip & sil, (150, 166, 190), 0.45)
            lip2 = P.mask_poly(
                [(cx + s_ * (BEAD_OFF * k + off_fn(y) - 19 * k), y) for y in ys] +
                [(cx + s_ * (BEAD_OFF * k + off_fn(y) - 16 * k), y) for y in reversed(ys)])
            P.blend(a, lip2 & sil, (110, 124, 148), 0.30)

    if part == "back":
        return sil
    # the wedge island, its point at the exit
    wg = P.mask_poly([(cx - 5 * k, top + 30 * k), (cx + 5 * k, top + 30 * k),
                      (cx + 13 * k, bot - 30 * k), (cx - 13 * k, bot - 30 * k)])
    wg &= sil
    # the island throws a shadow into the cavity behind it
    sh = np.zeros_like(wg)
    dxs, dys = max(2, int(round(4 * k))), max(2, int(round(5 * k)))
    sh[dys:, dxs:] = wg[:-dys, :-dxs]
    P.blend(a, sh & ~wg & sil, (6, 8, 12), 0.45)
    _metal(a, wg, ST_L, ST_X, ST_D)
    _vgrad_on(a, wg, (120, 132, 152), (30, 36, 47), 0.55)
    hatch(a, wg, (176, 192, 212), step=max(3, int(5 * k)), alpha=0.18)
    P.paint(a, P.edge_top(wg) & ~P.edge_bottom(wg), ST_X)
    P.paint(a, P.edge_left(wg) & ~P.edge_right(wg), ST_L)
    P.paint(a, P.edge_right(wg) & ~P.edge_left(wg), (26, 31, 40))
    P.paint(a, P.edge_bottom(wg), (28, 34, 44))
    P.outline(a, wg, (14, 17, 23))
    # a machined rib down the island's face
    rby = list(np.arange(top + 40 * k, bot - 14 * k, 4.0))
    P.blend(a, P.mask_poly([(cx - 1.5 * k, y) for y in rby] +
                           [(cx + 1.5 * k, y) for y in reversed(rby)]) & wg, (24, 29, 38), 0.35)
    P.blend(a, P.mask_poly([(cx + 1.5 * k, y) for y in rby] +
                           [(cx + 3.0 * k, y) for y in reversed(rby)]) & wg, ST_X, 0.10)
    if glow > 0:
        P.glow(a, cx, top + 20 * k, 56 * k, (255, 196, 116), 0.55 * glow, 1.8)
    # the rim: the cut wall of the body, and its outer edge
    rim = sil & ~_erode(sil, max(2, int(round(9 * k))))
    _metal(a, rim, ST_L, ST_X, ST_D)
    hatch(a, rim, (176, 192, 212), step=max(3, int(5 * k)), alpha=0.18)
    P.paint(a, P.edge_top(rim) & ~P.edge_bottom(rim), ST_H)
    P.paint(a, P.edge_bottom(rim) & ~P.edge_top(rim), (26, 31, 40))
    P.outline(a, sil, DARK)
    # the bridge and the pull, at the exit end
    br = P.mask_rrect(cx - 24 * k, top - 16 * k, cx + 24 * k, top + 6 * k, 6 * k)
    _metal(a, br, ST_L, ST_X, ST_D)
    hatch(a, br, (176, 192, 212), step=max(3, int(5 * k)), alpha=0.14)
    P.paint(a, P.mask_rect(cx - 15 * k, top + 3 * k, cx + 15 * k, top + 8 * k), (22, 26, 34))
    if tab is not None:
        pull_tab(a, cx, top - 6 * k, k, tab, thick=15.0, length=92.0)
    return sil


# ---------------------------------------------------------------- cutaway
def cut(a, st, t):
    """The fastener cut open at the slider: the two chains come up out of the
    open garment, pass the wedge, and leave meshed at the top.  Endless: both
    chains and both tapes run off the top and bottom edges."""
    cx = 270.0
    k = st.get("k", 2.0)
    sy = st["slider_y"]
    a[:] = np.array((13, 15, 22), np.uint8)
    _bg(a, t, (cx, sy), 0.10, top_fade=120)
    _dust(a, t, 16)
    off_fn = off_of(sy, k)
    ys = list(np.arange(-24.0, P.H + 30.0, 6.0))

    def ex(side, y):
        return cx + side * (BEAD_OFF * k + off_fn(y) + TAPE_W * k)

    for s_ in (-1, 1):
        band = P.mask_poly([(ex(s_, y), y) for y in ys] +
                           [(ex(s_, y) + s_ * 9 * k, y) for y in reversed(ys)])
        P.blend(a, band, (176, 180, 190), 0.24)
        hatch(a, band, (214, 218, 226), step=max(4, int(3 * k)), alpha=0.32, slope=1)
    tape(a, cx, -24, P.H + 24, k, off_fn, -1, cut_edge=True)
    tape(a, cx, -24, P.H + 24, k, off_fn, +1, cut_edge=True)
    # the slider in section: the cavity and its floors go behind the teeth,
    # the island and the rim come over them
    kk = k * st.get("sk", 1.0)
    cav = slider_cut(a, cx, sy, kk, tab=None, glow=st.get("glow", 0.0), part="back")
    chain(a, cx, -40, P.H + 40, k, off_fn, st.get("lit"), big=True)
    slider_cut(a, cx, sy, kk, tab=st.get("tab"), glow=0.0, part="front")
    _grade(a)
    return a


# ---------------------------------------------------------------- panel 1: the Y channel
def panel_channel(a, st, t):
    a[:] = np.array((13, 16, 24), np.uint8)
    _bg(a, t, (270, 520), 0.08, top_fade=110)
    _dust(a, t, 14)
    cx, k = 270.0, 2.1
    sy = 470.0
    chain_and_tapes(a, cx, 60, P.H, k, sy, st.get("lit"), big=True)
    slider_body(a, cx, sy, k, tab=st.get("tab", 0.55), glow=st.get("glow", 0.0))
    if st.get("seat", 0) > 0:
        P.glow(a, cx, sy + 70 * k, 80 * k, (255, 210, 140), 0.8 * st["seat"], 1.6)
    _grade(a)
    return a


# ---------------------------------------------------------------- panel 2: the hook
def panel_hook(a, st, t):
    """The catching, at four times the closed scale: the same tooth drawing,
    the claw of one row sitting in the throat of the other, its point under the
    neighbour's lip.  pull>0 draws the load and the hook that refuses it."""
    a[:] = np.array((13, 15, 22), np.uint8)
    cx, k = 270.0, st.get("k", 4.2)
    _bg(a, t, (cx, 480), 0.10, top_fade=120)
    _dust(a, t, 12)
    pull = st.get("pull", 0.0)
    _of = off_of(520.0, k, slope=0.0, cap=0.0)
    # the rows are in contact: drawn a shade closer than the nominal bead
    # spacing so the claw bears on the tooth opposite instead of leaving a slot
    off_fn = lambda y: _of(y) - float(st.get("close", 3.0))

    # the tapes behind, cut off at their outer edge
    ys = list(np.arange(-20.0, P.H + 20.0, 6.0))
    for s_ in (-1, 1):
        x0 = cx + s_ * (BEAD_OFF * k - 26 * k)
        x1 = cx + s_ * (BEAD_OFF * k + TAPE_W * k)
        band = P.mask_poly([(x0, -20), (x1, -20), (x1, P.H + 20), (x0, P.H + 20)])
        P.paint(a, band, TAPE_M)
        _vgrad_on(a, band, TAPE_L, TAPE_D, 0.45)
        yy, xx = np.mgrid[0:P.H, 0:P.W]
        P.blend(a, band & ((yy % 4) == 0), TAPE_D, 0.30)
        P.blend(a, band & ((yy % 4) == 2), TAPE_L, 0.14)
        P.outline(a, band, (10, 11, 15))
        edge = P.mask_poly([(x1, -20), (x1 + s_ * 8 * k, -20),
                            (x1 + s_ * 8 * k, P.H + 20), (x1, P.H + 20)])
        P.blend(a, edge, (176, 180, 190), 0.24)
        hatch(a, edge, (214, 218, 226), step=max(4, int(3 * k)), alpha=0.32, slope=1)
    tape(a, cx, -20, P.H + 20, k, off_fn, -1)
    tape(a, cx, -20, P.H + 20, k, off_fn, +1)
    # the meshed rows are in contact, so there is no background between them:
    # behind the chain the seam is the shadowed metal of the two rows, not air
    seam_band = P.mask_rect(cx - 62, -20, cx + 62, P.H + 20)
    P.paint(a, seam_band, (52, 32, 10))
    _vgrad_on(a, seam_band, (66, 42, 13), (34, 21, 7), 0.55)
    chain(a, cx, -40, P.H + 40, k, off_fn, st.get("lit"), big=True)
    if pull > 0:
        for s_ in (-1, 1):
            x = cx + s_ * 190
            y = 470
            ar = P.mask_poly([(x + s_ * 60 * pull, y), (x, y - 22), (x, y + 22)])
            ar |= P.mask_rect(min(x, x + s_ * 52 * pull), y - 8, max(x, x + s_ * 52 * pull), y + 8)
            P.paint(a, ar, (236, 198, 104))
        P.glow(a, cx, 470, 150, (255, 210, 130), 0.30 * pull, 1.9)
    _grade(a)
    return a


# ---------------------------------------------------------------- panel 3: the lock
def _tab_shape(a, cx, hy, k, ang, length=64.0, wide=13.0):
    """The pull: a flat blade with an eye at its end, on a hinge barrel.
    ang 0 = hanging straight down over the body."""
    L, w = length * k, wide * k
    ca, sa = np.cos(ang), np.sin(ang)

    def R(x, y):
        return (cx + x * ca - y * sa, hy + x * sa + y * ca)

    body = P.mask_poly([R(-0.86 * w, 0), R(0.86 * w, 0), R(w, L * 0.52),
                        R(1.24 * w, L - 11 * k), R(1.06 * w, L - 2 * k),
                        R(0.70 * w, L), R(-0.70 * w, L), R(-1.06 * w, L - 2 * k),
                        R(-1.24 * w, L - 11 * k), R(-w, L * 0.52)])
    eye = R(0, L * 0.62)
    body &= ~P.mask_disc(eye[0], eye[1], 5.6 * k)
    _metal(a, body, ST_L, ST_X, ST_D)
    hatch(a, body, (186, 202, 222), step=max(3, int(4 * k)), alpha=0.16, slope=1)
    ring = P.mask_disc(eye[0], eye[1], 6.3 * k) & ~body
    P.paint(a, ring, (44, 52, 66))
    P.paint(a, P.edge_bottom(ring), (96, 110, 128))
    P.paint(a, P.edge_top(body), ST_X)
    P.outline(a, body, (10, 12, 18))
    bar = P.mask_rrect(cx - 14 * k, hy - 8 * k, cx + 14 * k, hy + 8 * k, 5 * k)
    _metal(a, bar, ST_M, ST_H, ST_D)
    hatch(a, bar, (186, 202, 222), step=max(3, int(4 * k)), alpha=0.16, slope=1)
    P.paint(a, P.edge_top(bar), ST_X)
    P.outline(a, bar, (10, 12, 18))
    return body


def panel_lock(a, st, t):
    """The slider in section at three and a half times the closed scale.

    Corrected against the patents (see STATE.md): the locking finger hangs from
    a preloaded flat spring on the upper shield and passes through an aperture
    in it into the Y-shaped channel, where it engages the meshed elements
    INSIDE the body - not the separated teeth below the mouth.  lift 1 = pull
    lifted, spring flexed, finger out of the teeth; lift 0 = pull down, spring
    at rest, finger between two teeth."""
    a[:] = np.array((13, 16, 24), np.uint8)
    cx = 270.0
    k = float(st.get("k", 3.6))
    lift = float(st.get("lift", 0.0))
    top, bot = 350.0, 730.0
    _bg(a, t, (cx, top + 40), 0.10, top_fade=110)
    _dust(a, t, 12)
    off_fn = off_of(bot, k, half=20.0)

    # the strip: tapes and both rows, running off the top and bottom edges
    for s_ in (-1, 1):
        x0 = cx + s_ * (BEAD_OFF * k - 24 * k)
        x1 = cx + s_ * (BEAD_OFF * k + TAPE_W * k)
        band = P.mask_poly([(x0, -20), (x1, -20), (x1, P.H + 20), (x0, P.H + 20)])
        P.paint(a, band, TAPE_M)
        _vgrad_on(a, band, TAPE_L, TAPE_D, 0.45)
        yy, xx = np.mgrid[0:P.H, 0:P.W]
        P.blend(a, band & ((yy % 4) == 0), TAPE_D, 0.30)
        P.blend(a, band & ((yy % 4) == 2), TAPE_L, 0.14)
        P.outline(a, band, (10, 11, 15))
        edge = P.mask_poly([(x1, -20), (x1 + s_ * 7 * k, -20),
                            (x1 + s_ * 7 * k, P.H + 20), (x1, P.H + 20)])
        P.blend(a, edge, (176, 180, 190), 0.24)
    tape(a, cx, -20, P.H + 20, k, off_fn, -1)
    tape(a, cx, -20, P.H + 20, k, off_fn, +1)
    chain(a, cx, -40, P.H + 40, k, off_fn, None, big=True)

    # the body in section: outer wall, cavity, mouth lip
    outer = P.mask_poly([(cx - 56 * k, top), (cx + 56 * k, top),
                         (cx + 62 * k, bot), (cx - 62 * k, bot)])
    cav = P.mask_poly([(cx - 36 * k, top + 8 * k), (cx + 36 * k, top + 8 * k),
                       (cx + 44 * k, bot - 12 * k), (cx - 44 * k, bot - 12 * k)])
    P.paint(a, cav, (18, 21, 29))
    _vgrad_on(a, cav, (34, 39, 52), (16, 18, 25), 0.55)
    ys = list(np.arange(top + 10 * k, bot - 10 * k, 4.0 * k))
    for s_ in (-1, 1):
        floor = P.mask_poly(
            [(cx + s_ * (BEAD_OFF * k + off_fn(y) - 16 * k), y) for y in ys] +
            [(cx + s_ * (BEAD_OFF * k + off_fn(y) + 14 * k), y) for y in reversed(ys)])
        P.blend(a, floor & cav, (58, 66, 84), 0.55)
        lip = P.mask_poly(
            [(cx + s_ * (BEAD_OFF * k + off_fn(y) + 14 * k), y) for y in ys] +
            [(cx + s_ * (BEAD_OFF * k + off_fn(y) + 17 * k), y) for y in reversed(ys)])
        P.blend(a, lip & cav, (150, 166, 190), 0.45)
    # the meshed elements inside the channel: these are what the finger locks
    tmp = a.copy()
    chain(tmp, cx, top + 6 * k, bot - 8 * k, k, off_fn, None, big=True)
    a[:] = np.where(cav[:, :, None], tmp, a)
    P.outline(a, cav, DARK)

    walls = outer & ~cav
    _metal(a, walls, ST_L, ST_X, ST_D)
    _vgrad_on(a, walls, (104, 118, 138), (40, 48, 62), 0.55)
    hatch(a, walls, (160, 176, 198), step=max(3, int(5 * k)), alpha=0.20)
    P.paint(a, P.edge_top(walls) & ~P.edge_bottom(walls), ST_X)
    P.paint(a, P.edge_left(walls) & ~P.edge_right(walls), ST_H)
    P.paint(a, P.edge_right(walls) & ~P.edge_left(walls), (26, 31, 40))
    P.paint(a, P.edge_bottom(walls) & ~P.edge_top(walls), (24, 29, 38))
    P.outline(a, outer, (10, 12, 18))
    mout = P.mask_poly([(cx - 62 * k, bot - 26 * k), (cx + 62 * k, bot - 26 * k),
                        (cx + 62 * k, bot), (cx - 62 * k, bot)])
    _metal(a, mout, ST_L, ST_X, ST_D)
    hatch(a, mout, (176, 192, 212), step=max(3, int(4 * k)), alpha=0.20)
    P.paint(a, P.edge_top(mout), ST_X)
    P.paint(a, P.edge_bottom(mout), (22, 26, 34))
    P.outline(a, mout, (10, 12, 18))
    P.blend(a, P.mask_rect(cx - 62 * k, bot, cx + 62 * k, bot + 30 * k), (6, 7, 10), 0.42)

    # the aperture the finger passes through, in the upper wall
    ap = P.mask_rect(cx - 9 * k, top - 2 * k, cx + 9 * k, top + 12 * k)
    P.paint(a, ap, (14, 17, 24))
    P.outline(a, ap, (8, 9, 12))
    P.paint(a, P.edge_bottom(ap) & ~P.edge_top(ap), (58, 66, 84))

    # the flat spring: fixed at its left end into the body, free and tapering
    # at its right, arched, with the pull's cross bar under the free end.  Pull
    # the tab and the bar rises, the free end goes up with it and the finger
    # comes out of the teeth.
    Rk = RP * k
    y_gap = top + 6 * k + 2.0 * Rk
    x_anchor = cx - 42.0 * k
    x_free = cx + 40.0 * k
    y_anchor = top - 4.0 * k
    bar_y = top - 8.0 * k - 7.0 * k * lift
    y_free = bar_y - 3.0 * k
    arch = 20.0 * k
    pts_u, pts_l = [], []
    N = 24
    for i in range(N + 1):
        u = i / float(N)
        x = x_anchor + (x_free - x_anchor) * u
        base = y_anchor + (y_free - y_anchor) * u
        y = base - arch * np.sin(np.pi * u) ** 0.8
        th = (8.0 - 5.0 * u ** 1.4) * k
        pts_u.append((x, y))
        pts_l.append((x, y + th))
    spr = P.mask_poly(pts_u + pts_l[::-1])
    _metal(a, spr, ST_L, ST_X, ST_D)
    hatch(a, spr, (186, 202, 222), step=max(3, int(4 * k)), alpha=0.18, slope=1)
    P.paint(a, P.edge_top(spr), ST_X)
    P.paint(a, P.edge_bottom(spr) & ~P.edge_top(spr), (24, 29, 38))
    P.outline(a, spr, (10, 12, 18))
    # the fixing at the anchored end: a bracket over the spring and a rivet
    fix = P.mask_rrect(x_anchor - 9 * k, y_anchor - 6 * k, x_anchor + 11 * k, y_anchor + 13 * k, 4 * k)
    _metal(a, fix, ST_M, ST_H, ST_D)
    hatch(a, fix, (186, 202, 222), step=max(3, int(4 * k)), alpha=0.14, slope=1)
    P.paint(a, P.edge_top(fix), ST_X)
    P.outline(a, fix, (10, 12, 18))
    riv = P.mask_disc(x_anchor + 1 * k, y_anchor + 3 * k, 4.0 * k)
    P.paint(a, riv, ST_H)
    P.paint(a, P.mask_disc(x_anchor + 1 * k, y_anchor + 3 * k, 1.8 * k), ST_D)
    P.outline(a, riv, (10, 12, 18))
    # the pull's cross bar, lying under the free end of the spring
    bar = P.mask_rrect(cx - 12 * k, bar_y - 2.5 * k, x_free + 3 * k, bar_y + 2.5 * k, 2.5 * k)
    _metal(a, bar, ST_M, ST_H, ST_D)
    P.paint(a, P.edge_top(bar), ST_X)
    P.paint(a, P.edge_bottom(bar), (22, 26, 34))
    P.outline(a, bar, (10, 12, 18))

    pin_top = y_anchor - arch * 0.62 + 8.0 * k - 3.0 * k * lift
    tip_lo = y_gap
    tip_hi = y_gap - 92.0 * k
    tip = tip_lo + (tip_hi - tip_lo) * lift
    col = P.mask_rrect(cx - 10 * k, pin_top - 4 * k, cx + 10 * k, pin_top + 14 * k, 4 * k)
    _metal(a, col, ST_M, ST_H, ST_D)
    hatch(a, col, (186, 202, 222), step=max(3, int(4 * k)), alpha=0.16, slope=1)
    P.outline(a, col, (10, 12, 18))
    shaft = P.mask_rect(cx - 5 * k, pin_top, cx + 5 * k, tip)
    P.paint(a, shaft, ST_M)
    P.paint(a, P.mask_rect(cx - 5 * k, pin_top, cx - 2 * k, tip), ST_H)
    P.paint(a, P.mask_rect(cx + 2 * k, pin_top, cx + 5 * k, tip), ST_D)
    P.outline(a, shaft, (12, 14, 20))
    P.blend(a, P.mask_rect(cx - 5 * k, top - 2 * k, cx + 5 * k, top + 3 * k), (0, 0, 0), 0.40)
    tp = P.mask_poly([(cx - 9 * k, tip - 16 * k), (cx + 9 * k, tip - 16 * k),
                      (cx + 9 * k, tip - 6 * k), (cx + 5 * k, tip),
                      (cx - 5 * k, tip), (cx - 9 * k, tip - 6 * k)])
    _metal(a, tp, ST_L, ST_X, ST_D)
    hatch(a, tp, (196, 212, 232), step=max(3, int(3 * k)), alpha=0.20, slope=1)
    P.paint(a, P.edge_left(tp) & ~P.edge_right(tp), ST_X)
    P.paint(a, P.edge_bottom(tp), (20, 24, 32))
    P.outline(a, tp, (10, 12, 18))

    # the bridge, and the pull folding down on it
    br = P.mask_rrect(cx - 30 * k, top - 12 * k, cx + 30 * k, top + 8 * k, 6 * k)
    _metal(a, br, ST_L, ST_X, ST_D)
    hatch(a, br, (186, 202, 222), step=max(3, int(5 * k)), alpha=0.14)
    P.paint(a, P.edge_top(br), ST_X)
    P.paint(a, P.mask_rect(cx - 18 * k, top + 3 * k, cx + 18 * k, top + 8 * k), (22, 26, 34))
    P.outline(a, br, (10, 12, 18))
    ang = 0.08 + 0.34 * lift
    if lift > 0.02:
        sh = _tab_shape(np.zeros_like(a), cx, bar_y + 6 * k + 5 * k, k, ang, length=48.0)
        P.blend(a, sh, (6, 7, 10), 0.35 * lift)
    _tab_shape(a, cx, bar_y + 6 * k, k, ang, length=48.0)

    if lift < 0.25:
        g = (0.25 - lift) / 0.25
        P.glow(a, cx, y_gap, 66 * k, (255, 200, 120), 0.30 * g, 1.7)
    _grade(a)
    return a


# ---------------------------------------------------------------- panel: the wedge's point
def panel_wedge(a, st, t):
    """The nose of the wedge at four times the closed scale.  The rest of the
    chain is ghosted; one tooth of the open row is held out of the chain and
    carried up into the throat of the tooth opposite.  ph 0 = still down in the
    open chain, ph 1 = locked, claw under the lip."""
    a[:] = np.array((13, 15, 22), np.uint8)
    cx = 270.0
    k = st.get("k", 3.6)
    ph = float(st.get("ph", 0.0))
    yL = st.get("y_mesh", 440.0)
    Rk = RP * k
    _bg(a, t, (cx, yL - 60), 0.10, top_fade=120)
    _dust(a, t, 12)
    off_fn = off_of(yL + 20.0 * k, k, slope=0.17, cap=11.0, half=20.0)

    # the tapes, cut off at their outer edge
    for s_ in (-1, 1):
        x0 = cx + s_ * (BEAD_OFF * k - 26 * k)
        x1 = cx + s_ * (BEAD_OFF * k + TAPE_W * k)
        band = P.mask_poly([(x0, -20), (x1, -20), (x1, P.H + 20), (x0, P.H + 20)])
        P.paint(a, band, TAPE_M)
        _vgrad_on(a, band, TAPE_L, TAPE_D, 0.45)
        yy, xx = np.mgrid[0:P.H, 0:P.W]
        P.blend(a, band & ((yy % 4) == 0), TAPE_D, 0.30)
        P.blend(a, band & ((yy % 4) == 2), TAPE_L, 0.14)
        P.outline(a, band, (10, 11, 15))
        edge = P.mask_poly([(x1, -20), (x1 + s_ * 8 * k, -20),
                            (x1 + s_ * 8 * k, P.H + 20), (x1, P.H + 20)])
        P.blend(a, edge, (176, 180, 190), 0.24)
        hatch(a, edge, (214, 218, 226), step=max(4, int(3 * k)), alpha=0.32, slope=1)
    tape(a, cx, -20, P.H + 20, k, off_fn, -1)
    tape(a, cx, -20, P.H + 20, k, off_fn, +1)

    # the chain, ghosted back so the two teeth in play are the only bright ones
    y_open = yL + Rk / 2.0
    y_shut = yL - Rk / 2.0
    def skip(y, row):
        if row > 0 and (abs(y - y_open) < Rk * 0.25 or abs(y - y_shut) < Rk * 0.25):
            return True
        if row < 0 and abs(y - yL) < Rk * 0.25:
            return True
        return False
    tmp = a.copy()
    chain(tmp, cx, -60, P.H + 60, k, off_fn, None, big=True, skip_fn=skip)
    a[:] = np.clip(a.astype(np.float32) * 0.60 + tmp.astype(np.float32) * 0.40, 0, 255).astype(np.uint8)

    # the wedge: nose just under the mesh point, opening down between the rows
    nose = yL + 0.55 * Rk
    wg = P.mask_poly([(cx - 5 * k, nose), (cx + 5 * k, nose),
                      (cx + 15 * k, P.H + 20), (cx - 15 * k, P.H + 20)])
    # the shadow it throws on the tape to its right
    P.blend(a, P.mask_poly([(cx + 5 * k, nose), (cx + 15 * k, P.H + 20),
                            (cx + 21 * k, P.H + 20), (cx + 11 * k, nose)]), (10, 12, 18), 0.45)
    _metal(a, wg, ST_M, ST_L, ST_D)
    _vgrad_on(a, wg, (96, 108, 126), (34, 41, 53), 0.5)
    # its own hatch direction, so it is not read as the tape behind it
    hatch(a, wg, (150, 166, 188), step=max(3, int(4 * k)), alpha=0.20, slope=1)
    P.paint(a, P.edge_left(wg) & ~P.edge_right(wg), ST_H)
    P.paint(a, P.edge_top(wg), ST_L)
    P.paint(a, P.edge_right(wg) & ~P.edge_left(wg), (22, 27, 36))
    P.outline(a, wg, (10, 12, 18))

    gap = 0.46 * Rk
    # the wedge pushes them together first, then the strip carries the tooth up
    # the strip carries the tooth up alongside, then the wedge slides it in,
    # decelerating so the last quarter of the slide takes a quarter of the time
    rise = min(1.0, ph / 0.60)
    rise = rise * rise * (3 - 2 * rise)
    u = max(0.0, min(1.0, (ph - 0.40) / 0.60))
    close = 1.0 - (1.0 - u) ** 2.6
    x_off = gap * (1.0 - close)
    y = y_open + (y_shut - y_open) * rise
    # same order as the chain: the arriving tooth's body, the tooth it locks
    # into, then the arriving claw over it - so neither body swallows the other
    # the arriving tooth is a step darker until it locks, then it comes up to
    # full brightness on the last frame, so the eye can follow it the whole way
    dim = 0.72 + 0.28 * max(0.0, (ph - 0.82) / 0.18)
    draw_tooth(a, cx, y, k, +1, x_off, 0.0, big=True, part='body', dim=dim)
    draw_tooth(a, cx, yL, k, -1, 0.0, 0.0, big=True)
    if ph > 0.9:
        P.glow(a, cx + 26, y_shut + 8, 100, (255, 210, 130), 0.22 * (ph - 0.9) / 0.1, 1.8)
    draw_tooth(a, cx, y, k, +1, x_off, 0.10 + 0.20 * ph, big=True, part='claw', dim=dim)
    _grade(a)
    return a


# ---------------------------------------------------------------- plan view: the Y
# Redrawn from the Wikimedia Commons featured animation "Zipper animated"
# (plan view from above, translucent body).  The two rows come in on diverging
# tapes, the arms of the Y turn each tooth square, and the rows leave as one
# interlocked column.
Y_CX = 270.0
Y_THROAT = 470.0
Y_PITCH = 34.0
Y_TAN = 0.2126          # 12 degrees


def _rot_pts(pts, cx, cy, ang):
    ca, sa = np.cos(ang), np.sin(ang)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def _y_tooth(a, x, y, s, ang, col_d, col_m, col_l, col_h):
    """One element seen from above: a block with its head turned toward the
    seam.  s = +1 right row, -1 left row."""
    nub = [(-13, -4), (-9, -5), (-9, 5), (-13, 4)]
    blk = [(-9, -6), (9, -6), (9, 6), (-9, 6)]
    if s < 0:
        nub = [(-px_, py_) for px_, py_ in nub]
        blk = [(-px_, py_) for px_, py_ in blk]
    for pts, c_d, c_m in ((blk, col_d, col_m), (nub, col_d, col_m)):
        m = P.mask_poly(_rot_pts(pts, x, y, ang))
        P.paint(a, m, c_m)
        P.paint(a, P.edge_top(m) & ~P.edge_bottom(m), col_h)
        P.paint(a, P.edge_bottom(m) & ~P.edge_top(m), c_d)
        P.outline(a, m, (14, 9, 4))


def panel_y(a, st, t):
    a[:] = np.array((12, 14, 21), np.uint8)
    _bg(a, t, (Y_CX, Y_THROAT), 0.10, top_fade=90)
    _dust(a, t, 10)
    cx, yt = Y_CX, Y_THROAT
    scroll = ((t / 1.2) % 1.0) * Y_PITCH

    # the two tapes, diverging at twelve degrees, running off the top edge
    for s in (-1, 1):
        x_top = cx + s * (yt + 80.0) * Y_TAN
        band = P.mask_poly([(cx + s * 6, yt + 30), (x_top + s * 10, -80),
                            (x_top + s * 66, -80), (cx + s * 66, yt + 30)])
        P.paint(a, band, TAPE_M)
        _vgrad_on(a, band, TAPE_L, TAPE_D, 0.45)
        P.outline(a, band, (10, 11, 15))
        for i in range(11):
            yy = -60 + i * 64
            xx = cx + s * (yt - yy) * Y_TAN
            P.blend(a, P.mask_poly([(xx - 6, yy), (xx + 6, yy), (xx + 6, yy + 4), (xx - 6, yy + 4)]),
                    STITCH, 0.30)

    # the elements, one row each, half a pitch out of step
    for s in (-1, 1):
        for i in range(-4, 30):
            y = -90 + i * Y_PITCH + scroll + (Y_PITCH / 2.0 if s < 0 else 0.0)
            if y < -100 or y > P.H + 100:
                continue
            d = yt - y
            if d > 0:
                x = cx + s * d * Y_TAN
                ang = s * (-0.2094) * max(0.0, min(1.0, d / 120.0))
            else:
                x = cx + s * 5.0
                ang = 0.0
            if s > 0:
                _y_tooth(a, x, y, s, ang, (118, 76, 22), (198, 142, 46), (238, 192, 86), (252, 234, 160))
            else:
                _y_tooth(a, x, y, s, ang, (92, 80, 58), (168, 150, 106), (208, 192, 142), (242, 234, 200))

    # the body from above, translucent so the elements show through it
    stem = P.mask_line(cx, yt - 6, cx, P.H + 40, 74)
    arm_l = P.mask_line(cx - 4, yt - 10, cx - (yt + 80) * Y_TAN - 4, -80, 58)
    arm_r = P.mask_line(cx + 4, yt - 10, cx + (yt + 80) * Y_TAN + 4, -80, 58)
    body = stem | arm_l | arm_r
    # the shadow it lays on the tapes, then the glass over them
    sh = np.zeros_like(body)
    sh[5:, 6:] = body[:-5, :-6]
    P.blend(a, sh & ~body, (4, 6, 10), 0.45)
    P.blend(a, body, (176, 192, 214), 0.34)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, body & (((xx + yy) % 7) == 0), (214, 226, 240), 0.10)
    P.blend(a, body & (((xx + yy) % 7) == 4), (60, 72, 92), 0.10)
    P.outline(a, body, (206, 220, 236))
    ring = _erode(body, 3) & ~_erode(body, 4)
    P.blend(a, ring, (70, 84, 106), 0.35)
    # the wedge between the arms, its point at the throat
    wedge = P.mask_poly([(cx - 30, yt - 112), (cx + 30, yt - 112), (cx, yt + 4)])
    _metal(a, wedge, ST_L, ST_X, ST_D)
    hatch(a, wedge, (200, 216, 236), step=5, alpha=0.16, slope=1)
    P.paint(a, P.edge_left(wedge) & ~P.edge_right(wedge), ST_X)
    P.paint(a, P.edge_right(wedge) & ~P.edge_left(wedge), (26, 31, 40))
    P.paint(a, P.edge_bottom(wedge), (28, 34, 44))
    P.outline(a, wedge, (10, 12, 18))
    _grade(a)
    return a

"""Paperclip on water - high-level pixel renderer, 540x960 internal (2x nearest -> 1080x1920).

Staging: two water drops stand on the surface, arms raised, hands clasped above the
middle of the gap. The water between them is a taut bright skin; the paperclip rests
on that skin under the bridge of their arms, and the skin bows under its weight.

Scene 2 (the strain) is animated: anticipation, eased press, squash/stretch,
trembling with per-drop phase offsets, spray, and a slip/yank.
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

W, H = 540, 960
SURF = 690                      # resting water surface line
FPS = 30

BAY = (np.array([
    [0, 32, 8, 40, 2, 34, 10, 42],
    [48, 16, 56, 24, 50, 18, 58, 26],
    [12, 44, 4, 36, 14, 46, 6, 38],
    [60, 28, 52, 20, 62, 30, 54, 22],
    [3, 35, 11, 43, 1, 33, 9, 41],
    [51, 19, 59, 27, 49, 17, 57, 25],
    [15, 47, 7, 39, 13, 45, 5, 37],
    [63, 31, 55, 23, 61, 29, 53, 21]], dtype=np.float32) + 0.5) / 64.0
BAYER = np.tile(BAY, (H // 8 + 2, W // 8 + 2))[:H, :W]

AIR      = [(0.00, (10, 17, 32)), (0.30, (18, 33, 54)), (0.62, (30, 55, 82)),
            (0.88, (44, 78, 108)), (1.00, (56, 94, 126))]
WATER    = [(0.00, (96, 180, 218)), (0.05, (48, 130, 184)), (0.20, (26, 92, 148)),
            (0.55, (14, 54, 100)), (1.00, (7, 26, 54))]
FOAM     = (216, 247, 255)
SKIN_HI  = (188, 240, 253)
SKIN_M   = (104, 192, 232)
SKIN_D   = (50, 138, 194)
DROP     = [(26, 70, 118), (48, 114, 168), (82, 166, 212), (134, 205, 238), (206, 244, 255)]
SILVER   = [(38, 46, 60), (86, 98, 116), (146, 160, 180), (204, 216, 230), (252, 254, 255)]
SOAPC    = [(58, 44, 32), (188, 160, 118), (222, 198, 156), (246, 232, 202), (255, 250, 236)]
EYE_W    = (250, 253, 255)
EYE_D    = (14, 20, 32)
MOUTH    = (22, 36, 58)
TONGUE   = (150, 62, 78)

LX, LY, LZ = -0.55, -0.62, 0.56

# ---------------------------------------------------------------- layout
R = 92
XS = [136, 400]
SURF_Y = SURF
CLIP_X = 268
CLASP_Y = SURF - 150
HAND_Y = CLASP_Y


# ---------------------------------------------------------------- core
def ramp_lookup(vals, stops, bayer):
    out = np.zeros(vals.shape + (3,), np.uint8)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        m = (vals >= p0) & (vals < p1)
        f = (vals - p0) / max(1e-9, p1 - p0)
        out[m] = c0
        out[m & (f > bayer)] = c1
    out[vals >= stops[-1][0]] = stops[-1][1]
    return out


def build_air():
    ys = np.broadcast_to((np.arange(SURF)[:, None] / (SURF - 1.0)), (SURF, W))
    a = ramp_lookup(ys, AIR, BAYER[:SURF])
    yy, xx = np.mgrid[0:SURF, 0:W]
    d = np.hypot((xx - 400) * 0.62, (yy + 30)) / 390.0
    k = np.clip(0.62 - d, 0, None) * 0.95
    beam = np.exp(-((xx - CLIP_X) / (86 + yy * 0.30)) ** 2) * 0.55
    mist = np.exp(-((yy - 430) / 150.0) ** 2) * 0.30 + np.exp(-((yy - 250) / 90.0) ** 2) * 0.12
    k = np.clip(k + beam + mist, 0, 1.4)
    m = k > BAYER[:SURF]
    base = a.astype(np.int16)
    base[m] += np.stack([k * 15, k * 21, k * 27], -1)[m].astype(np.int16)
    return np.clip(base, 0, 255).astype(np.uint8)


AIR_IMG = build_air()
AIRCACHE = np.zeros((H, W, 3), np.uint8)
AIRCACHE[:SURF] = AIR_IMG
AIRCACHE[SURF:] = AIR_IMG[-1]

# vignette
_yy, _xx = np.mgrid[0:H, 0:W]
_d = np.hypot((_xx - W / 2) / (W * 0.78), (_yy - H * 0.52) / (H * 0.82))
VIG = np.clip((_d - 0.62) * 1.5, 0, 0.55)


def shade_blob(a, x0, x1, y0, y1, mask, lam, ramp):
    n = len(ramp)
    v = np.clip(lam, 0, 0.999)
    b = (v * n).astype(np.int32)
    b = b + ((v * n - b) > BAYER[y0:y1, x0:x1]).astype(np.int32)
    b = np.clip(b, 0, n - 1)
    px = np.array(ramp, np.uint8)[b]
    a[y0:y1, x0:x1][mask] = px[mask]


def drop_geom(cx, cy, r, sx, sy, point=3.40):
    hw = r * 1.9 * max(sx, 1.0)
    x0, x1 = int(cx - hw) - 2, int(cx + hw) + 3
    y0, y1 = int(cy - r * point * sy) - 2, int(cy + r * sy) + 3
    x0, x1 = max(0, x0), min(W, x1)
    y0, y1 = max(0, y0), min(H, y1)
    ys, xs = np.mgrid[y0:y1, x0:x1]
    X = (xs - cx) / max(1e-6, sx)
    dY = (ys - cy) / max(1e-6, sy)
    k = np.clip(-dY / (r * point), 0, 1)
    hw_up = r * np.cos(k * np.pi / 2) ** 0.72
    hw_dn = np.sqrt(np.clip(r * r - dY * dY, 0, None))
    hwv = np.where(dY <= 0, hw_up, hw_dn)
    mask = (np.abs(X) <= hwv) & (dY <= r) & (dY >= -r * point)
    u = np.clip(X / r, -1, 1)
    v = np.clip(dY / r, -1, 1)
    nz = np.sqrt(np.clip(1 - u * u - v * v * 0.55, 0, 1))
    lam = np.clip(u * LX + v * LY + nz * LZ, 0, 1)
    lam = 0.06 + 1.05 * lam
    return (x0, x1, y0, y1), mask, lam


def draw_drop(a, cx, cy, r, sx=1.0, sy=1.0, ramp=DROP):
    bb, mask, lam = drop_geom(cx, cy, r, sx, sy)
    shade_blob(a, *bb, mask, lam, ramp)
    x0, x1, y0, y1 = bb
    ys, xs = np.mgrid[y0:y1, x0:x1]
    hx, hy = cx - r * 0.40 * sx, cy - r * 0.50 * sy
    sp = ((xs - hx) / (r * 0.21)) ** 2 + ((ys - hy) / (r * 0.15)) ** 2 <= 1
    sp &= mask
    a[y0:y1, x0:x1][sp] = ramp[-1]
    ce = ((xs - cx) / (r * 0.90)) ** 2 + ((ys - (cy + r * 0.985 * sy)) / (r * 0.055)) ** 2 <= 1
    ce &= mask
    a[y0:y1, x0:x1][ce] = ramp[1]
    # refraction streaks inside the body
    for k, (fx, fy, rr) in enumerate(((-0.34, 0.62, 0.26), (-0.02, 0.74, 0.20), (0.26, 0.56, 0.16))):
        sx0, sy0 = cx + r * fx * sx, cy + r * fy * sy
        st = ((xs - sx0) / (r * rr)) ** 2 + ((ys - sy0) / (r * 0.06)) ** 2 <= 1
        st &= mask
        a[y0:y1, x0:x1][st] = ramp[3] if k % 2 == 0 else ramp[2]
    # head highlight
    hh = ((xs - (cx - r * 0.10 * sx)) / (r * 0.26)) ** 2 + ((ys - (cy - r * 0.92 * sy)) / (r * 0.14)) ** 2 <= 1
    hh &= mask
    a[y0:y1, x0:x1][hh] = ramp[4]
    # silhouette: dark rim, bright on the light side
    m = np.zeros((H, W), bool)
    m[y0:y1, x0:x1] = mask
    er = m.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        er &= np.roll(np.roll(m, dy, 0), dx, 1)
    edge = m & ~er
    rim = np.zeros((H, W), bool)
    rim[y0:y1, x0:x1] = lam > 0.62
    out = edge & ~rim
    a[out] = (20, 52, 84)
    a[edge & rim] = ramp[-1]


def limb(d, p0, p1, w0, w1, col, edge, curve=0.0):
    """tapered arm, optionally bowed sideways by `curve`"""
    x0, y0 = p0
    x1, y1 = p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    mx += -dy / L * curve
    my += dx / L * curve
    steps = 12
    left, right = [], []
    for i in range(steps + 1):
        u = i / steps
        px = (1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1
        py = (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1
        w = w0 + (w1 - w0) * u
        qx = 2 * (1 - u) * (mx - x0) + 2 * u * (x1 - mx)
        qy = 2 * (1 - u) * (my - y0) + 2 * u * (y1 - my)
        nL = math.hypot(qx, qy) or 1
        nx, ny = -qy / nL, qx / nL
        left.append((px + nx * w, py + ny * w))
        right.append((px - nx * w, py - ny * w))
    d.polygon(left + right[::-1], fill=col)
    d.line(left, fill=(170, 228, 250), width=3)
    d.line(right, fill=edge, width=3)
    d.line([(p[0] + (q[0] - p[0]) * 0.18, p[1] + (q[1] - p[1]) * 0.18)
            for p, q in zip(left, right)], fill=(66, 152, 202), width=2)


def overlay():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))


def compose(base, ov):
    im = Image.fromarray(base).convert('RGBA')
    return np.array(Image.alpha_composite(im, ov).convert('RGB'))


# ---------------------------------------------------------------- water
def surface_curve(dip, lift, trem=0.0, t=0.0):
    xs = np.arange(W, dtype=np.float32)
    y = np.full(W, float(SURF))
    for x0 in XS:
        y -= lift * np.exp(-((xs - x0) / 70.0) ** 2)
    y += dip * np.exp(-((xs - CLIP_X) / 104.0) ** 2)
    # the same gentle ripple in every frame, so the surface never reads dead straight
    # in one board and wavy in another
    y += 1.5 * np.sin(xs / 47.0 + 1.1) + 0.8 * np.sin(xs / 24.0 - 0.4)
    if trem > 0.01:
        y += trem * 1.4 * math.sin(2 * math.pi * 7.0 * t) * np.exp(-((xs - CLIP_X) / 40.0) ** 2)
        for i, x0 in enumerate(XS):
            y += trem * 1.2 * math.sin(2 * math.pi * 6.3 * t + i * 2.1) * np.exp(-((xs - x0) / 55.0) ** 2)
    return y


def water_frame(curve, t):
    ys = np.arange(H, dtype=np.float32)[:, None]
    depth = ys - curve[None, :]
    vals = np.clip(depth / 300.0, 0, 1)
    col = ramp_lookup(vals, WATER, BAYER)
    a = AIRCACHE.copy()
    m = depth >= 0
    a[m] = col[m]
    globals()['_LAST_WATER'] = col
    globals()['_LAST_CURVE'] = curve
    line = (depth >= -1.4) & (depth < 1.7)
    a[line] = FOAM
    lip = (depth >= 1.7) & (depth < 3.4)
    a[lip] = SKIN_M
    lip2 = (depth >= 3.4) & (depth < 5.2)
    a[lip2] = SKIN_D
    # caustic sparkles drifting under the surface
    for i in range(7):
        px = int((i * 91 + t * 40 * (1 + i % 3)) % (W + 120) - 60)
        py = int(SURF + 40 + (i * 37) % 120)
        wdt = 14 + (i % 3) * 8
        if 0 <= py < H - 1:
            for k in range(wdt):
                x = px + k
                if 0 <= x < W:
                    a[py, x] = (60, 150, 200)
                    if k % 4 == 0 and py + 1 < H:
                        a[py + 1, x] = (86, 176, 216)
    return a



def blit_under(a, ov, curve, k=0.52, alpha=1.0):
    """composite a layer, tinting whatever part of it is under the surface"""
    arr = np.array(ov)
    al = (arr[:, :, 3].astype(np.float32) / 255.0)[:, :, None] * alpha
    rgb = arr[:, :, :3].astype(np.float32)
    if curve is not None:
        dep = np.arange(H, dtype=np.float32)[:, None] - curve[None, :]
        m = np.clip((dep - 2.0) / 30.0, 0, 1) * k
        rgb = rgb * (1 - m[:, :, None]) + np.array([34, 108, 162], np.float32) * m[:, :, None]
    return np.clip(a.astype(np.float32) * (1 - al) + rgb * al, 0, 255).astype(np.uint8)


def draw_tear(a, gap):
    """the rip the clip falls through: a point at the top, opening downward with smooth
    edges that thin and shine, water thrown off both sides."""
    if gap <= 0:
        return a
    curve = globals().get('_LAST_CURVE')
    surf = float(curve[CLIP_X]) if curve is not None else float(SURF)
    S = 2
    ov = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    h0 = 74.0 + 34.0 * min(1.0, gap / 34.0)
    n = 60
    left, right = [], []
    for k in range(n + 1):
        f = k / n
        y = surf - 6 + h0 * f
        w = gap * math.sin(math.pi * f ** 0.72) ** 0.85
        left.append(((CLIP_X - w) * S, y * S))
        right.append(((CLIP_X + w) * S, y * S))
    # the opening: water seen down the split, close to the water around it
    for k in range(n):
        f = k / n
        g = f ** 0.8
        col = (int(30 - 18 * g), int(80 - 44 * g), int(124 - 58 * g), int(255 - 90 * g ** 1.6))
        d.polygon([left[k], right[k], right[k + 1], left[k + 1]], fill=col)
    # the skin curls back where it is stretched thinnest
    for sgn in (-1, 1):
        for k in range(16):
            f0 = 0.16 + 0.015 * k
            f1 = f0 + 0.016
            w0 = gap * math.sin(math.pi * f0 ** 0.72) ** 0.85
            w1 = gap * math.sin(math.pi * f1 ** 0.72) ** 0.85
            y0 = surf - 6 + h0 * f0
            y1 = surf - 6 + h0 * f1
            curl0 = 13 * math.sin(math.pi * (k / 15.0))
            d.line([((CLIP_X + sgn * (w0 + curl0)) * S, y0 * S),
                    ((CLIP_X + sgn * (w1 + curl0 * 1.05)) * S, y1 * S)],
                   fill=(226, 250, 255, 255), width=4 * S // 2)
    # soft glow where the skin is stretched thin
    for pts in (left, right):
        d.line(pts, fill=(150, 220, 246, 80), width=13)
    # the shiny edge: thin at the tips, heaviest in the middle, and it dies out at the bottom
    for pts, lit in ((left, 255), (right, 210)):
        for k in range(len(pts) - 1):
            f = k / (len(pts) - 1)
            wd = 0.9 + 4.6 * math.sin(math.pi * f) ** 0.55
            fade = min(1.0, 3.2 * min(f, 1 - f) + 0.10) * (1.0 - 0.85 * max(0.0, f - 0.62) / 0.38)
            d.line([pts[k], pts[k + 1]], fill=(232, 252, 255, int(lit * fade)),
                   width=max(1, int(round(wd * S * 0.5))))
    # water thrown off the edges
    for k in range(7):
        f = 0.18 + 0.11 * k
        if f > 0.92:
            break
        y = surf - 6 + h0 * f
        w = gap * math.sin(math.pi * f ** 0.72) ** 0.85
        sgn = -1 if k % 2 else 1
        for j in range(2):
            dx = CLIP_X + sgn * (w + 11 + j * 16)
            dy = y - 10 - j * 11 + 5 * math.sin(k * 1.9 + j)
            r = 4 - j
            d.ellipse([(dx - r) * S, (dy - r) * S, (dx + r) * S, (dy + r) * S],
                      fill=(SKIN_HI if j < 1 else SKIN_M) + (255,))
    return compose(a, ov.resize((W, H), Image.LANCZOS))


def membrane(a, sag=0.0, trem=0.0, t=0.0, gap=0.0):
    """the taut skin stretched between the two drops, bowing under the clip's weight.
    when it splits, the two halves end cleanly at the rip."""
    curve = globals().get('_LAST_CURVE')
    if curve is None:
        return a
    x0 = int(XS[0] + R * 0.90)
    x1 = int(XS[1] - R * 0.90)
    if x1 - x0 < 14:
        return a
    ov = overlay()
    d = ImageDraw.Draw(ov)
    mid = 0.5 * (x0 + x1)
    half = 0.5 * (x1 - x0)
    bow = 3.0 + 26.0 * sag + 1.2 * trem * math.sin(2 * math.pi * 8.0 * t)

    def yy(x):
        u = (x - mid) / half
        return float(curve[x]) + bow * (1.0 - u * u) ** 1.15

    def th(x):
        u = (x - mid) / half
        return 4.0 + 17.0 * (1.0 - u * u) ** 0.75

    spans = [(x0, int(CLIP_X - gap)), (int(CLIP_X + gap), x1)] if gap > 0 else [(x0, x1)]
    for xa, xb in spans:
        if xb - xa < 6:
            continue
        top = [(x, yy(x)) for x in range(xa, xb + 1)]
        bot = [(x, yy(x) + th(x)) for x in range(xa, xb + 1)]
        d.polygon(top + bot[::-1], fill=SKIN_D + (255,))
        d.polygon(top + [(x, y + 0.50 * (b[1] - y)) for (x, y), b in zip(top, bot)][::-1],
                  fill=SKIN_M + (255,))
        d.polygon(top + [(x, y + 0.22 * (b[1] - y)) for (x, y), b in zip(top, bot)][::-1],
                  fill=SKIN_HI + (255,))
        d.line(top, fill=(232, 252, 255, 255), width=2)
    if gap <= 0:
        gx = int(CLIP_X + 7 * math.sin(2 * math.pi * 1.4 * t))
        gy = yy(gx) + 2.5
        d.ellipse([gx - 9, gy - 2, gx + 9, gy + 2], fill=(248, 254, 255, 235))
    return compose(a, ov)


# ---------------------------------------------------------------- scene
def render(p):
    t = p.get('t', 0.5)
    dip = p.get('dip', 0.0)
    lift = p.get('lift', 0.0)
    tr = p.get('trem', 0.0)
    sag = p.get('sag', 0.0)
    antic = p.get('antic', 0.0)
    slip = p.get('slip', 0.0)
    release = p.get('release', 0.0)
    faint = p.get('faint', (0, 0))
    look = p.get('look', (0, 0))
    gap = p.get('gap', 0.0)
    soap = p.get('soap')

    a = water_frame(surface_curve(dip, lift, tr, t), t)

    drops = []
    for i, x0 in enumerate(XS):
        ph = i * 1.7
        jx = tr * 1.8 * math.sin(2 * math.pi * 10.5 * t + ph)
        jy = tr * 1.4 * math.sin(2 * math.pi * 11.8 * t + ph * 1.9)
        sy = 1.0 + 0.07 * math.sin(math.pi * antic) - 0.11 * sag
        sy += 0.030 * tr * math.sin(2 * math.pi * 12.5 * t + ph)
        if faint[i]:
            sy *= 0.94
        sx = 1.0 / sy
        cy = SURF - R * sy * 0.62
        drops.append(dict(i=i, cx=x0 + jx, cy=cy + jy, sx=sx, sy=sy))

    ov = overlay()
    d = ImageDraw.Draw(ov)
    for dp in drops:
        d.ellipse([dp['cx'] - R * 0.72, SURF + 8, dp['cx'] + R * 0.72, SURF + 12 + R * 1.1],
                  fill=(34, 112, 166, 55))
    a = compose(a, ov)

    # ---- arms and clasp
    ov = overlay()
    d = ImageDraw.Draw(ov)
    clasp_x = CLIP_X + 0.6 * tr * math.sin(2 * math.pi * 10.5 * t)
    clasp_y = CLASP_Y + dip * 0.30 + 1.2 * tr * math.sin(2 * math.pi * 9.5 * t)
    slide = 26 * slip
    for i, dp in enumerate(drops):
        side = 1 if i == 0 else -1
        sh = (dp['cx'] + side * R * dp['sx'] * 0.70, dp['cy'] + R * dp['sy'] * 0.05)
        hx = clasp_x + (slide if side < 0 else -slide * 0.25)
        hy = clasp_y + (10 * slip if side < 0 else 0)
        if release > 0:
            hx = sh[0] + side * 6 + (hx - sh[0] - side * 6) * (1 - release)
            hy = hy + 96 * release
        limb(d, sh, (hx, hy), 20, 14, DROP[2], DROP[0], curve=side * 8)
    if release < 0.35:
        for off in ((-10, 1), (10, 3)):
            hx, hy = clasp_x + off[0], clasp_y + off[1]
            d.ellipse([hx - 18, hy - 15, hx + 18, hy + 15], fill=(20, 52, 84))
            d.ellipse([hx - 16, hy - 13, hx + 16, hy + 13], fill=DROP[2])
            d.ellipse([hx - 13, hy - 10, hx + 9, hy + 8], fill=DROP[3])
            d.ellipse([hx - 9, hy - 7, hx + 4, hy + 2], fill=DROP[4])
            for f in range(3):
                fy = hy - 8 + f * 6
                d.line([(hx + 2, fy), (hx + 15, fy + 1)], fill=DROP[1], width=2)
    a = compose(a, ov)

    for dp in drops:
        draw_drop(a, dp['cx'], dp['cy'], R, dp['sx'], dp['sy'])

    # bodies sink into the water: fade what is under the surface, keep the waterline crisp
    col = globals().get('_LAST_WATER')
    curve = globals().get('_LAST_CURVE')
    if col is not None and curve is not None:
        ys = np.arange(H, dtype=np.float32)[:, None]
        depth = ys - curve[None, :]
        below = depth >= 1.0
        a[below] = (0.40 * a[below].astype(np.float32) + 0.60 * col[below].astype(np.float32)).astype(np.uint8)
        line = (depth >= -1.4) & (depth < 1.7)
        a[line] = FOAM
        lip = (depth >= 1.7) & (depth < 3.4)
        a[lip] = SKIN_M

    a = draw_tear(a, gap)
    a = membrane(a, sag=sag, trem=tr, t=t, gap=gap)

    ov = overlay()
    d = ImageDraw.Draw(ov)
    for dp in drops:
        face(d, dp, sag=sag, trem=tr, antic=antic,
             slip=(slip if dp['i'] == 1 else 0.0), faint=faint[dp['i']], look=look)
    if soap:
        so = overlay()
        soap_bar(ImageDraw.Draw(so), *soap)
        a = blit_under(a, so, globals().get('_LAST_CURVE'), k=0.52)
    if p.get('clip_show', True):
        cl = overlay()
        cbase = SURF + dip - 4 + p.get('clip_dy', 0.0)
        clip(ImageDraw.Draw(cl), CLIP_X, cbase, tr, t, sink=p.get('clip_sink', 0.0))
        if p.get('clip_tilt', 0.0):
            cl = cl.rotate(p['clip_tilt'], resample=Image.BICUBIC,
                           center=(CLIP_X, cbase - 40))
        a = blit_under(a, cl, globals().get('_LAST_CURVE'), k=0.60,
                       alpha=p.get('clip_alpha', 255) / 255.0)
    spray(d, t, p.get('spray', tr), dip)
    for i in range(9):
        mx = (i * 61 + 40 + 14 * math.sin(t * 6.2 + i)) % W
        my = (SURF - 40) - ((i * 53 + t * 220 * (0.6 + 0.3 * (i % 3))) % (SURF - 120))
        r0 = 2 + (i % 3)
        d.ellipse([mx - r0, my - r0, mx + r0, my + r0], fill=(150, 210, 238, 120))
        d.rectangle([mx - 1, my - r0, mx, my - r0 + 1], fill=(230, 248, 255, 160))
    a = compose(a, ov)

    v = VIG[:, :, None]
    a = np.clip(a.astype(np.float32) * (1 - v * 0.75), 0, 255).astype(np.uint8)
    return a


def scene(t):
    def seg(t0, t1):
        return min(1.0, max(0.0, (t - t0) / (t1 - t0)))

    def ease(x):
        return x * x * (3 - 2 * x)

    antic = seg(0.00, 0.07)
    press = ease(seg(0.07, 0.26))
    trem = seg(0.24, 0.78)
    slip = ease(seg(0.76, 0.86))
    snap = ease(seg(0.86, 0.93))
    land = seg(0.00, 0.045)
    land_y = -52 * (1 - land) - 8 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.045) / 0.05)))
    sag = press * (1 - 0.28 * slip * (1 - snap))
    return render(dict(t=t, dip=52 * sag, lift=10 * sag + 5 * antic,
                       trem=trem * (1 - 0.45 * slip) * 1.9, sag=sag, antic=antic,
                       slip=slip, clip_dy=land_y))


def face(d, dp, sag, trem, antic, slip, faint=0, look=(0, 0)):
    cx, cy, r, sx, sy = dp['cx'], dp['cy'], R, dp['sx'], dp['sy']
    ey = cy - r * 0.44 * sy + look[1] * 2
    ex = r * 0.36
    lk = 3 * sag + look[1]
    open_k = 1.0 - 0.26 * sag + 0.22 * slip
    ew, eh = 17, max(9, int(19 * open_k))
    for sgn in (-1, 1):
        px = cx + sgn * ex + (5 * slip if sgn > 0 else 0) + look[0] * 3
        if faint:
            # X straight on the body: no white behind it
            for a0, b0 in (((px - 11, ey - 9), (px + 11, ey + 9)),
                           ((px + 11, ey - 9), (px - 11, ey + 9))):
                d.line([a0, b0], fill=DROP[0], width=7)
            for a0, b0 in (((px - 10, ey - 9), (px + 10, ey + 8)),
                           ((px + 10, ey - 9), (px - 10, ey + 8))):
                d.line([a0, b0], fill=(12, 30, 52), width=4)
            continue
        # socket shadow on the body
        d.ellipse([px - ew - 5, ey - eh - 12, px + ew + 5, ey - eh + 2], fill=(30, 82, 130, 45))
        # sclera
        d.ellipse([px - ew, ey - eh, px + ew, ey + eh], fill=EYE_W)
        # iris + pupil + catchlight
        d.ellipse([px - 10, ey - 10 + lk, px + 10, ey + 10 + lk], fill=(50, 124, 176))
        d.ellipse([px - 9, ey - 8 + lk, px + 9, ey + 10 + lk], fill=(30, 84, 132))
        d.ellipse([px - 6, ey - 6 + lk, px + 6, ey + 6 + lk], fill=EYE_D)
        d.ellipse([px - 8, ey - 8 + lk, px - 2, ey - 2 + lk], fill=EYE_W)
        d.rectangle([px + 3, ey + 2 + lk, px + 5, ey + 4 + lk], fill=(120, 190, 226))
        # upper lid line
        d.arc([px - ew, ey - eh, px + ew, ey + eh], 200, 340, fill=DROP[0], width=3)
        # lower lid line
        d.line([(px - ew + 4, ey + eh + 1), (px + ew - 4, ey + eh + 1)], fill=(96, 176, 216), width=2)
        # brow: its own beat, angled down toward the middle
        by = ey - eh - 12 - int(3 * antic) + int(2 * trem * math.sin(ey * 0.3))
        tilt = int(13 * sag) - int(9 * antic)
        d.line([(px + sgn * 15, by - tilt), (px - sgn * 14, by + tilt + 4)], fill=DROP[0], width=8)
        d.line([(px + sgn * 14, by - tilt - 2), (px - sgn * 13, by + tilt + 2)], fill=(40, 96, 146), width=3)
    # mouth
    my = cy + r * 0.08 * sy
    if faint:
        d.ellipse([cx - 10, my - 8, cx + 10, my + 8], fill=DROP[0])
        d.ellipse([cx - 7, my - 5, cx + 7, my + 5], fill=MOUTH)
        return
    if sag < 0.12:
        d.line([(cx - 13, my), (cx + 13, my)], fill=DROP[0], width=5)
        d.line([(cx - 12, my + 1), (cx + 12, my + 1)], fill=MOUTH, width=2)
    else:
        w = 15 + int(6 * sag)
        h = 6 + int(9 * sag)
        d.ellipse([cx - w - 2, my - h - 2, cx + w + 2, my + h + 2], fill=DROP[0])
        d.ellipse([cx - w, my - h, cx + w, my + h], fill=MOUTH)
        d.ellipse([cx - w + 4, my - h + 5, cx + w - 4, my + h - 1], fill=TONGUE)
        d.line([(cx - w + 3, my - h + 3), (cx + w - 3, my - h + 3)], fill=(240, 242, 248), width=3)
    if sag > 0.35:
        bx = cx + r * 0.62
        byy = cy - r * 0.56 + int(5 * sag)
        d.ellipse([bx - 6, byy - 9, bx + 6, byy + 6], fill=SKIN_HI)
        d.ellipse([bx - 3, byy - 7, bx + 1, byy - 1], fill=(255, 255, 255))


def soap_bar(d, x, y, sq=1.0, tilt=0.0, look=(0, 0), face_on=True, alpha=255):
    """a bar of soap with weight: two faces, a bevel seam, a wet rim, a face that
    knows it is about to ruin someone's day, and foam where it touches the water."""
    w, h = 55 * sq, 28 / sq
    x0, y0, x1, y1 = x - w, y - h, x + w, y + h
    r = int(min(w, h) * 0.58)
    # shadow and the dent it makes in the surface
    d.ellipse([x0 - 9, y1 - 12, x1 + 9, y1 + 16], fill=(10, 58, 104, 165))
    d.ellipse([x0 + 6, y1 - 6, x1 - 6, y1 + 8], fill=(8, 44, 84, 120))
    # front face, turned away from the light
    d.rounded_rectangle([x0, y0 + 9, x1, y1], radius=r, fill=SOAPC[1])
    # top face, catching the light
    d.rounded_rectangle([x0, y0, x1, y1 - 9], radius=r, fill=SOAPC[2])
    d.rounded_rectangle([x0 + 3, y0 + 2, x1 - 7, y1 - 13], radius=max(3, r - 2), fill=SOAPC[3])
    d.rounded_rectangle([x0 + 6, y0 + 4, x0 + w * 0.70, y1 - 18], radius=max(2, r - 4), fill=SOAPC[4])
    # bevel seam where the two faces meet
    d.line([(x0 + 7, y1 - 9), (x1 - 7, y1 - 9)], fill=SOAPC[0], width=2)
    d.line([(x0 + 7, y1 - 8), (x1 - 7, y1 - 8)], fill=(214, 188, 146), width=1)
    # wet rim light along the top edge
    d.arc([x0 + 1, y0 + 1, x1 - 1, y0 + 2 * r + 1], 175, 330, fill=(255, 254, 246), width=2)
    if face_on:
        ex, ey = w * 0.36, y - h * 0.12 + look[1]
        for sgn in (-1, 1):
            px = x + sgn * ex + look[0]
            # brow, its own beat
            by = ey - 15
            d.line([(px - sgn * 9, by + 1), (px + sgn * 8, by - 2)], fill=SOAPC[0], width=4)
            d.ellipse([px - 10, ey - 11, px + 10, ey + 11], fill=(252, 250, 240))
            d.ellipse([px - 7, ey - 8, px + 7, ey + 8], fill=(44, 34, 28))
            d.ellipse([px - 5, ey - 6, px - 1, ey - 2], fill=(255, 255, 255))
            d.arc([px - 10, ey - 11, px + 10, ey + 11], 195, 345, fill=SOAPC[0], width=2)
        # mouth: a flat smirk that lifts at one corner
        my = ey + 17
        d.line([(x - 12, my + 1), (x + 12, my - 2)], fill=SOAPC[0], width=4)
        d.line([(x + 12, my - 2), (x + 15, my - 6)], fill=SOAPC[0], width=3)
    # foam where the bar sits in the water
    for i, (fx, fy, fr) in enumerate(((-0.85, 0.72, 6), (-0.55, 0.86, 5), (0.72, 0.80, 6),
                                      (0.95, 0.62, 4), (-0.2, 0.95, 4), (0.45, 0.92, 5))):
        bx = x + fx * w
        by = y + fy * h
        d.ellipse([bx - fr, by - fr, bx + fr, by + fr], fill=FOAM)
        d.ellipse([bx - fr + 1, by - fr + 1, bx + 1, by + 1], fill=(255, 255, 255))


def clip(d, cx, base, trem, t, sink=0.0):
    """gem paperclip, front view: wide bottom bend, wide top bend from the left wire
    over to the middle wire, free end of the middle wire inside the bottom loop."""
    w, h = 22, 138
    top = base - h
    cx = cx + 1.5 * trem * math.sin(2 * math.pi * 9 * t)
    wire = 7
    d.ellipse([cx - w - 9, base - 7, cx + w + 9, base + 16], fill=(24, 92, 144, 130))
    d.arc([cx - w, base - 2 * w, cx + w, base], 0, 180, fill=SILVER[2], width=wire)
    d.line([(cx - w, base - w), (cx - w, top + w * 0.5)], fill=SILVER[3], width=wire)
    d.line([(cx + w, base - w), (cx + w, top + 5)], fill=SILVER[2], width=wire)
    d.arc([cx - w, top, cx, top + w], 180, 360, fill=SILVER[2], width=wire)
    d.line([(cx, top + w * 0.5), (cx, base - w * 0.65)], fill=SILVER[2], width=wire)
    d.ellipse([cx + w - wire / 2, top + 5 - wire / 2, cx + w + wire / 2, top + 5 + wire / 2], fill=SILVER[1])
    d.ellipse([cx - wire / 2, base - w * 0.65 - wire / 2, cx + wire / 2, base - w * 0.65 + wire / 2],
              fill=SILVER[2])
    d.line([(cx - w - 2, top + w * 0.5 + 2), (cx - w - 2, base - w - 2)], fill=SILVER[4], width=2)
    d.line([(cx - 2, top + w * 0.5 + 2), (cx - 2, base - w * 0.65 - 2)], fill=SILVER[4], width=2)
    d.line([(cx + w + 2, top + 7), (cx + w + 2, base - w - 2)], fill=SILVER[0], width=2)
    d.line([(cx + 2, top + w * 0.5 + 2), (cx + 2, base - w * 0.65 - 2)], fill=SILVER[0], width=2)


def spray(d, t, amp, dip):
    """droplets kicked up around the clip: jittered, few, and only where the strain is"""
    if amp <= 0.05:
        return
    for i in range(13):
        ph = (i * 0.618034) % 1.0
        life = (t * 2.9 + ph) % 1.0
        jx = 34 * math.sin(i * 3.7 + 1.3)
        x = CLIP_X + jx * (0.5 + ph) + 9 * math.sin(i * 2.1 + t * 12)
        y = SURF + dip - 10 - 74 * life + 58 * life * life
        if life < 0.82:
            c = FOAM if life < 0.40 else SKIN_M
            sz = 4 if life < 0.5 else 3
            d.rectangle([x, y, x + sz, y + sz], fill=c)
            if life < 0.26:
                d.point((x + sz, y - 2), fill=(255, 255, 255))


# ---------------------------------------------------------------- storyboard frames
def boards():
    out = {}
    # 1 - the surface at rest, the clip coming down
    out['b1'] = render(dict(t=0.0, dip=2, lift=2, sag=0.04, antic=0.0, clip_dy=-120))
    # 3 - the soap arrives from the right
    out['b3'] = render(dict(t=0.4, dip=50, lift=10, trem=0.5, sag=0.92,
                            look=(1, 0), soap=(496, SURF - 4, 1.0, 0.0, (-1, 0))))
    # 4 - the soap touches: the right drop faints
    out['b4'] = render(dict(t=0.5, dip=44, lift=10, trem=0.3, sag=0.80,
                            faint=(0, 1), soap=(472, SURF - 6, 0.94, 0.0, (-1, 1))))
    # 5 - the hands let go, the skin tears, the clip starts down
    out['b5'] = render(dict(t=0.6, dip=18, lift=4, trem=0.6, sag=0.25, release=0.55,
                            gap=22, faint=(0, 1), look=(0, 1), clip_dy=44, clip_tilt=-13,
                            soap=(466, SURF - 4, 1.0, 0.0, (-1, 1))))
    # 6 - the clip is gone, bubbles rise, the drops look down
    out['b6'] = render(dict(t=0.7, dip=6, lift=2, sag=0.10, release=1.0, gap=13,
                            look=(0, 1), clip_dy=250, clip_alpha=95, clip_tilt=-20,
                            soap=(488, SURF - 6, 1.0, 0.0, (-1, 1))))
    return out


def save(frame, path, scale=2):
    im = Image.fromarray(frame)
    if scale != 1:
        im = im.resize((W * scale, H * scale), Image.NEAREST)
    im.save(path)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'still'
    if mode == 'boards':
        for k, fr in boards().items():
            save(fr, '/workspace/yt/%s.png' % k, scale=1)
        print('boards ok')
        sys.exit(0)
    if mode == 'anim':
        import os
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 72
        out = sys.argv[3] if len(sys.argv) > 3 else '/tmp/anim'
        os.makedirs(out, exist_ok=True)
        for i in range(n):
            fr = scene(i / (n - 1.0))
            save(fr, '%s/%04d.png' % (out, i), scale=2)
        print('frames', n)
        sys.exit(0)
    if mode == 'still':
        for tv in sys.argv[2:]:
            save(scene(float(tv)), '/tmp/hi_%s.png' % tv.replace('.', '_'))
        print('ok')

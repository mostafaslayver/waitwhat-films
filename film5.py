"""Why can a mosquito stand on water - v2.

The hero is a drawn mosquito: shaded thorax and segmented abdomen, folded wings with
veins, six jointed legs (femur, tibia, tarsus), compound eyes with facets and a glint.
The water is the body of packed cells the user approved, but with real variety in size,
gaps and clumps, and slower drift. The film loops: the last second is the opening frame.
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
import clip_hi as C
import film2 as F

W, H = F.W, F.H
SURF = F.SURF
F.FOCUS = (W / 2.0, 470.0)

INK = (24, 19, 24)
# warm grey-brown body, five stepped tones
BODY = [(30, 24, 28), (58, 46, 48), (92, 74, 70), (130, 106, 94), (176, 150, 128)]
LEG = [(18, 15, 20), (44, 38, 44), (96, 86, 88)]
EYE_D = (86, 20, 34)
EYE_M = (150, 40, 52)
EYE_HI = (255, 240, 236)
WING = (198, 214, 226)
WING_D = (120, 138, 156)

FOOT_X = [-150, -96, -32, 32, 96, 150]
MS = 1.62          # mosquito scale in the wide shot
FLAP_HZ = 9.0      # wingbeat while in the air


def dith(x, y):
    return ((x * 3 + y * 5) % 8) < 4


def leg_path(bx, by, fx, fy, i):
    """femur up and out to a knee, tibia down to the ankle, tarsus to the foot"""
    dx = fx - bx
    knee_x = bx + dx * 0.42
    knee_y = by - (96.0 if i in (0, 1, 4, 5) else 78.0)
    ankle_x = bx + dx * 0.90
    ankle_y = by + (fy - by) * 0.72
    return [(bx, by), (knee_x, knee_y), (ankle_x, ankle_y), (fx, fy)]


def draw_leg(d, pts, k, lift=0.0, dark=False):
    """jointed leg: a thick femur, a thin tibia, a tarsus, a dot at each joint"""
    core = LEG[1] if dark else LEG[2]
    lit = BODY[2] if dark else BODY[3]
    wf = max(2, int((6.2 if not dark else 5.0) * k))
    wt = max(2, int((4.0 if not dark else 3.2) * k))
    for (p0, p1, w) in ((pts[0], pts[1], wf), (pts[1], pts[2], wt), (pts[2], pts[3], max(2, wt - 1))):
        d.line([p0, p1], fill=INK, width=w + 2)
        d.line([p0, p1], fill=core, width=w)
        d.line([(p0[0], p0[1] - 1.3 * k), (p1[0], p1[1] - 1.3 * k)], fill=lit,
               width=max(1, int(1.6 * k)))
    for j, p in enumerate(pts[1:-1], start=1):
        r = 3.8 * k
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=INK)
        d.ellipse([p[0] - r * 0.62, p[1] - r * 0.72, p[0] + r * 0.5, p[1] + r * 0.3], fill=BODY[3])


def draw_wing_flap(d, bx, by, k, a, alpha=80, ln=1.0):
    """a wing caught mid-beat: a narrow blade sweeping up and back from the thorax"""
    x0, y0 = bx + 6 * k, by - 22 * k
    L = 150 * k * ln
    ux, uy = math.cos(a), -math.sin(a)
    nx, ny = -uy, ux
    w0, w1, w2 = 6.5 * k, 9.0 * k, 1.6 * k

    def p(t_, w_):
        return (x0 + ux * L * t_ + nx * w_, y0 + uy * L * t_ + ny * w_)

    poly = [p(0.0, w0), p(0.45, w1), p(1.0, w2), p(1.0, -w2), p(0.45, -w1), p(0.0, -w0)]
    d.polygon(poly, fill=WING + (alpha,), outline=WING_D + (min(255, alpha + 70),))
    d.line([p(0.02, 0.0), p(0.98, 0.0)], fill=WING_D + (alpha,), width=max(1, int(1.3 * k)))
    d.line([p(0.10, w0 * 0.4), p(0.88, w1 * 0.35)], fill=WING_D + (alpha // 2,),
           width=max(1, int(1.0 * k)))


def draw_wing(d, bx, by, k, dy=0.0, tilt=0.0, alpha=60, ln=1.0):
    """a resting wing lying along the abdomen: narrow blade, rounded tip, veins"""
    x0, y0 = bx + 12 * k, by - 4 * k + dy
    x1, y1 = bx + (78 * ln) * k, by - 30 * k + dy + tilt
    x2, y2 = bx + (138 * ln) * k, by - 54 * k + dy + tilt
    d.polygon([(x0, y0 - 2 * k), (x1, y1 - 7 * k), (x2, y2 - 1 * k), (x2, y2 + 3 * k), (x1, y1 + 3 * k),
               (x0, y0 + 3 * k)], fill=WING + (alpha,), outline=WING_D + (200,))
    d.line([(x0, y0 - 2 * k), (x1, y1 - 7 * k), (x2, y2 - 1 * k)], fill=WING_D + (170,),
           width=max(1, int(1.6 * k)))
    d.line([(x0 + 22 * k, y0 - 2 * k), (x1 + 6 * k, y1 - 1 * k), (x2 - 6 * k, y2)], fill=WING_D + (110,),
           width=max(1, int(1.1 * k)))


def mosquito(d, bx, by, surf_at, k=1.0, dimple=1.0, t=0.0, lift=0.0):
    """side view at rest: head, thorax hump, tapering abdomen, folded wings,
    six jointed legs with the knees well above the body."""
    idle = 0.0 if lift > 0 else 1.0
    bob = 1.2 * k * math.sin(t * 1.9) * idle

    def leg(i, fx, far=False):
        base_x = bx + (-10 + (i % 3) * 10) * k
        base_y = by + 14 * k
        knee_x = base_x + (fx - base_x) * (0.50 + 0.06 * (i % 3))
        knee_y = by - (40 + 17 * (i % 3) + 7 * (i // 3)) * k
        ankle_x = base_x + (fx - base_x) * 0.86
        foot_y = surf_at(fx) + 0.6 * k + lift
        ankle_y = by + (foot_y - by) * 0.62
        pts = [(base_x, base_y), (knee_x, knee_y), (ankle_x, ankle_y), (fx, foot_y)]
        draw_leg(d, pts, k * (0.88 if far else 1.0), dark=far)
        if dimple > 0:
            rr = 15 * k * dimple
            cy2 = foot_y + 4.0 * k
            d.ellipse([fx - rr, cy2 - rr * 0.50, fx + rr, cy2 + rr * 0.70], fill=(14, 56, 100, 110))
            d.arc([fx - rr, cy2 - rr * 0.50, fx + rr, cy2 + rr * 0.70], 18, 162,
                  fill=(222, 246, 255, 240), width=max(1, int(1.8 * k)))
            d.arc([fx - rr * 0.9, cy2 - rr * 0.42, fx + rr * 0.9, cy2 + rr * 0.60], 200, 340,
                  fill=(60, 128, 176, 160), width=max(1, int(1.2 * k)))

    for i, fx in enumerate(FOOT_X):
        if i % 2:
            leg(i, bx + fx * k, far=True)
    sx = bx + 20 * k
    sy = surf_at(sx) + 7 * k
    d.ellipse([sx - 92 * k, sy - 12 * k, sx + 92 * k, sy + 12 * k], fill=(10, 40, 74, 60))
    d.ellipse([sx - 54 * k, sy - 8 * k, sx + 54 * k, sy + 8 * k], fill=(8, 32, 60, 55))
    # ---- abdomen
    pts = [(bx + 14 * k, by + 3 * k + bob), (bx + 46 * k, by - 12 * k + bob),
           (bx + 76 * k, by - 28 * k + bob), (bx + 102 * k, by - 44 * k + bob),
           (bx + 122 * k, by - 56 * k + bob)]
    rad = [18, 15, 11, 6, 2]
    for sg in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[sg], pts[sg + 1]
        r0, r1 = rad[sg] * k, rad[sg + 1] * k
        d.polygon([(x0, y0 - r0), (x1, y1 - r1), (x1, y1 + r1), (x0, y0 + r0)], fill=INK)
        d.polygon([(x0, y0 - r0 + 2.2 * k), (x1, y1 - r1 + 2.2 * k),
                   (x1, y1 + r1 - 2.2 * k), (x0, y0 + r0 - 2.2 * k)], fill=BODY[1])
        d.polygon([(x0, y0 - r0 + 3.2 * k), (x1, y1 - r1 + 3.2 * k),
                   (x1, y1 - r1 * 0.15), (x0, y0 - r0 * 0.15)], fill=BODY[2])
        d.polygon([(x0, y0 - r0 + 3.8 * k), (x1, y1 - r1 + 3.8 * k),
                   (x1, y1 - r1 * 0.55), (x0, y0 - r0 * 0.55)], fill=BODY[3])
        d.polygon([(x0, y0 - r0 + 4.4 * k), (x1, y1 - r1 + 4.4 * k),
                   (x1, y1 - r1 * 0.78), (x0, y0 - r0 * 0.78)], fill=BODY[4])
        d.polygon([(x0, y0 + r0 * 0.35), (x1, y1 + r1 * 0.35), (x1, y1 + r1 - 1.2 * k),
                   (x0, y0 + r0 - 1.2 * k)], fill=BODY[0])
        d.line([(x1, y1 - r1 * 0.9), (x1, y1 + r1 * 0.9)], fill=BODY[3], width=max(1, int(1.6 * k)))
    # ---- thorax hump
    tx, ty = bx, by - 4 * k + bob * 0.5
    tw, th = 30 * k, 27 * k
    d.ellipse([tx - tw, ty - th, tx + tw * 0.92, ty + th * 0.86], fill=INK)
    d.ellipse([tx - tw + 2.4 * k, ty - th + 2.4 * k, tx + tw * 0.92 - 2.4 * k, ty + th * 0.86 - 2.4 * k], fill=BODY[1])
    d.ellipse([tx - tw + 6 * k, ty - th + 3.4 * k, tx + tw * 0.92 - 9 * k, ty + th * 0.30], fill=BODY[2])
    d.ellipse([tx - tw + 9 * k, ty - th + 4.2 * k, tx + tw * 0.92 - 15 * k, ty - th + 13 * k], fill=BODY[3])
    d.ellipse([tx - tw + 12 * k, ty - th + 5 * k, tx - tw + 24 * k, ty - th + 10 * k], fill=BODY[4])
    for i in range(6):
        px = tx - 16 * k + i * 9 * k
        d.line([(px, ty - th + 5 * k), (px - 3 * k, ty - th - 3 * k)], fill=INK, width=max(1, int(1.2 * k)))
    # ---- head
    hx, hy = bx - 48 * k, by + 2 * k + bob
    sway = 1.8 * k * math.sin(t * 1.7) * idle
    d.ellipse([hx - 20 * k, hy - 18 * k, hx + 18 * k, hy + 16 * k], fill=INK)
    d.ellipse([hx - 17 * k, hy - 15 * k, hx + 15 * k, hy + 13 * k], fill=BODY[1])
    d.ellipse([hx - 14 * k, hy - 18 * k, hx + 10 * k, hy - 2 * k], fill=BODY[2])
    d.ellipse([hx - 11 * k, hy - 16 * k, hx + 2 * k, hy - 8 * k], fill=BODY[3])
    ex0, ey0 = hx - 2 * k, hy - 5 * k
    d.ellipse([ex0 - 13 * k, ey0 - 12 * k, ex0 + 12 * k, ey0 + 11 * k], fill=(38, 9, 17))
    d.ellipse([ex0 - 11 * k, ey0 - 10 * k, ex0 + 10 * k, ey0 + 9 * k], fill=(76, 18, 30))
    d.ellipse([ex0 - 9 * k, ey0 - 8 * k, ex0 + 8 * k, ey0 + 4 * k], fill=(110, 30, 40))
    for gy in (-6, -1, 4):
        d.arc([ex0 - 11 * k, ey0 + gy * k - 3 * k, ex0 + 10 * k, ey0 + gy * k + 7 * k], 198, 342,
              fill=(60, 14, 24), width=max(1, int(1.1 * k)))
    for gx in (-7, -1, 5):
        d.line([(ex0 + gx * k, ey0 - 10 * k), (ex0 + gx * k, ey0 + 9 * k)], fill=(92, 24, 32),
               width=max(1, int(1.0 * k)))
    d.ellipse([ex0 - 8 * k, ey0 - 10 * k, ex0 - 4 * k, ey0 - 6 * k], fill=EYE_HI)
    # proboscis
    px0, py0 = hx - 12 * k, hy + 10 * k
    d.line([(px0, py0), (px0 - 24 * k, py0 + 52 * k)], fill=INK, width=max(2, int(4.4 * k)))
    d.line([(px0, py0), (px0 - 24 * k, py0 + 52 * k)], fill=LEG[2], width=max(1, int(2.2 * k)))
    d.line([(px0 - 1 * k, py0), (px0 - 25 * k, py0 + 52 * k)], fill=BODY[2], width=max(1, int(1.1 * k)))
    for s2 in (-1, 1):
        d.line([(px0 + s2 * 3 * k, py0 - 2 * k), (px0 - 3 * k + s2 * 5 * k, py0 + 22 * k)], fill=INK,
               width=max(1, int(1.8 * k)))
    # antennae
    for s2 in (-1, 1):
        tipx = hx - 26 * k + sway * s2
        tipy = hy - 42 * k + s2 * 9 * k
        d.line([(hx - 6 * k, hy - 15 * k), (tipx, tipy)], fill=INK, width=max(1, int(1.8 * k)))
        for f in range(3):
            fq = 0.42 + f * 0.2
            bx2 = hx - 6 * k + (tipx - hx + 6 * k) * fq
            by2 = hy - 15 * k + (tipy - hy + 15 * k) * fq
            d.line([(bx2, by2), (bx2 + 6 * k, by2 - 5 * k)], fill=LEG[2], width=max(1, int(1.0 * k)))
    # ---- wings: beating in the air, folded over the abdomen at rest
    if lift < -6 * k:
        for gi in range(3):
            ph = 2.0 * math.pi * FLAP_HZ * t - 0.42 * gi
            a = -0.42 + 0.86 * math.sin(ph)
            draw_wing_flap(d, bx, by, k, a, alpha=86 - 30 * gi, ln=1.0 - 0.05 * gi)
    else:
        draw_wing(d, bx, by, k, dy=-3 * k, tilt=-2 * k, alpha=58, ln=1.02)
        draw_wing(d, bx, by, k, dy=6 * k, tilt=1 * k, alpha=42, ln=0.92)
    # ---- near legs
    for i, fx in enumerate(FOOT_X):
        if not i % 2:
            leg(i, bx + fx * k, far=False)


DROP = C.DROP
STRETCH_X = None


def _grid(curve, k, pull=None):
    """one tidy lattice of molecules: brick rows, near-equal sizes, close packed.
    Only the top rows follow the dip; deeper down the wall is perfectly regular.
    pull = (fx, half_width, compress) squashes the rows right under the foot."""
    px = 26.0 * k
    py = 24.0 * k
    r = 0.47 * px
    flat = float(curve.max())
    att_h = 0.24 * H
    cells = []
    row = 0
    y = flat + py * 0.30
    while y < H + py:
        off = (px * 0.5) if (row % 2) else 0.0
        x = -px + off
        while x < W + px:
            xi = max(0, min(W - 1, int(x)))
            ltop = float(curve[xi])
            d0 = y - flat
            att = math.exp(-d0 / att_h)
            cy = y + (ltop - flat) * att
            if pull is not None:
                fx, hw, cmp_ = pull
                g = math.exp(-((x - fx) / hw) ** 2)
                cy -= cmp_ * g * d0 * math.exp(-d0 / (0.55 * H))
            cy = max(cy, ltop + r + 0.4)
            dep = max(0.0, min(1.0, (cy - ltop) / (520.0 * k)))
            cells.append((x, cy, r * (1.06 - 0.20 * dep), dep))
            x += px
        y += py
        row += 1
    return cells, px, py, r


def water_body(a, s, k, curve, t, pull=None):
    """a regular wall: rows of molecules, close packed, each linked to its neighbours.
    Nothing moves - the wall is fixed."""
    cells, px, py, r = _grid(curve, k, pull)
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    bond = (18, 58, 104, 190)
    # bonds first, so the molecules sit on top of them
    for (x, y, rr, dep) in cells:
        xi = max(0, min(W - 1, int(x)))
        ltop = float(curve[xi])
        if y - rr < ltop + 1.0:
            continue
        for (dx, dy) in ((px, 0.0), (px * 0.5, py), (-px * 0.5, py)):
            nx2, ny2 = x + dx, y + dy
            if nx2 > W + px or ny2 > H + py:
                continue
            if ny2 - rr < float(curve[max(0, min(W - 1, int(nx2)))]) + 1.0 and dy > 0:
                continue
            d.line([(x, y), (nx2, ny2)], fill=bond, width=max(1, int(2.4 * k)))
    for (x, y, rr, dep) in cells:
        band = 3 if dep < 0.10 else (2 if dep < 0.30 else (1 if dep < 0.66 else 0))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=DROP[band])
        d.arc([x - rr, y - rr, x + rr, y + rr], 190, 348, fill=DROP[min(4, band + 1)],
              width=max(1, int(2.0 * k)))
        d.ellipse([x - rr * 0.52, y - rr * 0.66, x - rr * 0.04, y - rr * 0.22],
                  fill=DROP[min(4, band + 2)])
    return C.compose(a, ov)


def curve_mosq(k, feet, level=0.0, t=0.0, land=1.0, ripple=0.0):
    xs = np.arange(W, dtype=np.float32)
    base = float(F.cam(0.0, SURF + level, k)[1])
    y = np.full(W, base, dtype=np.float32)
    if land > 0.001:
        for fx in feet:
            y += 14.0 * k * land * np.exp(-((xs - fx) / (28.0 * k)) ** 2)
        y -= 3.5 * k * land * np.exp(-((xs - W / 2.0) / (150.0 * k)) ** 2)
    if 0.0 < ripple < 1.0:
        amp = 6.0 * k * (1.0 - ripple) ** 1.6 * math.exp(-1.4 * ripple)
        for fx in feet:
            y += amp * np.sin(0.9 * (xs - fx) / k - 9.0 * ripple) * np.exp(-((xs - fx) / (95.0 * k)) ** 2)
    y += 1.4 * np.sin(xs / (47.0 * k) + 1.1)
    return y.astype(np.float32)


DUR = 30.0
FPS = 30
T_DESC0, T_DESC1 = 0.9, 3.4
T_OFF0, T_OFF1 = 22.0, 24.3
T_D1A, T_D1B = 10.0, 11.6
T_D2A, T_D2B = 19.0, 20.6
MACRO_K = 4.2
T_FREEZE = 29.2


def ease(x):
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def zoom_at(t):
    return 1.0


def mosq_state(t):
    st = {'ripple': 0.0}
    if t < T_DESC0:
        st['y'] = -430.0
        st['land'] = 0.0
    elif t < T_DESC1:
        u = seg(t, T_DESC0, T_DESC1)
        st['y'] = -430.0 + 430.0 * (u * u)
        st['land'] = max(0.0, seg(t, T_DESC1 - 0.55, T_DESC1))
    elif t < T_OFF0:
        st['y'] = 1.6 * math.sin((t - T_DESC1) * 1.5)
        st['land'] = 1.0
    else:
        u = seg(t, T_OFF0, T_OFF1)
        st['y'] = -470.0 * (u * u)
        st['land'] = max(0.0, 1.0 - 1.9 * u)
        st['ripple'] = seg(t, T_OFF0, T_OFF0 + 4.0)
    return st


def plate_alpha(t):
    if t < 4.0:
        return 1.0
    if t < 27.4:
        return 0.0
    return min(1.0, seg(t, 27.4, 28.0))


def shot(mode, t):
    global STRETCH_X
    if t >= T_FREEZE:
        t = 0.0
    k_tex = 1.0
    if mode == 'macro':
        k = MACRO_K
        k_tex = 1.0
        # where the chosen foot sits in the wide shot, and where the surface is there
        fxw = W / 2.0 - 16.0 + FOOT_X[1] * MS
        feetw = [W / 2.0 - 16.0 + fx * MS for fx in FOOT_X]
        cw = curve_mosq(1.0, feetw, F.state(4.0)['level'], t, mosq_state(t)['land'], 0.0)
        fyw = float(cw[max(0, min(W - 1, int(fxw)))]) + 0.6 * MS
        F.FOCUS = ((W / 2.0 - k * fxw) / (1.0 - k), (H / 2.0 - k * fyw) / (1.0 - k))
        STRETCH_X = W / 2.0
    else:
        F.FOCUS = (W / 2.0, 470.0)
        k = 1.0
        STRETCH_X = None
    s = F.state(4.0)
    s['clip_alpha'] = 0.0
    ms = mosq_state(t)
    bx, by = F.cam(W / 2.0 - 16.0, SURF - 168.0 + ms['y'], k)
    feet = [bx + fx * k * MS for fx in FOOT_X]
    curve = curve_mosq(k, feet, s['level'], t, ms['land'], ms['ripple'])

    def surf_at(x):
        return float(curve[max(0, min(W - 1, int(x)))])
    a = C.water_frame(curve, t)
    a = water_body(a, s, k_tex, curve, t)
    col = getattr(C, '_LAST_WATER', None)
    if col is not None:
        ys = np.arange(H, dtype=np.float32)[:, None]
        depth = ys - curve[None, :]
        below = depth >= 1.0
        a[below] = (0.62 * a[below].astype(np.float32) + 0.38 * col[below].astype(np.float32)).astype(np.uint8)
        a[(depth >= -1.4) & (depth < 1.7)] = C.FOAM
        a[(depth >= 1.7) & (depth < 3.4)] = C.SKIN_M
    a = F.under_world(a, s, k_tex, curve, t)
    a = F.skin_band(a, s, k_tex, curve)
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    if t > T_DESC0 - 0.4:
        mosquito(d, bx, by, surf_at, k=k * MS, dimple=ms['land'], t=t, lift=ms['y'] * k * MS)
    a = C.compose(a, ov)
    pa = plate_alpha(t)
    if pa > 0.02:
        ov = C.overlay()
        d = ImageDraw.Draw(ov)
        F.plate(d, ["WHY CAN A MOSQUITO", "STAND ON WATER?"], accent=1, cy=118, sc=4)
        if pa < 0.99:
            arr = np.array(ov).astype(np.float32)
            arr[:, :, 3] *= pa
            ov = Image.fromarray(arr.astype(np.uint8))
        a = C.compose(a, ov)
    v = C.VIG[:, :, None]
    return np.clip(a.astype(np.float32) * (1 - v * 0.75), 0, 255).astype(np.uint8)



SEC_S0 = 0.50 * H
SEC_XF = 0.52 * W
SEC_W = 0.24 * W
SEC_DEPTH = 0.145 * H


def sec_curve(t):
    xs = np.arange(W, dtype=np.float32)
    ms = mosq_state(t)
    y = SEC_S0 + SEC_DEPTH * ms['land'] * np.exp(-((xs - SEC_XF) / SEC_W) ** 2)
    y -= 8.0 * ms['land'] * (np.exp(-((xs - (SEC_XF - 0.44 * W)) / (0.20 * W)) ** 2)
                             + np.exp(-((xs - (SEC_XF + 0.44 * W)) / (0.20 * W)) ** 2))
    if 0.0 < ms['ripple'] < 1.0:
        amp = 5.0 * (1.0 - ms['ripple']) * math.exp(-1.4 * ms['ripple'])
        y += amp * np.sin((xs - SEC_XF) / (0.09 * W) - 9.0 * ms['ripple']) * np.exp(-((xs - SEC_XF) / (0.4 * W)) ** 2)
    return y.astype(np.float32)


def section(t):
    """cross-section: a vertical slice through the surface, the foot and the water below"""
    global STRETCH_X
    s = F.state(4.0)
    s['clip_alpha'] = 0.0
    ms = mosq_state(t)
    curve = sec_curve(t)
    fx = SEC_XF
    fy = float(curve[int(fx)])
    STRETCH_X = fx
    ys = np.arange(H, dtype=np.float32)[:, None]
    # sky: dark navy at the top, lighter as it comes down to the surface
    yy = np.arange(H, dtype=np.float32)[:, None, None] / float(H)
    sky = np.zeros((H, W, 3), np.float32)
    sky[:, :, 0] = 12 + 26 * yy[:, :, 0]
    sky[:, :, 1] = 22 + 40 * yy[:, :, 0]
    sky[:, :, 2] = 44 + 58 * yy[:, :, 0]
    a = sky.astype(np.uint8)
    dep = ys - curve[None, :]
    # the body of the water: deep blue under the line
    water = np.zeros((H, W, 3), np.float32)
    water[:, :, 0] = 14 + 10 * np.clip(-dep / 900.0, 0, 1)
    water[:, :, 1] = 44 + 26 * np.clip(-dep / 900.0, 0, 1)
    water[:, :, 2] = 78 + 34 * np.clip(-dep / 900.0, 0, 1)
    below = dep >= 0.0
    a[below] = water[below].astype(np.uint8)
    a = water_body(a, s, 1.45, curve, t, pull=(fx, 0.13 * W, 0.46))
    # the film itself: a thin bright line along the surface, and a darker line just under it
    a[(dep >= -2.0) & (dep < 1.4)] = C.FOAM
    a[(dep >= 1.4) & (dep < 5.0)] = C.SKIN_M
    shade = np.clip(1.0 - (dep - 2.0) / 90.0, 0.0, 1.0) * np.exp(-((np.arange(W)[None, :] - SEC_XF) / (0.30 * W)) ** 2)
    shade = np.where(dep >= 1.0, shade * 0.45, 0.0)[..., None]
    a = np.clip(a.astype(np.float32) * (1.0 - shade), 0, 255).astype(np.uint8)
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    # the surface layer: molecules holding each other in a single sheet, pulled down
    # under the claw, with the links beside the contact stretched taut
    step = 30
    chain = [(x, float(curve[max(0, min(W - 1, x))])) for x in range(-8, W + 20, step)]
    for i in range(len(chain) - 1):
        (ax, ay), (bx2, by2) = chain[i], chain[i + 1]
        mid = 0.5 * (ax + bx2)
        pull = math.exp(-((mid - fx) / (0.15 * W)) ** 2)
        ax2 = ax + (bx2 - ax) * (0.16 + 0.10 * pull)
        bx3 = bx2 - (bx2 - ax) * (0.16 + 0.10 * pull)
        d.line([(ax2, ay - 5 + (by2 - ay) * 0.16), (bx3, by2 - 5 - (by2 - ay) * 0.16)],
               fill=(196, 240, 254, 235), width=max(2, int(4 - 2 * pull)))
    for (cx2, cy2) in chain:
        pull = math.exp(-((cx2 - fx) / (0.15 * W)) ** 2)
        rr = 14.0 * (1.0 - 0.10 * pull)
        d.ellipse([cx2 - rr, cy2 - rr - 4, cx2 + rr, cy2 + rr - 4], fill=DROP[3] + (255,))
        d.arc([cx2 - rr, cy2 - rr - 4, cx2 + rr, cy2 + rr - 4], 188, 350, fill=FOAMC, width=3)
        d.ellipse([cx2 - rr * 0.55, cy2 - rr * 0.70 - 4, cx2 - rr * 0.06, cy2 - rr * 0.26 - 4],
                  fill=DROP[4] + (255,))
        # the links that hold the sheet to the water below, stretched where the claw pulls
        if pull > 0.15:
            d.line([(cx2, cy2 + rr - 4), (cx2, cy2 + rr - 4 + 30 * pull)],
                   fill=(214, 248, 255, int(245 * pull)), width=max(1, int(1 + 2 * pull)))
    d.ellipse([fx - 0.15 * W, fy - 0.010 * H, fx + 0.15 * W, fy + 0.012 * H], fill=(8, 34, 64, 70))
    hip = (fx + 0.15 * W, -0.10 * H)
    knee = (fx + 0.10 * W, 0.17 * H)
    ankle = (fx + 0.040 * W, fy - 0.10 * H)
    draw_leg(d, [hip, knee, ankle, (fx, fy)], 4.1)
    # the tarsus ends in a claw that rests on the sheet, not through it
    d.line([(fx, fy - 2), (fx - 0.030 * W, fy + 0.014 * H)], fill=INK, width=11)
    d.line([(fx - 0.030 * W, fy + 0.014 * H), (fx - 0.046 * W, fy + 0.020 * H)], fill=INK, width=7)
    d.line([(fx - 0.030 * W, fy + 0.014 * H), (fx - 0.026 * W, fy + 0.034 * H)], fill=INK, width=5)
    # the molecules it is pulling up: links stretched between the claw and the water below
    for (ang, ln) in ((-0.62, 66), (-0.30, 84), (0.0, 92), (0.30, 84), (0.62, 66)):
        ex = fx + math.sin(ang) * ln
        ey = fy + 8 + math.cos(ang) * ln
        d.line([(fx - 0.010 * W, fy + 6), (ex, ey)], fill=(206, 244, 255, 205), width=2)
        d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(228, 250, 255, 235))
    a = C.compose(a, ov)
    lit = np.clip(1.0 - (dep + 90.0) / 260.0, 0.0, 1.0)[..., None]
    a = np.clip(a.astype(np.float32) * (0.88 + 0.20 * lit), 0, 255).astype(np.uint8)
    v = C.VIG[:, :, None]
    return np.clip(a.astype(np.float32) * (1 - v * 0.75), 0, 255).astype(np.uint8)


GOLD = (240, 186, 74)
FOAMC = (226, 250, 255, 255)
CAPS = [
    (4.2, 6.4, ["WATER MOLECULES", "HOLD ON TO EACH OTHER"], [(0, 1), (1, 0)], 0.90 * H),
    (6.6, 8.8, ["THAT MAKES A SKIN", "ON THE SURFACE"], [(0, 3), (1, 2)], 0.90 * H),
    (12.0, 14.2, ["ITS FEET PRESS", "THE SKIN DOWN"], [(0, 2), (1, 2)], 0.90 * H),
    (14.4, 16.6, ["THE SKIN STRETCHES", "BUT DOES NOT BREAK"], [(0, 2), (1, 3)], 0.90 * H),
    (16.8, 19.0, ["SO THE WEIGHT", "IS CARRIED"], [(0, 2), (1, 1)], 0.90 * H),
    (21.0, 23.0, ["LIFT OFF AND THE SKIN", "SNAPS BACK"], [(0, 0), (1, 0)], 0.90 * H),
]
CAP_SC = 3


def plate_gold(d, lines, gold, cy):
    sc = CAP_SC
    w = max(F.text_w(l, sc) for l in lines) + 26
    h = len(lines) * (5 * sc + 3) + 12
    x0 = W // 2 - w // 2
    y0 = cy - h // 2
    d.rectangle([x0 + 3, y0 + 4, x0 + w + 3, y0 + h + 4], fill=(0, 0, 0, 150))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=(10, 16, 28, 235))
    d.rectangle([x0, y0, x0 + w, y0 + 2], fill=(58, 96, 138, 255))
    for i, line in enumerate(lines):
        words = line.split(' ')
        total = F.text_w(line, sc)
        cx = W // 2 - total // 2
        gy = y0 + 7 + i * (5 * sc + 3)
        gi = 0
        for wi, wd in enumerate(words):
            col = (238, 244, 250)
            if gi < len(gold) and gold[gi][0] == i and gold[gi][1] == wi:
                col = GOLD
                gi += 1
            F.draw_text(d, cx, gy, wd, sc, col=col)
            cx += F.text_w(wd, sc) + 6 * sc


def caption(a, t):
    for (a0, a1, lines, gold, cy) in CAPS:
        if a0 <= t < a1:
            al = min(1.0, (t - a0) / 0.10, (a1 - t) / 0.10)
            ov = C.overlay()
            d = ImageDraw.Draw(ov)
            plate_gold(d, lines, gold, cy)
            if al < 0.99:
                arr = np.array(ov).astype(np.float32)
                arr[:, :, 3] *= al
                ov = Image.fromarray(arr.astype(np.uint8))
            return C.compose(a, ov)
    return a


def mix(A, B, u):
    return np.clip(A.astype(np.float32) * (1.0 - u) + B.astype(np.float32) * u, 0, 255).astype(np.uint8)


def frame(zoom=1.0, t=0.0):
    if t >= T_FREEZE:
        return shot('wide', 0.0)
    if T_D1A <= t < T_D1B:
        u = ease(seg(t, T_D1A, T_D1B))
        a = mix(shot('wide', T_D1A), section(T_D1A), u)
    elif T_D2A <= t < T_D2B:
        u = ease(seg(t, T_D2A, T_D2B))
        a = mix(section(T_D2A), shot('wide', T_D2A), u)
    elif T_D1B <= t < T_D2A:
        a = section(t)
    else:
        a = shot('wide', t)
    return caption(a, t)


def save(fr, path):
    Image.fromarray(fr).resize((W * 2, H * 2), Image.NEAREST).save(path)


def render_frame(i):
    t = i / float(FPS)
    return frame(zoom_at(t), t)


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'still'
    if mode == 'still':
        for tv in sys.argv[2:]:
            save(frame(zoom_at(float(tv)), float(tv)), '/downloads/mq4_%s.png' % tv.replace('.', '_'))
        print('ok')
    elif mode == 'anim':
        import os
        out = sys.argv[2]
        a0 = int(sys.argv[3]); a1 = int(sys.argv[4])
        os.makedirs(out, exist_ok=True)
        for i in range(a0, min(a1, int(DUR * FPS))):
            Image.fromarray(render_frame(i)).resize((W * 2, H * 2), Image.NEAREST).save('%s/%05d.png' % (out, i))
        print('frames', a0, a1)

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
        foot_y = surf_at(fx) + 2 * k + lift
        ankle_y = by + (foot_y - by) * 0.62
        pts = [(base_x, base_y), (knee_x, knee_y), (ankle_x, ankle_y), (fx, foot_y)]
        draw_leg(d, pts, k * (0.88 if far else 1.0), dark=far)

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
    # ---- wings over the abdomen, translucent
    draw_wing(d, bx, by, k, dy=-3 * k, tilt=-2 * k, alpha=58, ln=1.02)
    draw_wing(d, bx, by, k, dy=6 * k, tilt=1 * k, alpha=42, ln=0.92)
    # ---- near legs
    for i, fx in enumerate(FOOT_X):
        if not i % 2:
            leg(i, bx + fx * k, far=False)
            if dimple > 0:
                rr = 15 * k * dimple
                cy2 = surf_at(bx + fx * k) + 6.0 * k
                d.ellipse([bx + fx * k - rr, cy2 - rr * 0.50, bx + fx * k + rr, cy2 + rr * 0.70],
                          fill=(14, 56, 100, 110))
                d.arc([bx + fx * k - rr, cy2 - rr * 0.50, bx + fx * k + rr, cy2 + rr * 0.70], 18, 162,
                      fill=(222, 246, 255, 240), width=max(1, int(1.8 * k)))


DROP = C.DROP


def water_body(a, s, k, curve, t):
    """packed cells, but varied: big and small mixed, clumps, gaps, slow drift"""
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    top = float(curve[W // 2])
    deep = max(1.0, H - top)
    ph = 2.0 * math.pi * t / DUR
    y = top - 8
    i = 0
    while y < H + 26:
        x = -30.0 + ((i * 41) % 53)
        while x < W + 26:
            h1 = ((i * 73 + int(x) * 29) % 97) / 97.0
            h2 = ((i * 131 + int(x) * 17) % 89) / 89.0
            h3 = ((i * 37 + int(x) * 61) % 101) / 101.0
            dep = max(0.0, min(1.0, (y - top) / deep))
            # clumps: a slow field that makes some patches dense and others sparse
            field = (math.sin(x / 140.0 + 1.7) * math.sin(y / 120.0 - 0.6)
                     + 0.5 * math.sin(x / 57.0 - y / 71.0 + 2.1))
            if h3 < 0.10 + 0.16 * max(0.0, -field):
                x += 12.0
                continue
            big = h1 > 0.72
            r = (5.0 + 8.5 * (h1 ** 1.6)) if big else (4.0 + 4.6 * h2)
            r *= k * (1.20 - 0.46 * dep) * (1.0 + 0.22 * field)
            px = x + 7 * math.sin(ph + h1 * 6.28)
            py = y + 6 * math.sin(ph * 0.5 + h2 * 6.28) + 4.5 * math.sin(h1 * 9.1 + h2 * 3.3)
            band = 3 if dep < 0.16 else (2 if dep < 0.42 else (1 if dep < 0.74 else 0))
            d.ellipse([px - r, py - r * 0.94, px + r, py + r * 0.94], fill=DROP[band])
            d.arc([px - r, py - r * 0.94, px + r, py + r * 0.94], 186, 352, fill=DROP[min(4, band + 1)],
                  width=max(1, int(1.7 * k)))
            d.ellipse([px - r * 0.5, py - r * 0.64, px - r * 0.06, py - r * 0.26], fill=DROP[min(4, band + 2)])
            x += r * (1.62 + 0.55 * h2)
        y += (14.0 + 6.0 * (i % 4) + 3.0 * ((i * 7) % 5)) * k * 1.03
        i += 1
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
T_FREEZE = 29.2


def ease(x):
    return x * x * (3 - 2 * x)


def seg(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def zoom_at(t):
    if t < 11.0:
        return 1.0
    if t < 13.5:
        return 1.0 + 0.18 * ease(seg(t, 11.0, 13.5))
    if t < 20.5:
        return 1.18
    if t < 23.0:
        return 1.18 - 0.18 * ease(seg(t, 20.5, 23.0))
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
    if t < 6.2:
        return 1.0
    if t < 27.4:
        return 0.0
    return min(1.0, seg(t, 27.4, 28.0))


def frame(zoom=1.0, t=0.0):
    if t >= T_FREEZE:
        t = 0.0
        zoom = 1.0
    s = F.state(4.0)
    s['clip_alpha'] = 0.0
    k = zoom
    ms = mosq_state(t)
    bx, by = F.cam(W / 2.0 - 16.0, SURF - 168.0 + ms['y'], k)
    feet = [bx + fx * k * MS for fx in FOOT_X]
    curve = curve_mosq(k, feet, s['level'], t, ms['land'], ms['ripple'])

    def surf_at(x):
        return float(curve[max(0, min(W - 1, int(x)))])
    a = C.water_frame(curve, t)
    a = water_body(a, s, k, curve, t)
    col = getattr(C, '_LAST_WATER', None)
    if col is not None:
        ys = np.arange(H, dtype=np.float32)[:, None]
        depth = ys - curve[None, :]
        below = depth >= 1.0
        a[below] = (0.62 * a[below].astype(np.float32) + 0.38 * col[below].astype(np.float32)).astype(np.uint8)
        a[(depth >= -1.4) & (depth < 1.7)] = C.FOAM
        a[(depth >= 1.7) & (depth < 3.4)] = C.SKIN_M
    a = F.under_world(a, s, k, curve, t)
    a = F.skin_band(a, s, k, curve)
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

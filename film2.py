"""Paperclip film v6 - built on the clip_test_v1 close-up (clip_hi.py).

A row of water drops stands on the surface, arms linked, each holding the next.
A paperclip lies flat on the water across the middle of the row. A soap drop
arrives, melts the moment it touches, the skin lets go, the water level drops,
the drops scatter and the clip sinks. Then the camera pulls back and it starts again.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw
import clip_hi as C

W, H = C.W, C.H
SURF = 430.0
FPS = 30
DUR = 31.0
if not hasattr(C, 'AIRCACHE'):
    C.AIRCACHE = C.build_air()
_GEOM = C.drop_geom
def _geom2(cx, cy, r, sx, sy, point=1.12):
    return _GEOM(cx, cy, r, sx, sy, point=point)
C.drop_geom = _geom2

# ---------------------------------------------------------------- text
FONT = {
 'A':(".###.","#...#","#####","#...#","#...#"),'B':("####.","#...#","####.","#...#","####."),
 'C':(".####","#....","#....","#....",".####"),'D':("####.","#...#","#...#","#...#","####."),
 'E':("#####","#....","####.","#....","#####"),'F':("#####","#....","####.","#....","#...."),
 'G':(".####","#....","#..##","#...#",".###."),'H':("#...#","#...#","#####","#...#","#...#"),
 'I':("#####","..#..","..#..","..#..","#####"),'J':("....#","....#","....#","#...#",".###."),
 'K':("#...#","#..#.","###..","#..#.","#...#"),'L':("#....","#....","#....","#....","#####"),
 'M':("#...#","##.##","#.#.#","#...#","#...#"),'N':("#...#","##..#","#.#.#","#..##","#...#"),
 'O':(".###.","#...#","#...#","#...#",".###."),'P':("####.","#...#","####.","#....","#...."),
 'Q':(".###.","#...#","#.#.#",".###.","....#"),'R':("####.","#...#","####.","#..#.","#...#"),
 'S':(".####","#....",".###.","....#","####."),'T':("#####","..#..","..#..","..#..","..#.."),
 'U':("#...#","#...#","#...#","#...#",".###."),'V':("#...#","#...#","#...#",".#.#.","..#.."),
 'W':("#...#","#...#","#.#.#","##.##","#...#"),'X':("#...#",".#.#.","..#..",".#.#.","#...#"),
 'Y':("#...#",".#.#.","..#..","..#..","..#.."),'Z':("#####","...#.","..#..",".#...","#####"),
 '?':(".###.","#...#","..##.",".....","..#.."),'.':(".....",".....",".....",".....","..#.."),
 ',':(".....",".....",".....","..#..","..#.."),' ':( ".....",".....",".....",".....","....."),
}
def text_w(t, sc):
    return (len(t) * 6 - 1) * sc
def draw_text(d, x, y, t, sc, col=(238, 244, 250)):
    cx = x
    for ch in t.upper():
        g = FONT.get(ch, FONT[' '])
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '#':
                    d.rectangle([cx + c * sc, y + r * sc, cx + c * sc + sc - 1, y + r * sc + sc - 1], fill=col)
        cx += 6 * sc
def plate(d, lines, accent=0, cy=52, sc=3):
    w = max(text_w(l, sc) for l in lines) + 26
    h = len(lines) * (5 * sc + 3) + 12
    x0 = W // 2 - w // 2; y0 = cy - h // 2
    d.rectangle([x0 + 3, y0 + 4, x0 + w + 3, y0 + h + 4], fill=(0, 0, 0, 150))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=(10, 16, 28, 235))
    d.rectangle([x0, y0, x0 + w, y0 + 2], fill=(58, 96, 138, 255))
    for i, l in enumerate(lines):
        draw_text(d, W // 2 - text_w(l, sc) // 2, y0 + 7 + i * (5 * sc + 3), l, sc)
    yy = y0 + 7 + accent * (5 * sc + 3) + 5 * sc + 2
    tw = text_w(lines[accent], sc)
    d.rectangle([W // 2 - tw // 2, yy, W // 2 + tw // 2, yy + 2], fill=(240, 186, 74))

# ---------------------------------------------------------------- row of drops
NR = 9
ROW_R = 34.0
ROW_X = [26 + i * (W - 52) / (NR - 1.0) for i in range(NR)]
ROW_SC = [0.80, 1.10, 0.86, 1.00, 0.74, 1.06, 0.82, 0.96, 0.78]
ROW_DY = [10, -3, 16, 0, 22, 4, 14, -2, 12]
CLIP_X = W / 2.0
FOCUS = (W / 2.0, 640.0)

def zoom_at(t):
    def seg(a, b):
        return min(1.0, max(0.0, (t - a) / (b - a)))
    def ease(x):
        return x * x * (3 - 2 * x)
    if t < 9.0:
        return 1.0
    if t < 12.0:
        return 1.0 + 0.46 * ease(seg(9.0, 12.0))
    if t < 25.0:
        return 1.46
    if t < 27.6:
        return 1.46 - 0.46 * ease(seg(25.0, 27.6))
    return 1.0

def cam(x, y, k):
    return FOCUS[0] + (x - FOCUS[0]) * k, FOCUS[1] + (y - FOCUS[1]) * k

def state(t):
    """everything the frame needs, in world units, before the camera"""
    def seg(a, b):
        return min(1.0, max(0.0, (t - a) / (b - a)))
    def ease(x):
        return x * x * (3 - 2 * x)
    s = {}
    # the clip drops in and lands at 2.6
    REST = SURF - 46
    if t < 2.6:
        u = seg(0.0, 2.6)
        s['clip_y'] = REST - 300 + 300 * (u * u)
        s['clip_tilt'] = 0.0
    elif t < 18.6:
        s['clip_y'] = REST + 2.2 * math.sin((t - 2.6) * 1.9)
        s['clip_tilt'] = 0.6 * math.sin((t - 2.6) * 1.3)
    else:
        # sinks
        u = seg(18.6, 21.6)
        s['clip_y'] = REST + 270 * (u * u) + 2 * math.sin(t * 1.9)
        s['clip_tilt'] = -6 * u
    s['clip_alpha'] = 1.0 if t < 21.2 else max(0.0, 1.0 - seg(21.2, 23.2))
    # the water level drops when the skin goes
    s['level'] = 16.0 * ease(seg(18.2, 19.4))
    # how much the row is being squeezed / bowed
    s['bow'] = (1.0 - seg(18.2, 19.4)) * (0.25 + 0.75 * ease(seg(3.0, 8.0)))
    s['stretch'] = ease(seg(17.9, 18.9))          # row spreads to the full frame
    s['scatter'] = seg(18.9, 21.8)
    s['hands'] = 1.0 - seg(18.6, 19.2)
    # soap
    if 14.4 <= t < 16.9:
        u = seg(14.4, 16.9)
        s['soap'] = (620 - (620 - (CLIP_X + 108)) * ease(u), SURF - 30 - 6 * math.sin(u * 3.0), 1.0, 0.0)
    elif 16.9 <= t < 17.6:
        s['soap'] = (CLIP_X + 112, SURF - 24, 1.0, 0.0)
    elif 17.6 <= t < 18.9:
        u = seg(17.6, 18.9)                        # it melts on contact
        s['soap'] = (CLIP_X + 112, SURF - 24 + 10 * u, 1.0 - 0.94 * u, 0.0)
        s['melt'] = u
    else:
        s['melt'] = 1.0 if t >= 18.9 else 0.0
    s['melt'] = s.get('melt', 0.0)
    s.setdefault('soap', (CLIP_X + 104, SURF - 24, 0.0, 0.0))
    # the loop closes: the row is back and a fresh clip comes down
    if t >= 27.6:
        s['scatter'] = 0.0
        s['stretch'] = 0.0
        s['level'] = 0.0
        s['hands'] = 1.0
        s['bow'] = 0.30
        u = seg(27.6, 29.9)
        s['clip_y'] = SURF - 46 - 300 + 300 * (u * u)
        s['clip_tilt'] = 0.0
        s['clip_alpha'] = 1.0
    return s

def curve_at(s, k):
    """the waterline, in screen space at zoom k"""
    xs = np.arange(W, dtype=np.float32)
    wx = (xs - FOCUS[0]) / k + FOCUS[0]
    y = np.full(W, SURF + s['level'], dtype=np.float32)
    # each drop lifts the surface a little where it stands
    for i, x0 in enumerate(ROW_X):
        y -= (2.5 + 4.0 * s['bow']) * np.exp(-((wx - x0) / (ROW_R * 0.9)) ** 2)
    y += (10.0 + 30.0 * s['bow']) * np.exp(-((wx - CLIP_X) / 120.0) ** 2)
    y += 1.6 * np.sin(wx / 47.0 + 1.1) + 0.9 * np.sin(wx / 23.0 - 0.4)
    return (FOCUS[1] + (y - FOCUS[1]) * k).astype(np.float32)

SOAPH = [(96, 96, 44), (150, 156, 72), (196, 204, 110), (226, 234, 156), (248, 252, 214)]
def draw_soap_drop(d, cx, cy, r):
    """a bead of soap: glossy, its own colour, one eye and a wicked grin"""
    ink = (40, 40, 18)
    # the dent it makes in the water
    d.ellipse([cx - r * 1.5, cy + r * 0.55, cx + r * 1.5, cy + r * 1.35], fill=(16, 66, 108, 130))
    # body: a fat drop, flat side down
    d.ellipse([cx - r, cy - r * 1.15, cx + r, cy + r * 0.95], fill=ink)
    d.ellipse([cx - r + 2, cy - r * 1.15 + 2, cx + r - 2, cy + r * 0.95 - 2], fill=SOAPH[2])
    d.ellipse([cx - r * 0.84, cy - r * 0.98, cx + r * 0.30, cy + r * 0.30], fill=SOAPH[3])
    d.ellipse([cx - r * 0.62, cy - r * 0.82, cx + r * 0.02, cy - r * 0.10], fill=SOAPH[4])
    d.chord([cx - r * 0.86, cy + r * 0.18, cx + r * 0.86, cy + r * 0.94], 15, 165, fill=SOAPH[1])
    # specular
    d.ellipse([cx - r * 0.58, cy - r * 0.86, cx - r * 0.10, cy - r * 0.52], fill=(255, 255, 250))
    d.ellipse([cx + r * 0.20, cy - r * 0.72, cx + r * 0.42, cy - r * 0.58], fill=(240, 248, 226))
    # the iris and the eye
    ex, ey = cx + r * 0.30, cy - r * 0.30
    d.ellipse([ex - r * 0.34, ey - r * 0.30, ex + r * 0.34, ey + r * 0.30], fill=(250, 250, 240))
    d.ellipse([ex - r * 0.20, ey - r * 0.20, ex + r * 0.20, ey + r * 0.20], fill=(52, 66, 40))
    d.ellipse([ex - r * 0.10, ey - r * 0.10, ex + r * 0.08, ey + r * 0.08], fill=(12, 18, 10))
    d.point((int(ex - r * 0.12), int(ey - r * 0.10)), fill=(255, 255, 255))
    # brow and a smirk
    d.line([(ex - r * 0.40, ey - r * 0.48), (ex + r * 0.34, ey - r * 0.30)], fill=ink, width=max(2, int(r * 0.14)))
    d.line([(cx - r * 0.30, cy + r * 0.30), (cx + r * 0.36, cy + r * 0.16)], fill=ink, width=max(2, int(r * 0.11)))
    d.line([(cx + r * 0.36, cy + r * 0.16), (cx + r * 0.46, cy + r * 0.02)], fill=ink, width=max(2, int(r * 0.09)))

def draw_clip(d, cx, cy, alpha=1.0):
    """a gem clip lying flat on the water, seen from just above the surface"""
    w, h = 150, 39
    wire = 14
    def rline(pts, col, wd):
        d.line(pts, fill=col, width=wd, joint='curve')
        for p in (pts[0], pts[-1]):
            d.ellipse([p[0] - wd / 2.0, p[1] - wd / 2.0, p[0] + wd / 2.0, p[1] + wd / 2.0], fill=col)
    def arc(ax, ay, r, a0, a1, step=12):
        n = max(2, int(abs(a1 - a0) / step) + 1)
        return [(ax + math.cos(math.radians(a0 + (a1 - a0) * i / n)) * r,
                 ay + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * r) for i in range(n + 1)]
    # shadow on the water
    d.ellipse([cx - w - 16, cy + 4, cx + w + 16, cy + 34], fill=(12, 58, 104, 130))
    x0, x1 = cx - w, cx + w
    y0, y1 = cy - h, cy + h
    ro = h
    outer = ([(x0 + ro, y0), (x1 - ro, y0)] + arc(x1 - ro, cy, ro, -90, 90)[1:]
             + [(x1 - ro, y1), (x0 + ro, y1)] + arc(x0 + ro, cy, ro, 90, 270)[1:])
    ins = 13
    ix0, ix1 = x0 + 26, x1 - 20
    iy0, iy1 = y0 + ins, y1 - ins
    ri = (iy1 - iy0) / 2.0
    inner = ([(ix0, iy0)] + arc(ix1 - ri, cy, ri, -90, 90)[1:] + [(ix0, iy1)])
    for pts in (outer, inner):
        rline(pts, C.SILVER[0], wire + 4)
        rline(pts, C.SILVER[2], wire)
        rline([(x, y - 2.5) for x, y in pts], C.SILVER[3], 4)
        rline([(x, y - 4) for x, y in pts], C.SILVER[4], 2)
        rline([(x, y + 3) for x, y in pts], C.SILVER[1], 3)
    # the two free ends of the wire, so it reads as one bent wire
    d.ellipse([ix0 - 5, iy0 - 5, ix0 + 5, iy0 + 5], fill=C.SILVER[1])
    d.ellipse([ix0 - 5, iy1 - 5, ix0 + 5, iy1 + 5], fill=C.SILVER[1])
    d.ellipse([ix0 - 3, iy1 - 3, ix0 + 3, iy1 + 3], fill=C.SILVER[3])

def draw_row(a, s, k, t):
    """the drops, their linked arms and their faces"""
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    pos = []
    for i, x0 in enumerate(ROW_X):
        spread = 1.0 + 0.55 * s['stretch']
        rr0 = ROW_R * ROW_SC[i]
        wx = CLIP_X + (x0 - CLIP_X) * spread
        wy = SURF + s['level'] + rr0 * 1.12 + ROW_DY[i]
        wy += 3.2 * math.sin(t * 1.35 + i * 1.7)
        wx += 2.4 * math.sin(t * 0.85 + i * 2.3)
        if s['scatter'] > 0:
            side = -1 if x0 < CLIP_X else 1
            u = s['scatter']
            wx += side * (18 + 8 * (i % 3)) * u
            wy += (150 + 26 * (i % 4)) * u * u
        sx, sy = cam(wx, wy, k)
        r = rr0 * k * (1.0 - 0.55 * s['scatter'])
        if r < 3:
            continue
        pos.append((sx, sy, r, i))
    # arms: each drop holds the next
    if s['hands'] > 0.02:
        pass
    a = C.compose(a, ov)

    for sx, sy, r, i in pos:
        if sx < -2 * r or sx > W + 2 * r or sy - 3.5 * r > H or sy + r < 0:
            continue
        C.draw_drop(a, sx, sy, r, 1.10, 0.90)

    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    C.R = ROW_R * k
    for sx, sy, r, i in pos:
        if sx < -2 * r or sx > W + 2 * r or sy - 3.5 * r > H or sy + r < 0:
            continue
        look = (-1 if sx < W / 2 else 1, 0)
        if s['scatter'] > 0.2:
            look = (0, 1)
        C.R = r
        C.face(d, dict(i=i, cx=sx, cy=sy - r * 0.34, sx=1.0, sy=1.0),
               sag=s['bow'], trem=0.0, antic=0.0, slip=0.0, faint=0, look=look)
    C.R = 92
    a = C.compose(a, ov)
    # the grip: each drop holds the next, drawn on top so the hands read
    if s['hands'] > 0.02 and len(pos) > 1:
        ov2 = C.overlay()
        d2 = ImageDraw.Draw(ov2)
        for i in range(len(pos) - 1):
            x0, y0, r0, _ = pos[i]
            x1, y1, r1, _ = pos[i + 1]
            rr = min(r0, r1)
            hy = (y0 + y1) / 2.0 - rr * 1.58
            mx = (x0 + x1) / 2.0
            C.limb(d2, (x0 + rr * 0.56, hy + rr * 0.18), (mx, hy),
                       13 * k, 10 * k, C.DROP[2], C.DROP[0], curve=-rr * 0.16)
            C.limb(d2, (x1 - rr * 0.56, hy + rr * 0.18), (mx, hy),
                       13 * k, 10 * k, C.DROP[2], C.DROP[0], curve=rr * 0.16)
            d2.ellipse([mx - rr * 0.21, hy - rr * 0.14, mx + rr * 0.21, hy + rr * 0.25], fill=(20, 54, 88))
            d2.ellipse([mx - rr * 0.18, hy - rr * 0.12, mx + rr * 0.18, hy + rr * 0.22], fill=C.DROP[2])
            d2.ellipse([mx - rr * 0.14, hy - rr * 0.08, mx + rr * 0.10, hy + rr * 0.08], fill=C.DROP[3])
        a = C.compose(a, ov2)
    return a

def under_world(a, s, k, curve, t):
    """what is inside the water: a shaft of light from the surface, drifting motes,
    and a dim far row so the frame has depth"""
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    cx = float(curve[W // 2])
    # the shaft: brightest at the surface, spreading down and out
    for i in range(26):
        f = i / 25.0
        yy = cx + 10 + f * (H - cx)
        wd = (60 + 150 * f) * k
        al = int(30 * (1 - f) ** 1.6)
        if al < 2:
            continue
        d.line([(W / 2 - wd, yy), (W / 2 + wd, yy)], fill=(150, 214, 240, al), width=max(1, int(3 * k)))
    # the far row: smaller, dimmer, behind everything
    for i in range(5):
        fx = 60 + i * 108 + 6 * math.sin(t * 0.7 + i)
        fy = cx + 120 + 18 * math.sin(t * 0.9 + i * 1.7)
        r = (14 + (i % 3) * 4) * k
        px, py = cam(fx, fy, k)
        d.ellipse([px - r, py - r * 1.2, px + r, py + r], fill=(26, 78, 124, 120))
        d.ellipse([px - r * 0.5, py - r * 0.7, px + r * 0.2, py - r * 0.1], fill=(52, 116, 164, 110))
    # drifting motes
    for i in range(22):
        ph = (i * 0.618034) % 1.0
        u = ((t * 0.06) + ph) % 1.0
        mx = 20 + ((i * 97) % (W - 40)) + 8 * math.sin(t * 1.1 + i)
        my = H - u * (H - cx - 20)
        rr = (1 + (i % 3)) * k
        al = int(90 + 110 * abs(math.sin(t * 0.8 + i * 2.1)))
        px, py = cam(mx, my, k)
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(186, 232, 246, al))
    # the body of the water: slow mottled cells, the way the inside of the blood film reads
    for i in range(0):
        hx = (i * 137 + 41) % (W + 120) - 60
        hy = cx + 30 + ((i * 211 + 17) % max(1, int(H - cx - 20)))
        rr = (16 + (i * 7) % 34) * k
        wob = 5 * math.sin(t * 0.5 + i)
        px, py = cam(hx + wob, hy, k)
        shade = (34, 104, 156) if i % 3 else (28, 88, 138)
        d.ellipse([px - rr, py - rr * 0.55, px + rr, py + rr * 0.55], fill=shade + (46,))
        d.arc([px - rr, py - rr * 0.55, px + rr, py + rr * 0.55], 190, 350, fill=(70, 150, 196, 60),
              width=max(1, int(1.4 * k)))
    return C.compose(a, ov)

def skin_band(a, s, k, curve):
    """the taut film stretched along the row: the thing the clip is actually resting on"""
    if s['hands'] <= 0.02:
        return a
    xa = int(cam(ROW_X[0] + ROW_R * 0.5, 0, k)[0])
    xb = int(cam(ROW_X[-1] - ROW_R * 0.5, 0, k)[0])
    xa = max(0, xa); xb = min(W - 1, xb)
    if xb - xa < 14:
        return a
    ov = C.overlay()
    d = ImageDraw.Draw(ov)
    mid = (xa + xb) / 2.0
    half = (xb - xa) / 2.0
    bow = (3.0 + 17.0 * s['bow']) * k
    def yt(x):
        u = (x - mid) / half
        return float(curve[x]) + bow * (1 - u * u) ** 1.2
    def th(x):
        u = (x - mid) / half
        return (5.0 + 11.0 * (1 - u * u) ** 0.8) * k
    top = [(x, yt(x)) for x in range(xa, xb + 1)]
    bot = [(x, yt(x) + th(x)) for x in range(xa, xb + 1)]
    d.polygon(top + bot[::-1], fill=C.SKIN_D + (255,))
    d.polygon(top + [(x, y + 0.55 * (b[1] - y)) for (x, y), b in zip(top, bot)][::-1], fill=C.SKIN_M + (255,))
    d.polygon(top + [(x, y + 0.22 * (b[1] - y)) for (x, y), b in zip(top, bot)][::-1], fill=C.SKIN_HI + (255,))
    # the light on a stretched film: a thin broken glint, not a continuous tube
    for i in range(0, len(top) - 1, 3):
        x, y = top[i]
        if (i // 3) % 3 == 0:
            d.line([(x, y), (top[min(i + 1, len(top) - 1)][0], top[min(i + 1, len(top) - 1)][1])],
                   fill=(214, 244, 252, 190), width=max(1, int(k)))
    # the shadow it throws just under the lip
    d.line([(x, y + 0.42 * th(x)) for x, y in top], fill=(26, 96, 150, 150), width=max(1, int(1.6 * k)))
    return C.compose(a, ov)

def frame_at(t):
    s = state(t)
    k = zoom_at(t)
    curve = curve_at(s, k)
    a = C.water_frame(curve, t)
    a = draw_row(a, s, k, t)
    # everything under the surface sinks into the water, and the waterline stays crisp
    col = getattr(C, '_LAST_WATER', None)
    if col is not None:
        ys = np.arange(H, dtype=np.float32)[:, None]
        depth = ys - curve[None, :]
        below = depth >= 1.0
        a[below] = (0.62 * a[below].astype(np.float32) + 0.38 * col[below].astype(np.float32)).astype(np.uint8)
        a[(depth >= -1.4) & (depth < 1.7)] = C.FOAM
        a[(depth >= 1.7) & (depth < 3.4)] = C.SKIN_M
    a = under_world(a, s, k, curve, t)
    a = skin_band(a, s, k, curve)
    # the paperclip, in front of the row, lying on the water
    if s['clip_alpha'] > 0.02:
        ov = C.overlay()
        d = ImageDraw.Draw(ov)
        cx, cy = cam(CLIP_X, s['clip_y'], k)
        draw_clip(d, cx, cy)
        a = C.blit_under(a, ov, curve, k=0.60, alpha=s['clip_alpha'])
    # the soap: a character, then it melts into the surface
    if 'soap' in s and t < 17.6:
        sx, sy, sq, tilt = s['soap']
        if sq > 0.06:
            ov = C.overlay()
            d = ImageDraw.Draw(ov)
            px, py = cam(sx, sy, k)
            draw_soap_drop(d, px, py, 30 * k * max(0.2, sq))
            a = C.blit_under(a, ov, curve, k=0.52)
    if 17.6 <= t < 19.6:
        u = min(1.0, max(0.0, (t - 17.6) / 2.0))
        px, py = cam(CLIP_X + 104, SURF - 4, k)
        ov = C.overlay()
        d = ImageDraw.Draw(ov)
        al = int(255 * (1.0 - u) ** 1.4)
        w = (66 + 120 * u) * k
        h = max(2.0, (26.0 * (1.0 - u) ** 1.8 + 3.0) * k)
        if al > 6:
            d.ellipse([px - w, py - h, px + w, py + h], fill=SOAPH[1] + (al,))
            d.ellipse([px - w * 0.86, py - h * 0.55, px + w * 0.86, py + h * 0.25],
                      fill=SOAPH[2] + (al,))
            d.ellipse([px - w * 0.62, py - h * 0.42, px + w * 0.30, py + h * 0.05],
                      fill=SOAPH[3] + (al,))
            # spatter thrown off as it goes
            for j in range(7):
                ang = -2.6 + j * 0.75
                sp = (18 + 46 * u) * k
                sx2 = px + math.cos(ang) * sp * (1.0 + 0.3 * (j % 3))
                sy2 = py + math.sin(ang) * sp * 0.45 - 26 * u * k * (j % 3) / 2.0
                rr2 = max(1.5, (5 - 4 * u) * k)
                d.ellipse([sx2 - rr2, sy2 - rr2, sx2 + rr2, sy2 + rr2],
                          fill=SOAPH[3] + (int(al * 0.9),))
            # the face goes down with it
            if al > 40 and u < 0.6:
                ey = py - h * 0.08 + 14 * u * k
                for s2 in (-1, 1):
                    ex = px + s2 * w * 0.26
                    d.ellipse([ex - w * 0.085, ey - h * 0.34, ex + w * 0.085, ey + h * 0.30],
                              fill=(252, 250, 240, al))
                    d.ellipse([ex - w * 0.042, ey - h * 0.16, ex + w * 0.042, ey + h * 0.18],
                              fill=(44, 34, 28, al))
        # foam ring running out across the surface
        for j, f in enumerate((1.0, 0.62)):
            rr = (30 + 190 * u) * k * f
            yy = py
            d.ellipse([px - rr, yy - rr * 0.26, px + rr, yy + rr * 0.26],
                      outline=C.FOAM + (int(210 * (1 - u) ** 0.8),), width=max(1, int(2 * k)))
        a = C.compose(a, ov)
    # bubbles while it goes down
    if 19.0 < t < 25.0:
        ov = C.overlay()
        d = ImageDraw.Draw(ov)
        for i in range(11):
            ph = (i * 0.37) % 1.0
            u = ((t - 19.0) * 0.55 + ph) % 1.0
            bx = CLIP_X + 40 * math.sin(i * 2.3 + t) * (0.4 + ph)
            by = SURF + s['level'] + 250 * (1 - u)
            rr = (2 + (i % 3)) * k
            px, py = cam(bx, by, k)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], outline=(176, 226, 244, 210), width=max(1, int(k)))
        a = C.compose(a, ov)
    # captions
    cap = None
    if t < 5.2:
        cap = (["WHY DOES A", "PAPERCLIP FLOAT?"], 1)
    elif t < 8.4:
        cap = (["THE SURFACE IS", "A SKIN"], 1)
    elif t < 12.4:
        cap = (["THE DROPS HOLD", "EACH OTHER"], 1)
    elif t < 17.0:
        cap = (["A SOAP DROP", "ARRIVES"], 1)
    elif t < 19.9:
        cap = (["THE SKIN", "BREAKS"], 1)
    elif t < 23.4:
        cap = (["NO SKIN.", "IT SINKS."], 1)
    elif t >= 28.4:
        cap = (["AND", "AGAIN."], 1)
    if cap:
        ov = C.overlay()
        d = ImageDraw.Draw(ov)
        plate(d, cap[0], accent=cap[1])
        a = C.compose(a, ov)
    v = C.VIG[:, :, None]
    a = np.clip(a.astype(np.float32) * (1 - v * 0.75), 0, 255).astype(np.uint8)
    return a

def save(fr, path, scale=2):
    im = Image.fromarray(fr)
    if scale != 1:
        im = im.resize((W * scale, H * scale), Image.NEAREST)
    im.save(path)

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'still'
    if mode == 'still':
        for tv in sys.argv[2:]:
            save(frame_at(float(tv)), '/downloads/f6_%s.png' % tv.replace('.', '_'))
        print('ok')
    elif mode == 'anim':
        out = sys.argv[2] if len(sys.argv) > 2 else '/tmp/f6f'
        os.makedirs(out, exist_ok=True)
        n = int(DUR * FPS)
        a0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
        a1 = int(sys.argv[4]) if len(sys.argv) > 4 else n
        for i in range(a0, min(a1, n)):
            save(frame_at(i / float(FPS)), '%s/%05d.png' % (out, i))
        print('frames', a0, a1)

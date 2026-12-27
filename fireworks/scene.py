"""The festival scene: sky, mountains, far shore, lake, railing, stalls and crowd.

Art canvas 540x1200; the camera window is 540x960 and slides down for the finale.
Static layers are built once; crowd/stalls are cached sprites; the lake gets a
mirrored, wobbling reflection of everything drawn in the sky.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import pal as P

MW, MH = P.MW, P.MH

# ------------------------------------------------------------------ geometry
Y_HORIZON = 520.0      # far shore waterline
Y_WATER_NEAR = 664.0   # near water edge
Y_RAIL = 796.0         # railing line
Y_BANK = 676.0         # bank starts
Y_GROUND = 1200.0

# ------------------------------------------------------------------ palettes
SKIN = [(238, 206, 176), (214, 176, 144), (182, 140, 108), (150, 110, 82)]
HAIR = [(24, 20, 26), (36, 26, 30), (52, 38, 36)]
YUKATA = [
    (44, 56, 104), (74, 46, 96), (34, 84, 92), (128, 52, 76),
    (150, 112, 48), (62, 86, 56), (54, 56, 84), (186, 172, 148),
    (98, 38, 46), (40, 66, 96), (118, 78, 122), (30, 50, 70),
]
OBI = [(214, 196, 158), (176, 62, 62), (78, 106, 158), (216, 158, 74), (132, 142, 106)]


def lerp(a, b, u):
    return a + (b - a) * u


# ------------------------------------------------------------------ static background
def _ridge(rng, y0, y1, n=9, rough=0.45):
    xs = np.arange(MW, dtype=np.float32)
    pts = np.linspace(0, MW, n)
    ys = np.array([rng.uniform(y0, y1) for _ in pts], np.float32)
    out = np.interp(xs, pts, ys)
    for f, a in ((0.021, 9 * rough), (0.047, 4 * rough), (0.11, 1.6 * rough)):
        out += a * np.sin(xs * f + rng.uniform(0, 6.28))
    return out


def build_static():
    rng = random.Random(7)
    sky = P.vertical([
        (0.00, (7, 9, 24)),
        (0.30, (12, 15, 38)),
        (0.58, (20, 23, 52)),
        (0.80, (30, 30, 64)),
        (0.92, (44, 38, 72)),
        (1.00, (60, 46, 78)),
    ], h=int(Y_HORIZON) + 4)
    img = np.zeros((MH, MW, 3), np.float32)
    img[:sky.shape[0]] = sky

    # ---- stars
    for _ in range(240):
        x = rng.randrange(0, MW)
        y = int(abs(rng.gauss(0, 1)) * 120 + rng.randrange(0, 40))
        if y > Y_HORIZON - 70:
            continue
        b = rng.uniform(0.16, 0.85) * (1.0 - 0.8 * y / Y_HORIZON)
        c = (206, 214, 250) if rng.random() < 0.78 else (255, 226, 190)
        img[y, x] = np.clip(img[y, x] + np.array(c, np.float32) * b, 0, 255)

    # ---- a thin warm haze just above the water
    yy = np.arange(img.shape[0], dtype=np.float32)[:, None]
    haze = np.exp(-((yy - (Y_HORIZON - 26)) / 44.0) ** 2)
    img += haze[:, :, None] * np.array([26, 16, 18], np.float32)

    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base, 'RGBA')

    # ---- mountains
    layers = [
        ((44, 44, 78), 298, 346, 0.35, 0.55),
        ((28, 28, 56), 328, 376, 0.5, 0.8),
        ((16, 18, 38), 366, 402, 0.9, 1.0),
    ]
    for i, (col, y0, y1, rough, dark) in enumerate(layers):
        line = _ridge(rng, y0, y1, n=6 + i * 2, rough=rough)
        poly = [(x, float(line[x])) for x in range(MW)]
        poly += [(MW, Y_HORIZON + 2), (0, Y_HORIZON + 2)]
        d.polygon(poly, fill=col + (255,))
        for x in range(MW):
            yyy = int(line[x])
            if 0 <= yyy < base.size[1]:
                d.point((x, yyy), fill=(col[0] + 22, col[1] + 20, col[2] + 26, 255))

    # ---- torii gate on the far shore, left of centre
    tx, ty = 74, int(Y_HORIZON) - 2
    red = (146, 44, 44, 255)
    red_d = (96, 28, 30, 255)
    # two pillars, slightly leaning in
    d.polygon([(tx - 15, ty), (tx - 11, ty), (tx - 10, ty - 42), (tx - 14, ty - 42)], fill=red)
    d.polygon([(tx + 11, ty), (tx + 15, ty), (tx + 14, ty - 42), (tx + 10, ty - 42)], fill=red)
    # top lintel (kasagi) with an upward curve
    d.polygon([(tx - 22, ty - 44), (tx + 22, ty - 44), (tx + 20, ty - 40), (tx - 20, ty - 40)], fill=red)
    d.polygon([(tx - 26, ty - 47), (tx + 26, ty - 47), (tx + 22, ty - 43), (tx - 22, ty - 43)], fill=red_d)
    # second beam (nuki)
    d.rectangle([tx - 17, ty - 33, tx + 17, ty - 30], fill=red)
    # a warm light under the gate
    d.rectangle([tx - 2, ty - 30, tx + 2, ty - 26], fill=(255, 206, 150, 235))

    # ---- far shore
    d.rectangle([0, Y_HORIZON - 8, MW, Y_HORIZON + 3], fill=(11, 12, 26, 255))
    for _ in range(90):
        x = rng.randrange(0, MW)
        y = Y_HORIZON - rng.randrange(1, 7)
        c = rng.choice([(255, 208, 136), (255, 182, 112), (252, 238, 196)])
        d.point((x, int(y)), fill=c + (rng.randrange(70, 210),))
    for x in range(4, MW, 11):
        y = Y_HORIZON - 6 - int(2.0 * math.sin(x * 0.05))
        d.rectangle([x, y, x + 1, y + 1], fill=(255, 198, 124, 170))

    img = np.array(base).astype(np.float32)

    # ---- lake
    y0 = int(Y_HORIZON) + 3
    ys = np.arange(y0, int(Y_WATER_NEAR), dtype=np.float32)
    u = np.clip((ys - Y_HORIZON) / (Y_WATER_NEAR - Y_HORIZON), 0, 1)
    water = np.zeros((len(ys), MW, 3), np.float32)
    for c in range(3):
        water[:, :, c] = np.interp(u, [0, 0.1, 0.45, 1.0],
                                   [(56, 52, 84)[c], (34, 34, 62)[c],
                                    (19, 20, 42)[c], (11, 12, 26)[c]])[:, None]
    water += np.exp(-u / 0.10)[:, None, None] * np.array([34, 22, 22], np.float32)
    img[y0:y0 + len(ys)] = water

    # ---- bank
    yb = np.arange(int(Y_BANK), MH, dtype=np.float32)
    ub = np.clip((yb - Y_BANK) / (MH - Y_BANK), 0, 1)
    bank = np.zeros((len(yb), MW, 3), np.float32)
    for c in range(3):
        bank[:, :, c] = np.interp(ub, [0, 0.2, 0.6, 1.0],
                                  [(40, 30, 34)[c], (30, 23, 27)[c],
                                   (22, 17, 21)[c], (15, 12, 16)[c]])[:, None]
    img[int(Y_BANK):int(Y_BANK) + len(yb)] = bank

    # ---- railing: dark posts and two rails along the water edge
    rail = Image.new('RGBA', (MW, MH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rail)
    top = Y_RAIL - 26
    rd.rectangle([0, top, MW, top + 3], fill=(30, 22, 24, 255))
    rd.rectangle([0, top + 12, MW, top + 15], fill=(26, 19, 21, 255))
    for x in range(-6, MW + 12, 46):
        rd.rectangle([x, top - 6, x + 5, Y_RAIL + 12], fill=(24, 18, 20, 255))
        rd.rectangle([x, top - 6, x + 1, Y_RAIL + 12], fill=(52, 38, 34, 255))
    img = _over_np(img, np.array(rail))

    return img.astype(np.float32)


def _over_np(base, rgba):
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    return base * (1 - a) + rgba[:, :, :3].astype(np.float32) * a


# ------------------------------------------------------------------ crowd
def _px(img, x, y, col):
    if 0 <= x < img.size[0] and 0 <= y < img.size[1]:
        img.putpixel((int(x), int(y)), col)


def figure(rng, h, arms='idle', skin=None, cloth=None, pattern=None, obi=None,
           hair=None, fan=False, child=False, dark=0.0):
    """One person, feet at the bottom of the sprite. Night look: dark body,
    warm rim on the right, bright obi and one or two accents."""
    h = int(round(h))
    w = int(h * 0.66)
    pad = int(h * 0.12)
    W, H = max(9, w), int(h + pad)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    skin = skin or rng.choice(SKIN)
    cloth = cloth or rng.choice(YUKATA)
    obi = obi or rng.choice(OBI)
    hair = hair or rng.choice(HAIR)
    outline = (11, 9, 15, 255)
    if dark:
        cloth = tuple(int(c * (1 - dark) + 16 * dark) for c in cloth)
        skin = tuple(int(c * (1 - dark) + 30 * dark) for c in skin)

    cx = W // 2
    feet = H - 1
    head_h = max(5, int(h * 0.17))
    head_w = max(4, head_h - 1)
    head_cy = feet - h + head_h // 2 + 1
    body_top = head_cy + head_h // 2
    body_bot = int(feet - max(1, h * 0.04))
    shoulder_w = max(2, int(w * 0.40))
    hem_w = max(3, int(w * 0.50))

    # body
    body = [(cx - shoulder_w, body_top), (cx + shoulder_w, body_top),
            (cx + hem_w, body_bot), (cx - hem_w, body_bot)]
    d.polygon(body, fill=cloth + (255,))
    # a single accent band low on the yukata
    pat = pattern or rng.choice(['plain', 'plain', 'stripe', 'arc', 'dot'])
    hi = tuple(min(255, int(c * 1.35 + 12)) for c in cloth)
    if pat == 'stripe':
        for x in range(cx - hem_w + 1, cx + hem_w, 3):
            for y in range(body_top + 3, body_bot):
                f = (y - body_top) / max(1, body_bot - body_top)
                xx = int(cx + (x - cx) * (0.85 + 0.25 * f))
                if abs(xx - cx) < hem_w - 1:
                    _px(img, xx, y, hi + (200,))
    elif pat == 'dot':
        for y in range(body_top + 4, body_bot - 1, 4):
            for x in range(cx - hem_w + 1, cx + hem_w, 4):
                _px(img, x + (2 if (y // 4) % 2 else 0), y, hi + (190,))
    elif pat == 'arc':
        for y in range(body_top + 4, body_bot - 1, 4):
            for x in range(cx - hem_w + 1, cx + hem_w, 4):
                _px(img, x, y, hi + (170,))
                _px(img, x + 1, y - 1, hi + (170,))

    # obi
    ob_y0 = int(body_top + h * 0.30)
    ob_y1 = ob_y0 + max(2, int(h * 0.07))
    f0 = (ob_y0 - body_top) / max(1, body_bot - body_top)
    f1 = (ob_y1 - body_top) / max(1, body_bot - body_top)
    d.polygon([(cx - lerp(shoulder_w, hem_w, f0), ob_y0), (cx + lerp(shoulder_w, hem_w, f0), ob_y0),
               (cx + lerp(shoulder_w, hem_w, f1), ob_y1), (cx - lerp(shoulder_w, hem_w, f1), ob_y1)],
              fill=obi + (255,))

    # outline the body
    d.line([(cx - shoulder_w, body_top), (cx - hem_w, body_bot)], fill=outline, width=1)
    d.line([(cx + shoulder_w, body_top), (cx + hem_w, body_bot)], fill=outline, width=1)
    d.line([(cx - shoulder_w, body_top), (cx + shoulder_w, body_top)], fill=outline, width=1)
    d.line([(cx - hem_w, body_bot), (cx + hem_w, body_bot)], fill=outline, width=1)

    # arms
    aw = max(1, int(h * 0.07))
    up_arms = arms in ('up', 'one')
    for s in (-1, 1):
        if up_arms and (arms == 'up' or s > 0):
            x0 = cx + s * (shoulder_w - 1)
            x1 = cx + s * (shoulder_w + int(h * 0.06))
            y1 = body_top - int(h * 0.22)
            d.line([(x0, body_top + 1), (x1, y1)], fill=outline, width=aw + 1)
            d.line([(x0, body_top + 1), (x1, y1)], fill=cloth + (255,), width=aw)
            d.ellipse([x1 - 1, y1 - 1, x1 + 1, y1 + 1], fill=skin + (255,))
            if fan and s > 0:
                d.polygon([(x1, y1 - 1), (x1 + 4, y1 - 7), (x1 + 8, y1 - 1), (x1 + 4, y1 + 1)],
                          fill=(246, 226, 198, 255), outline=(186, 140, 110, 255))
        else:
            x0 = cx + s * (shoulder_w - 1)
            d.line([(x0, body_top + 1), (x0 + s, body_top + int(h * 0.30))],
                   fill=outline, width=aw + 1)
            d.line([(x0, body_top + 1), (x0 + s, body_top + int(h * 0.30))],
                   fill=cloth + (255,), width=aw)

    # head
    d.ellipse([cx - head_w // 2 - 1, head_cy - head_h // 2 - 1,
               cx + head_w // 2 + 1, head_cy + head_h // 2 + 1], fill=outline)
    d.ellipse([cx - head_w // 2, head_cy - head_h // 2, cx + head_w // 2, head_cy + head_h // 2],
              fill=skin + (255,))
    d.chord([cx - head_w // 2, head_cy - head_h // 2, cx + head_w // 2, head_cy + head_h // 2],
            182, 358, fill=hair + (255,))
    if not child and rng.random() < 0.55:
        bx = cx + rng.choice([-1, 1]) * max(1, head_w // 2)
        d.ellipse([bx - 2, head_cy - head_h // 2 - 2, bx + 2, head_cy - head_h // 2 + 2],
                  fill=hair + (255,))

    a = np.array(img)
    rgb = a[:, :, :3].copy()
    al = a[:, :, 3].copy()
    # warm rim on the right edge and on the top of the head
    rim = np.zeros_like(al)
    rim[:, :-1] = np.where((al[:, :-1] > 0) & (al[:, 1:] == 0), 150, 0)
    rim[1:, :] = np.maximum(rim[1:, :], np.where((al[1:, :] > 0) & (al[:-1, :] == 0), 90, 0))
    return rgb, al, rim


class Crowd:
    def __init__(self, seed=11):
        rng = random.Random(seed)
        self.figs = []
        rows = [
            dict(feet=792, h=(38, 45), n=26, x0=-12, x1=MW + 12, tone=0.55),
            dict(feet=898, h=(54, 64), n=18, x0=-18, x1=MW + 18, tone=0.8),
            dict(feet=1032, h=(74, 88), n=11, x0=-26, x1=MW + 26, tone=1.0),
            dict(feet=1216, h=(112, 138), n=5, x0=-60, x1=MW + 60, tone=0.25),
        ]
        for ri, row in enumerate(rows):
            n = row['n']
            for i in range(n):
                u = (i + 0.5) / n
                x = lerp(row['x0'], row['x1'], u) + rng.uniform(-10, 10)
                h = rng.uniform(*row['h'])
                sprites = {}
                for pose in ('idle', 'up', 'one'):
                    sprites[pose] = figure(rng, h, arms=pose, child=(h < 42),
                                           fan=(rng.random() < 0.3),
                                           dark=0.0 if row['tone'] > 0.9 else 0.35)
                self.figs.append(dict(
                    x=x, feet=row['feet'] + rng.uniform(-4, 4), h=h,
                    sprites=sprites, tone=row['tone'], phase=rng.uniform(0, 6.28),
                    bob=rng.uniform(0.8, 2.0), row=ri,
                ))
        self.figs.sort(key=lambda f: f['feet'])

    def draw(self, img, t, cheer):
        for f in self.figs:
            ph = f['phase']
            bob = f['bob'] * math.sin(t * 1.6 + ph)
            up = 0.0
            for bt in cheer:
                dt = t - bt
                if -0.04 <= dt < 1.2:
                    up = max(up, math.sin(math.pi * min(1.0, dt / 1.2)) ** 0.6)
            hop = -3.2 * up * (f['h'] / 60.0)
            pose = 'idle'
            if up > 0.4:
                pose = 'up' if (f['phase'] % 1.0) < 0.72 else 'one'
            rgb, al, rim = f['sprites'][pose]
            if f['tone'] < 0.5:
                rgb = (rgb.astype(np.float32) * f['tone']).astype(np.uint8)
            x = f['x'] - rgb.shape[1] // 2
            y = f['feet'] - rgb.shape[0] + 1 + bob + hop
            P.over(img, rgb, al, x, y)
            # rim light (warm lantern light from the sides, firework light from above)
            ra = (rim.astype(np.float32) * (0.55 if f['tone'] < 0.6 else 0.85))
            ra = ra.astype(np.uint8)
            if ra.max() > 0:
                P.over(img, np.full_like(rgb, (255, 176, 116)), ra, x, y)


# ------------------------------------------------------------------ stalls
def build_stalls(seed=5):
    rng = random.Random(seed)
    layers = []
    for side in (-1, 1):
        W, H = 210, 190
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        base_y = H - 6
        # counter
        d.rectangle([14, base_y - 40, W - 14, base_y], fill=(34, 24, 26, 255))
        d.rectangle([14, base_y - 40, W - 14, base_y - 35], fill=(88, 56, 40, 255))
        # posts
        for x in (18, W - 26):
            d.rectangle([x, base_y - 88, x + 6, base_y], fill=(40, 28, 30, 255))
            d.rectangle([x, base_y - 88, x + 1, base_y], fill=(72, 50, 42, 255))
        # awning
        for i, x in enumerate(range(6, W - 8, 15)):
            col = (150, 44, 48) if i % 2 == 0 else (208, 196, 182)
            d.polygon([(x, base_y - 92), (x + 15, base_y - 92),
                       (x + 11, base_y - 70), (x + 4, base_y - 70)], fill=col + (255,))
        d.rectangle([4, base_y - 96, W - 4, base_y - 90], fill=(44, 30, 30, 255))
        d.rectangle([4, base_y - 96, W - 4, base_y - 94], fill=(96, 62, 48, 255))
        # paper lanterns hanging under the awning
        for x in range(18, W - 18, 26):
            d.rectangle([x + 2, base_y - 90, x + 3, base_y - 82], fill=(24, 18, 20, 255))
            d.ellipse([x - 4, base_y - 82, x + 9, base_y - 66], fill=(255, 190, 108, 255))
            d.ellipse([x - 2, base_y - 80, x + 7, base_y - 69], fill=(255, 230, 170, 255))
        # goods
        for x in range(22, W - 24, 10):
            d.ellipse([x, base_y - 46, x + 7, base_y - 38],
                      fill=rng.choice([(196, 138, 62), (172, 78, 62), (214, 184, 116)]) + (255,))
        a = np.array(img)
        layers.append((a[:, :, :3].copy(), a[:, :, 3].copy()))
    return layers


# ------------------------------------------------------------------ small props
def lantern_sprite(r=6, warm=(255, 198, 118)):
    W = 2 * r + 3
    H = 2 * r + 4
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([W // 2 - 1, 0, W // 2, 1], fill=(30, 22, 24, 255))
    d.ellipse([1, 2, W - 2, H - 2], fill=warm + (255,))
    d.ellipse([3, 4, W - 4, H - 5], fill=(255, 232, 176, 255))
    d.rectangle([W // 2 - 2, H - 3, W // 2 + 1, H - 1], fill=(40, 28, 26, 255))
    a = np.array(img)
    return a[:, :, :3].copy(), a[:, :, 3].copy()


def water_lines(img, t):
    """sparse horizontal ripple highlights on the lake"""
    ys = np.arange(int(Y_HORIZON) + 4, int(Y_WATER_NEAR) - 2)
    for i, y in enumerate(ys):
        if i % 2:
            continue
        u = (y - Y_HORIZON) / (Y_WATER_NEAR - Y_HORIZON)
        xs = np.arange(MW)
        seg = (np.sin(xs * (0.03 + 0.05 * u) + t * (0.7 + 1.3 * u) + i * 0.7) > 0.72)
        if not seg.any():
            continue
        b = (1.0 - 0.5 * u) * 0.55
        col = np.array([54, 60, 92], np.float32) * b
        img[y, seg] = np.clip(img[y, seg] + col, 0, 255)

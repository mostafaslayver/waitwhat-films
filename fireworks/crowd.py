"""The crowd: night silhouettes with warm rim light, seen from just above them."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import pal as P
import scene as S

MW, MH = P.MW, P.MH

SKIN = [(236, 202, 170), (212, 172, 138), (180, 138, 106), (150, 110, 82)]
HAIR = [(22, 18, 24), (34, 24, 28), (48, 34, 32)]
YUKATA = [
    (56, 70, 122), (92, 56, 112), (40, 96, 104), (148, 58, 84),
    (176, 132, 52), (70, 100, 62), (64, 64, 96), (206, 190, 166),
    (118, 42, 52), (44, 76, 112), (132, 88, 138), (34, 56, 84),
]
OBI = [(226, 206, 168), (198, 70, 70), (86, 116, 176), (232, 168, 80), (146, 156, 112)]
RIM = (255, 176, 112)


def figure(rng, h, arms='idle', fan=False, child=False, dark=0.52):
    h = int(round(h))
    W = max(11, int(h * 0.62) + 3)
    H = int(h + int(h * 0.10) + 3)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cloth0 = rng.choice(YUKATA)
    cloth = tuple(int(c * dark) for c in cloth0)
    lit = tuple(int(min(255, c * (dark + 0.42))) for c in cloth0)
    obi = tuple(int(c * 0.92) for c in rng.choice(OBI))
    skin = tuple(int(c * 0.72) for c in rng.choice(SKIN))
    hair = rng.choice(HAIR)
    ink = (9, 7, 13, 255)

    cx = W // 2
    feet = H - 1
    head_h = max(6, int(h * 0.155))
    head_w = max(5, int(head_h * 0.88))
    head_cy = feet - h + head_h // 2 + 1
    sh_y = head_cy + head_h // 2 + max(1, int(h * 0.012))
    hem_y = feet - max(1, int(h * 0.015))
    sh_w = max(2, int(h * 0.150))
    hem_w = max(3, int(h * 0.230))
    mid_y = int(sh_y + (hem_y - sh_y) * 0.58)
    mid_w = int(sh_w + (hem_w - sh_w) * 0.58)

    body = [(cx - sh_w, sh_y), (cx + sh_w, sh_y), (cx + mid_w, mid_y),
            (cx + hem_w, hem_y), (cx - hem_w, hem_y), (cx - mid_w, mid_y)]
    d.polygon(body, fill=cloth + (255,))
    # collar
    d.line([(cx - sh_w + 1, sh_y + 1), (cx, sh_y + max(2, int(h * 0.11)))], fill=lit + (255,))
    d.line([(cx + sh_w - 1, sh_y + 1), (cx, sh_y + max(2, int(h * 0.11)))], fill=lit + (255,))
    # obi
    ob_y0 = int(sh_y + (hem_y - sh_y) * 0.40)
    ob_h = max(2, int(h * 0.055))
    f0 = (ob_y0 - sh_y) / max(1, hem_y - sh_y)
    f1 = (ob_y0 + ob_h - sh_y) / max(1, hem_y - sh_y)
    w0 = int(sh_w + (hem_w - sh_w) * f0)
    w1 = int(sh_w + (hem_w - sh_w) * f1)
    d.polygon([(cx - w0, ob_y0), (cx + w0, ob_y0), (cx + w1, ob_y0 + ob_h), (cx - w1, ob_y0 + ob_h)],
              fill=obi + (255,))
    # outline
    d.line(body + [body[0]], fill=ink, width=1)

    # arms
    aw = max(1, int(h * 0.048))
    sleeve = max(2, int(h * 0.075))
    up_arms = arms in ('up', 'one', 'phone')
    for s in (-1, 1):
        if up_arms and (arms == 'up' or s > 0):
            x0, y0 = cx + s * (sh_w - 1), sh_y + 1
            x1 = cx + s * (sh_w + int(h * 0.07))
            y1 = sh_y - int(h * 0.24)
            # sleeve flap
            d.polygon([(x0, y0), (x0 + s * sleeve, y0 + int(h * 0.15)),
                       (x0 + s * 1, y0 + int(h * 0.17))], fill=cloth + (255,))
            d.line([(x0, y0), (x1, y1)], fill=ink, width=aw + 2)
            d.line([(x0, y0), (x1, y1)], fill=cloth + (255,), width=aw)
            d.ellipse([x1 - 1, y1 - 1, x1 + 1, y1 + 1], fill=skin + (255,))
            if arms == 'phone' and s > 0:
                pw = max(2, int(h * 0.05))
                d.rectangle([x1 - pw, y1 - pw - 2, x1 + pw, y1 - 1], fill=(210, 226, 246, 255))
                d.rectangle([x1 - pw + 1, y1 - pw - 1, x1 + pw - 1, y1 - 2], fill=(246, 250, 255, 255))
            if fan and s > 0 and arms != 'phone':
                d.polygon([(x1, y1 - 1), (x1 + max(3, int(h * 0.06)), y1 - max(4, int(h * 0.09))),
                           (x1 + max(5, int(h * 0.10)), y1 - 1), (x1 + 3, y1 + 2)],
                          fill=(250, 230, 202, 255), outline=(190, 146, 116, 255))
        elif arms == 'clap':
            x0, y0 = cx + s * (sh_w - 1), sh_y + 1
            x1 = cx + s * max(1, int(h * 0.05))
            y1 = sh_y + int(h * 0.20)
            d.line([(x0, y0), (x1, y1)], fill=ink, width=aw + 2)
            d.line([(x0, y0), (x1, y1)], fill=cloth + (255,), width=aw)
            d.ellipse([x1 - 1, y1 - 1, x1 + 1, y1 + 1], fill=skin + (255,))
        else:
            x0, y0 = cx + s * (sh_w - 1), sh_y + 1
            x1 = x0 + s * max(1, int(h * 0.02))
            y1 = y0 + int(h * 0.30)
            d.polygon([(x0, y0), (x0 + s * sleeve, y0 + int(h * 0.18)),
                       (x0 + s * 1, y0 + int(h * 0.19))], fill=cloth + (255,))
            d.line([(x0, y0), (x1, y1)], fill=ink, width=aw + 2)
            d.line([(x0, y0), (x1, y1)], fill=cloth + (255,), width=aw)

    # feet: geta sandals just under the hem
    for s in (-1, 1):
        fx = cx + s * max(1, int(hem_w * 0.45))
        d.rectangle([fx - 1, feet - max(1, int(h * 0.015)), fx + 1, feet], fill=(18, 14, 18, 255))

    # head
    d.ellipse([cx - head_w // 2 - 1, head_cy - head_h // 2 - 1,
               cx + head_w // 2 + 1, head_cy + head_h // 2 + 1], fill=ink)
    d.ellipse([cx - head_w // 2, head_cy - head_h // 2, cx + head_w // 2, head_cy + head_h // 2],
              fill=skin + (255,))
    # hair: cap + bun or short
    d.chord([cx - head_w // 2, head_cy - head_h // 2, cx + head_w // 2, head_cy + head_h // 2],
            184, 356, fill=hair + (255,))
    if child or rng.random() < 0.45:
        bx = cx + rng.choice([-1, 1]) * max(1, head_w // 2)
        by = head_cy - head_h // 2 + max(0, head_h // 3)
        d.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=hair + (255,))
    else:
        d.chord([cx - head_w // 2, head_cy - head_h // 2, cx + head_w // 2, head_cy + head_h // 2],
                200, 340, fill=hair + (255,))

    a = np.array(img)
    rgb = a[:, :, :3].copy()
    al = a[:, :, 3].copy()
    # rim: right edge and top edges only, so it reads as lantern light
    rim = np.zeros_like(al)
    rim[:, :-1] = np.where((al[:, :-1] > 0) & (al[:, 1:] == 0), 190, rim[:, :-1])
    rim[1:, :] = np.maximum(rim[1:, :], np.where((al[1:, :] > 0) & (al[:-1, :] == 0), 105, 0))
    rim[:, 1:] = np.where((al[:, 1:] > 0) & (al[:, :-1] == 0), 0, rim[:, 1:])
    return rgb, al, rim


class Crowd:
    """Four staggered rows, seen from slightly above."""

    ROWS = [
        dict(feet=880, h=(44, 52), n=15, tone=0.40),
        dict(feet=952, h=(56, 66), n=13, tone=0.48),
        dict(feet=1044, h=(72, 86), n=11, tone=0.56),
        dict(feet=1150, h=(92, 112), n=8, tone=0.64),
    ]

    def __init__(self, seed=11):
        rng = random.Random(seed)
        self.figs = []
        for ri, row in enumerate(self.ROWS):
            n = row['n']
            for i in range(n):
                u = (i + 0.5) / n
                # break the grid: uneven gaps, clusters and holes
                x = -34 + (MW + 68) * u + rng.uniform(-26, 26)
                if rng.random() < 0.12:
                    x += rng.choice([-1, 1]) * rng.uniform(18, 34)
                h = rng.uniform(*row['h'])
                sprites = {}
                rest = rng.choice(['idle', 'idle', 'one', 'clap', 'phone'])
                for pose in ('idle', 'up', 'one', 'clap', 'phone'):
                    sprites[pose] = figure(rng, h, arms=pose, child=(h < 50),
                                           fan=(rng.random() < 0.3),
                                           dark=row['tone'])
                kid = None
                if ri in (2, 3) and rng.random() < 0.22:
                    kid = figure(rng, h * 0.52, arms=rng.choice(['idle', 'up']),
                                 child=True, dark=max(0.25, row['tone'] - 0.1))
                self.figs.append(dict(
                    x=x, feet=row['feet'] + rng.uniform(-3, 3), h=h,
                    sprites=sprites, tone=row['tone'], phase=rng.uniform(0, 6.28),
                    bob=rng.uniform(0.7, 1.6), row=ri, rest=rest, kid=kid,
                    delay=rng.uniform(0.0, 0.45),
                ))
        self.figs.sort(key=lambda f: f['feet'])

    def draw(self, img, t, cheer, rows=None):
        for f in self.figs:
            if rows is not None and f['row'] not in rows:
                continue
            ph = f['phase']
            bob = f['bob'] * math.sin(t * 1.6 + ph)
            up = 0.0
            for bt in cheer:
                dt = t - bt - f['delay']
                if -0.04 <= dt < 1.3:
                    u = min(1.0, max(0.0, dt / 1.3))
                    up = max(up, math.sin(math.pi * u) ** 0.55)
            hop = -3.6 * up * (f['h'] / 90.0)
            pose = f['rest']
            if up > 0.35:
                pose = 'up' if (f['phase'] % 1.0) < 0.6 else 'one'
            rgb, al, rim = f['sprites'][pose]
            x = f['x'] - rgb.shape[1] // 2
            y = f['feet'] - rgb.shape[0] + 1 + bob + hop
            P.over(img, rgb, al, x, y)
            ra = (rim.astype(np.float32) * 0.8).astype(np.uint8)
            if ra.max() > 0:
                P.over(img, np.full(rgb.shape, RIM, np.uint8), ra, x, y)
            if f['kid'] is not None:
                krgb, kal, krim = f['kid']
                kx = x + rgb.shape[1] // 2 - krgb.shape[1] // 2
                ky = y - krgb.shape[0] + max(2, int(f['h'] * 0.10))
                P.over(img, krgb, kal, kx, ky)
                kra = (krim.astype(np.float32) * 0.8).astype(np.uint8)
                if kra.max() > 0:
                    P.over(img, np.full(krgb.shape, RIM, np.uint8), kra, kx, ky)

"""Festival props: yatai stalls, paper lanterns and the strings of lanterns."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

import pal as P


def build_stalls(seed=5):
    """A yatai stall: dark timber frame, striped awning, lanterns, warm counter."""
    rng = random.Random(seed)
    layers = []
    for side in (-1, 1):
        W, H = 196, 240
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        base_y = H - 8
        top_y = 96
        d.rectangle([16, top_y + 10, W - 16, base_y], fill=(30, 20, 22, 255))
        for i in range(12):
            f = i / 11.0
            c = (int(126 - 66 * f), int(78 - 36 * f), int(46 - 22 * f))
            d.rectangle([20 + i, top_y + 14 + i, W - 20 - i, base_y - 4], fill=c + (255,))
        for x in (14, W - 22):
            d.rectangle([x, top_y - 6, x + 8, base_y], fill=(34, 24, 24, 255))
            d.rectangle([x, top_y - 6, x + 2, base_y], fill=(78, 54, 44, 255))
        d.rectangle([14, base_y - 46, W - 14, base_y], fill=(40, 27, 26, 255))
        d.rectangle([14, base_y - 46, W - 14, base_y - 41], fill=(112, 72, 48, 255))
        d.rectangle([14, base_y - 12, W - 14, base_y], fill=(26, 18, 18, 255))
        for i, x in enumerate(range(2, W - 2, 14)):
            col = (128, 38, 42) if i % 2 == 0 else (196, 182, 166)
            d.polygon([(x, top_y - 22), (x + 14, top_y - 22),
                       (x + 12, top_y + 4), (x + 2, top_y + 4)], fill=col + (255,))
        d.rectangle([0, top_y - 28, W, top_y - 20], fill=(30, 21, 21, 255))
        d.rectangle([0, top_y - 28, W, top_y - 26], fill=(84, 56, 44, 255))
        for x in range(16, W - 14, 24):
            d.rectangle([x + 3, top_y + 4, x + 4, top_y + 12], fill=(22, 16, 18, 255))
            d.ellipse([x - 4, top_y + 10, x + 10, top_y + 28], fill=(255, 186, 104, 255))
            d.ellipse([x - 2, top_y + 12, x + 8, top_y + 25], fill=(255, 226, 164, 255))
        for x in range(24, W - 28, 12):
            d.ellipse([x, base_y - 56, x + 8, base_y - 48],
                      fill=rng.choice([(204, 144, 64), (176, 82, 64), (222, 190, 120)]) + (255,))
            d.rectangle([x + 1, base_y - 50, x + 7, base_y - 46], fill=(120, 70, 44, 255))
        a = np.array(img)
        layers.append((a[:, :, :3].copy(), a[:, :, 3].copy()))
    return layers


def lantern_sprite(r=3, warm=(255, 196, 112)):
    W = 2 * r + 3
    H = 2 * r + 5
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([W // 2, 0, W // 2, 1], fill=(28, 20, 22, 255))
    d.ellipse([1, 2, W - 2, H - 2], fill=warm + (255,))
    d.ellipse([2, 3, W - 3, H - 4], fill=(255, 236, 190, 255))
    d.rectangle([W // 2 - 1, H - 3, W // 2 + 1, H - 1], fill=(36, 26, 24, 255))
    a = np.array(img)
    return a[:, :, :3].copy(), a[:, :, 3].copy()


STRINGS = [
    dict(y=700, x0=-30, x1=250, n=8, sag=10),
    dict(y=716, x0=290, x1=570, n=8, sag=10),
    dict(y=760, x0=-20, x1=570, n=14, sag=16),
    dict(y=812, x0=60, x1=480, n=11, sag=18),
]


def draw_strings(img, light, lantern, t, wt):
    """cords with hanging paper lanterns across the festival"""
    for si, s in enumerate(STRINGS):
        n = s['n']
        xs = np.linspace(s['x0'], s['x1'], n)
        sway = math.sin(wt * 2 + si)
        # the cord
        pts = []
        for i in range(160):
            u = i / 159.0
            x = s['x0'] + (s['x1'] - s['x0']) * u
            y = s['y'] + s['sag'] * math.sin(math.pi * u)
            pts.append((x, y))
        for i in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[i], pts[i + 1]
            _cord(img, ax, ay, bx, by, (30, 22, 24))
        for i, x in enumerate(xs):
            u = (x - s['x0']) / max(1.0, (s['x1'] - s['x0']))
            y = s['y'] + s['sag'] * math.sin(math.pi * u) + 1.6 * sway * math.sin(i * 0.8 + wt)
            P.over(img, *lantern, x - lantern[0].shape[1] // 2, y)
            P.add_light(light, x, y + 3, (255, 188, 108), 0.75, rad=7)


def _cord(img, x0, y0, x1, y1, col):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        u = i / max(1, n)
        x = int(round(x0 + (x1 - x0) * u))
        y = int(round(y0 + (y1 - y0) * u))
        if 0 <= y < img.shape[0] and 0 <= x < img.shape[1]:
            img[y, x] = col

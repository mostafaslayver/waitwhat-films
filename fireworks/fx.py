"""The fireworks: shells, bursts, sparks, smoke, shock rings and the pattern finale.

Everything is a pure function of time so that any slice of frames can be rendered
independently (locally or across GitHub Actions jobs).
"""
import math
import random

import numpy as np

from PIL import Image, ImageDraw

import pal as P
import scene as S

MW, MH = P.MW, P.MH

# colour families: (core, mid, dim)
RED = ((255, 214, 190), (255, 92, 68), (150, 30, 30))
ORANGE = ((255, 236, 200), (255, 158, 60), (160, 78, 24))
GOLD = ((255, 246, 210), (255, 198, 96), (168, 116, 36))
GREEN = ((226, 255, 216), (96, 236, 120), (34, 128, 56))
BLUE = ((220, 236, 255), (96, 158, 255), (36, 62, 156))
VIOLET = ((240, 224, 255), (186, 118, 255), (92, 44, 148))
WHITE = ((255, 255, 255), (226, 236, 255), (150, 168, 210))
PINK = ((255, 226, 244), (255, 128, 190), (150, 40, 96))
TEAL = ((220, 255, 250), (90, 236, 226), (24, 118, 122))


def _dirs(n, rng, kind='sphere'):
    if kind == 'ring':
        th = np.linspace(0, 2 * math.pi, n, endpoint=False) + rng.uniform(0, 0.1)
        return np.cos(th), np.sin(th) * 0.42
    # unit directions, so the stars sit on an expanding shell (a hollow burst)
    th = rng.uniform(0, 2 * math.pi, n)
    rad = 0.86 + 0.14 * rng.uniform(0, 1, n)
    return rad * np.cos(th), rad * np.sin(th) * 0.96


class Shell:
    def __init__(self, b, rng):
        self.b = b
        self.kind = b.get('kind', 'peony')
        self.x = b['x']
        self.by = b['by']
        self.t0 = b['t0']
        self.rise = b.get('rise', 1.15)
        self.col = b.get('col', GOLD)
        self.col2 = b.get('col2', WHITE)
        self.power = b.get('power', 1.0)
        n = b.get('n', 74)
        self.n = n
        self.dx, self.dy = _dirs(n, rng, 'ring' if self.kind == 'ring' else 'sphere')
        self.spread = b.get('spread', 62.0) * 1.15
        self.life = b.get('life', 1.9)
        self.v = self.spread * (0.9 + 0.2 * rng.random(n))
        self.ph = rng.random(n) * 6.28
        self.size = 0.6 + 0.7 * rng.random(n)
        self.trail = b.get('trail', 0.014)
        self.steps = b.get('steps', 8)
        self.g = b.get('grav', 52.0)
        self.drag = b.get('drag', 0.55)
        self.tb = self.t0 + self.rise          # burst time
        self.y0 = S.Y_HORIZON - 2.0

    def shell_pos(self, t):
        u = (t - self.t0) / self.rise
        u = min(1.0, max(0.0, u))
        # decelerating climb
        return self.x, self.y0 + (self.by - self.y0) * (1 - (1 - u) ** 1.7)

    def star_state(self, tau, g=52.0, drag=0.55):
        """positions and brightness at time tau after the burst"""
        e = (1.0 - math.exp(-drag * tau)) / drag
        px = self.x + self.v * self.dx * e
        py = self.by + self.v * self.dy * e + 0.5 * g * tau * tau * (0.85 + 0.3 * self.dy)
        fade = np.clip(1.0 - tau / self.life, 0, 1) ** 0.75
        flick = 0.62 + 0.38 * np.sin(self.ph + tau * (22 + 14 * self.size))
        return px, py, fade * flick

    def draw(self, t, light, img, dt=1.0 / 30.0):
        """contribute light (and smoke) at time t"""
        b = self.b
        # ---- ascent: a bright ember with a trail
        if self.t0 <= t < self.tb:
            x, y = self.shell_pos(t)
            for k in range(18):
                u = k / 18.0
                yy = y + u * 70
                xx = x + math.sin((t * 9 + k) * 1.7) * 1.4 * u
                pw = (1 - u) ** 1.5 * 0.95 * self.power
                P.add_light(light, xx, yy, (255, 190, 110), pw * 3.6, rad=2.4)
                if k % 4 == 0:
                    P.add_light(light, xx + math.sin(t * 21 + k) * 1.5, yy,
                                (255, 225, 170), pw * 1.2, rad=1.1)
            P.add_light(light, x, y, (255, 245, 215), 6.0 * self.power, rad=3.0)
            return

        tau = t - self.tb
        if tau < 0:
            return

        # ---- burst flash
        if tau < 0.34:
            f = (1 - tau / 0.34) ** 2
            P.add_light(light, self.x, self.by, self.col2[0], 3.0 * f * self.power, rad=12 + 16 * tau)
        # ---- the break front: a fast expanding rim for the first third of a second
        if tau < 0.34:
            u = tau / 0.34
            r = 6 + self.spread * 1.25 * (u ** 0.55)
            th = np.linspace(0, 2 * math.pi, 220)
            xs = (self.x + r * np.cos(th)).astype(np.int64)
            ys = (self.by + r * np.sin(th) * 0.94).astype(np.int64)
            P.light_points(light, xs, ys, np.array(self.col2[0], np.float32), (1 - u) ** 1.6 * 0.8)

        # ---- shock ring for salutes
        if self.kind == 'salute':
            for (t0, amp) in ((0.0, 1.0), (1.25, 0.65)):
                u = (tau - t0) / 2.4
                if 0 <= u < 1.0:
                    r = 16 + 250 * (u ** 0.55)
                    th = np.linspace(0, 2 * math.pi, 240)
                    xs = (self.x + r * np.cos(th)).astype(np.int64)
                    ys = (self.by + r * np.sin(th) * 0.9).astype(np.int64)
                    pw = (1 - u) ** 1.7 * 1.5 * amp * self.power
                    P.light_points(light, xs, ys, np.array([206, 222, 255], np.float32), pw)
                if abs(tau - t0) < 0.25:
                    f = (1 - abs(tau - t0) / 0.25) ** 2
                    P.add_light(light, self.x, self.by, (255, 255, 255), 5.0 * f * amp, rad=22)
            if 0.1 < tau < 5.0:
                _smoke(img, self.x, self.by, 50 + 22 * tau, 0.10 * max(0.0, 1 - tau / 5.0))
            return

        if tau > self.life + 0.9:
            return

        # ---- stars
        for k in range(self.steps):
            tt = tau - k * self.trail
            if tt < 0:
                continue
            px, py, br = self.star_state(tt)
            m = br > 0.02
            if not m.any():
                continue
            xs = px[m].astype(np.int64)
            ys = py[m].astype(np.int64)
            w = br[m] * self.power * (1.0 - 0.55 * k / max(1, self.steps - 1))
            # colour: core near the burst, dim at the end of life
            cc = np.array(self.col[1], np.float32)
            hot = np.clip(br[m] - 0.55, 0, 1)[:, None] * 1.6
            cols = np.clip(cc[None, :] * (0.7 + 0.5 * br[m])[:, None] + np.array(self.col[0], np.float32)[None, :] * hot, 0, 255)
            P.light_points(light, xs, ys, cols, w * (7.0 if k == 0 else 4.0))

        # ---- a soft halo around the whole burst
        if tau < self.life * 1.1:
            hf = max(0.0, 1.0 - tau / (self.life * 1.1)) ** 1.5
            P.add_light(light, self.x, self.by + 14 * tau, self.col[1], 0.30 * hf * self.power,
                        rad=self.spread * 0.95)

        # ---- a few bright cores with a soft halo
        if tau < 1.1:
            px, py, br = self.star_state(tau)
            sel = np.argsort(-br)[:34]
            for i in sel:
                if br[i] <= 0.15:
                    continue
                P.add_light(light, px[i], py[i], self.col[0], br[i] * 1.8 * self.power, rad=2.0)

        # ---- smoke puffs
        if 0.05 < tau < 6.5:
            rng = random.Random(int(self.t0 * 1000) + 3)
            for i in range(9):
                a = rng.uniform(0, 6.28)
                rr = rng.uniform(0, 26)
                t0 = rng.uniform(0.0, 0.5)
                if tau < t0:
                    continue
                u = (tau - t0) / 6.0
                cx = self.x + math.cos(a) * (rr + 34 * u) + u * 26
                cy = self.by + math.sin(a) * (rr * 0.7 + 16 * u) + u * 20
                rad = 12 + 46 * u
                alpha = 0.12 * (1 - u) ** 1.6
                if alpha <= 0.01:
                    continue
                _smoke(img, cx, cy, rad, alpha)


def _smoke(img, cx, cy, rad, alpha):
    H, W = img.shape[:2]
    r = int(rad)
    x0, x1 = max(0, int(cx) - r), min(W, int(cx) + r + 1)
    y0, y1 = max(0, int(cy) - r), min(H, int(cy) + r + 1)
    if x1 <= x0 or y1 <= y0:
        return
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] - cy
    xs = np.arange(x0, x1, dtype=np.float32)[None, :] - cx
    d2 = (xs * xs + ys * ys) / (rad * rad)
    win = np.clip(1.0 - d2, 0.0, 1.0) ** 1.5
    f = np.exp(-d2 * 2.4) * win * alpha
    sub = img[y0:y1, x0:x1]
    col = np.array([96, 86, 108], np.float32)
    img[y0:y1, x0:x1] = sub * (1 - f[..., None]) + col * f[..., None]


# ------------------------------------------------------------------ pattern shell
BIGFONT = {
    'H': ("#     #", "#     #", "#     #", "#######", "#     #", "#     #", "#     #", "#     #", "#     #"),
    'A': ("   #   ", "  # #  ", " #   # ", "#     #", "#######", "#     #", "#     #", "#     #", "#     #"),
    'P': ("###### ", "#     #", "#     #", "#     #", "###### ", "#      ", "#      ", "#      ", "#      "),
    'Y': ("#     #", "#     #", " #   # ", "  # #  ", "   #   ", "   #   ", "   #   ", "   #   ", "   #   "),
    'N': ("#     #", "##    #", "# #   #", "#  #  #", "#   # #", "#    ##", "#     #", "#     #", "#     #"),
    'E': ("#######", "#      ", "#      ", "#      ", "#####  ", "#      ", "#      ", "#      ", "#######"),
    'W': ("#     #", "#     #", "#     #", "#  #  #", "#  #  #", "# # # #", "##   ##", "#     #", "#     #"),
    'R': ("###### ", "#     #", "#     #", "#     #", "###### ", "#  #   ", "#   #  ", "#    # ", "#     #"),
    ' ': ("       ", "       ", "       ", "       ", "       ", "       ", "       ", "       ", "       "),
}


def text_points(lines, sc=5.8, gap=4, line_gap=3, bold=1):
    """star positions (centred at 0,0) tracing the text on a thick 7x9-per-letter grid"""
    width = max(len(l) for l in lines)
    rows = []
    for li, line in enumerate(lines):
        line = line.center(width)
        for r in range(9):
            row = ''
            for ch in line.upper():
                row += BIGFONT.get(ch, BIGFONT[' '])[r] + ('.' * gap)
            rows.append(row)
        if li < len(lines) - 1:
            for _ in range(line_gap):
                rows.append('.' * len(rows[0]))
    grid = set()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == '#':
                grid.add((x, y))
    for _ in range(bold):                       # thicken: one cell of 8-neighbour growth
        grown = set(grid)
        for (x, y) in grid:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    grown.add((x + dx, y + dy))
        grid = grown
    pts = np.array(sorted(grid), np.float32)
    # centre on the bounding box, so both lines keep an equal margin on either side
    pts -= 0.5 * (pts.min(axis=0) + pts.max(axis=0))
    return pts * sc


def text_points_img(text, sc=5.6, target_w=476.0, bold=1, font_px=160, thresh=110, lines=None):
    """star positions tracing real (arabic) letterforms, rendered with the shaping engine

    the text is rasterised, cropped to its ink, scaled to target_w and sampled on
    a grid of sc master pixels, so the debris keeps the same weight as the pixel font
    """
    W, H = 1400, 900
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    ls = lines if lines else [text]
    f = P.ar_font(font_px)
    if len(ls) == 1:
        d.text((40, H // 2), ls[0], font=f, fill=255, anchor='lm')
    else:
        lh = int(round(font_px * 1.32))
        y0 = H // 2 - lh * (len(ls) - 1) // 2
        for i, ln in enumerate(ls):
            d.text((40, y0 + i * lh), ln, font=f, fill=255, anchor='lm')
    a = np.array(im) > thresh
    ys, xs = np.nonzero(a)
    if len(xs) == 0:
        return np.zeros((1, 2), np.float32)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    scale = target_w / float(w)
    nh = max(1, int(round(h * scale)))
    img = Image.fromarray((a * 255).astype(np.uint8)).resize((int(round(target_w)), nh), Image.BILINEAR)
    m = np.array(img) > 96
    # sample the mask on the star grid
    rows, cols = m.shape
    grid = set()
    step = sc
    for gy in range(0, rows, int(round(step))):
        for gx in range(0, cols, int(round(step))):
            if m[gy:gy + int(round(step)), gx:gx + int(round(step))].mean() > 0.30:
                grid.add((gx // int(round(step)), gy // int(round(step))))
    for _ in range(bold):                       # thicken so thin strokes survive
        grown = set(grid)
        for (x, y) in grid:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    grown.add((x + dx, y + dy))
        grid = grown
    pts = np.array(sorted(grid), np.float32)
    pts -= 0.5 * (pts.min(axis=0) + pts.max(axis=0))
    return pts * sc


class PatternShell(Shell):
    def __init__(self, b, rng):
        Shell.__init__(self, b, rng)
        if b.get('arabic'):
            self.pts = text_points_img('', lines=b.get('text', []), sc=b.get('sc', 5.6),
                                       target_w=b.get('target_w', 330.0),
                                       bold=b.get('bold', 0))
        else:
            self.pts = text_points(b.get('text', ['HAPPY', 'NEW YEAR']), sc=b.get('sc', 5.8))
        self.n = len(self.pts)
        self.ph = rng.random(self.n) * 6.28
        self.size = 0.6 + 0.7 * rng.random(self.n)
        self.spread = b.get('spread', 13.0)
        self.life = b.get('life', 5.2)
        self.jit = (rng.random((self.n, 2)).astype(np.float32) - 0.5) * 1.7

    def draw(self, t, light, img, dt=1.0 / 30.0):
        if self.t0 <= t < self.tb:
            Shell.draw(self, t, light, img, dt)
            return
        tau = t - self.tb
        if tau < 0 or tau > self.life + 1.2:
            return

        # the burst lights the crowd below in its own colour
        if tau < 1.5:
            w = (1 - tau / 1.5) ** 1.5
            P.add_light(light, self.x * 0.5 + MW * 0.25, 1000, self.col[1],
                        0.85 * w * self.power, rad=330)

        # ---- the flash: a hard white-gold burst first, then the letters settle
        if tau < 0.34:
            f = (1 - tau / 0.34) ** 1.5
            P.add_light(light, self.x, self.by, WHITE[0], 16.0 * f, rad=14 + 34 * tau)
            P.add_light(light, self.x, self.by, GOLD[1], 10.0 * f, rad=40 + 90 * tau)
        if tau < 0.20:
            return

        # ---- letters: snap out, settle, hold and shine
        u = min(1.0, (tau - 0.20) / 0.42)
        k = 1.0 + 0.085 * (1.0 - u) ** 2          # 1.085 -> 1.000
        rise = min(1.0, (tau - 0.20) / 0.18)
        fade = float(np.clip((self.life - tau) / 1.25, 0, 1)) ** 0.8
        bright = rise * fade
        if bright <= 0.01:
            return
        flick = 0.80 + 0.20 * np.sin(self.ph + tau * 13.0)
        px = self.x + self.pts[:, 0] * k + self.jit[:, 0]
        py = self.by + self.pts[:, 1] * k + self.jit[:, 1] + 0.5 * 9.0 * tau * tau * 0.12

        H, W = light.shape[:2]
        xi = np.round(px).astype(np.int64)
        yi = np.round(py).astype(np.int64)
        m = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
        if not m.any():
            return
        xi, yi = xi[m], yi[m]
        # every star gets a warm halo, so the letters read as lit, not as thin dots
        mask = np.zeros((H, W), np.float32)
        np.add.at(mask, (yi, xi), 1.0)
        halo = P.box_blur(mask, 1, passes=2) * 1.35 + P.box_blur(mask, 4, passes=2) * 0.40
        warm = np.array(self.col[1], np.float32) * (2.1 * bright)
        light += halo[..., None] * warm[None, None, :] * (0.55 + 0.45 * flick.mean())
        # bright white cores on top
        P.light_points(light, xi, yi, np.array(WHITE[0], np.float32),
                       (5.2 * bright * flick * (0.75 + 0.5 * self.size))[m])
        if 0.1 < tau < 6.5:
            _smoke(img, self.x, self.by, 60 + 30 * tau, 0.09 * max(0.0, 1 - tau / 6.5))


class GatherShell(PatternShell):
    """many shells break at once, then their sparks pull together into the words"""

    def __init__(self, b, rng):
        PatternShell.__init__(self, b, rng)
        cen = b.get('centres') or [(self.x, self.by)]
        idx = rng.randint(0, len(cen), self.n)
        self.cx = np.array([cen[i][0] for i in idx], np.float32)
        self.cy = np.array([cen[i][1] for i in idx], np.float32)
        ang = rng.random(self.n).astype(np.float32) * 6.28318
        self.dx = np.cos(ang)
        self.dy = np.sin(ang)
        self.ring = b.get('ring', 74.0) * (0.7 + 0.5 * rng.random(self.n).astype(np.float32))
        self.dl = rng.random(self.n).astype(np.float32)                  # fade-in stagger
        self.jit = (rng.random((self.n, 2)).astype(np.float32) - 0.5) * 2.2
        ang2 = rng.random(self.n).astype(np.float32) * 6.28318
        self.kx = (rng.random(self.n).astype(np.float32) - 0.5) * 1.4
        self.ky = (rng.random(self.n).astype(np.float32) - 0.5) * 1.4
        self.life = b.get('life', 5.2)

    def draw(self, t, light, img, dt=1.0 / 30.0):
        tau = t - self.tb
        if tau < 0 or tau > self.life + 1.2:
            return
        if tau < 1.6:
            w = (1 - tau / 1.6) ** 1.5
            P.add_light(light, self.x * 0.5 + MW * 0.25, 1000, self.col[1],
                        1.0 * w, rad=340)
        if tau < 0.30:
            f = (1 - tau / 0.30) ** 1.4
            P.add_light(light, self.x, self.by, WHITE[0], 2.2 * f, rad=20 + 40 * tau)
            P.add_light(light, self.x, self.by, GOLD[1], 1.5 * f, rad=90 + 120 * tau)

        # the word IS the debris of that burst: it fades in where it belongs, no travel
        u = np.clip((tau - 0.10 * self.dl) / 0.40, 0, 1)
        u = u * u * (3 - 2 * u)
        fade = float(np.clip((self.life - tau) / 1.30, 0, 1)) ** 0.8
        if fade <= 0.01:
            return
        flick = 0.78 + 0.22 * np.sin(self.ph + tau * 11.0)
        px = self.x + self.pts[:, 0] + self.jit[:, 0] + 1.1 * tau * self.kx
        py = self.by + self.pts[:, 1] + self.jit[:, 1] + 1.5 * tau + 0.6 * tau * self.ky
        bright = u * fade * (0.85 + 0.15 * flick)

        H, W = light.shape[:2]
        xi = np.round(px).astype(np.int64)
        yi = np.round(py).astype(np.int64)
        m = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H) & (bright > 0.02)
        if not m.any():
            return
        xi, yi = xi[m], yi[m]
        mask = np.zeros((H, W), np.float32)
        np.add.at(mask, (yi, xi), 1.0)
        halo = P.box_blur(mask, 1, passes=2) * 1.35 + P.box_blur(mask, 4, passes=2) * 0.40
        warm = np.array(self.col[1], np.float32) * (2.1 * float(bright[m].mean()))
        light += halo[..., None] * warm[None, None, :] * 0.85
        P.light_points(light, xi, yi, np.array(WHITE[0], np.float32),
                       (5.2 * bright * flick * (0.75 + 0.5 * self.size))[m])
        if 0.1 < tau < 6.0:
            _smoke(img, self.x, self.by, 60 + 26 * tau, 0.09 * max(0.0, 1 - tau / 6.0))


class Show:
    def __init__(self, beats):
        self.shells = []
        for b in beats:
            k = b.get('kind')
            parts = [dict(b)]
            if k == 'multibreak':
                parts = []
                for (dx, dy, dt, sc, col) in ((-36, 12, 0.0, 0.62, b['col']),
                                             (36, -6, 0.5, 0.56, b.get('col2', WHITE)),
                                             (0, 8, 1.0, 0.50, b['col'])):
                    bb = dict(b)
                    bb.update(x=b['x'] + dx, by=b['by'] + dy, t0=b['t0'] + dt,
                              spread=b['spread'] * sc, n=max(60, b['n'] // 2), kind='peony', col=col)
                    parts.append(bb)
            elif k == 'pistil':
                inner = dict(b)
                inner.update(spread=b['spread'] * 0.44, n=max(50, b['n'] // 3),
                             col=b.get('col2', WHITE), col2=b.get('col2', WHITE),
                             life=b['life'] * 0.85)
                parts = [dict(b), inner]
            for p in parts:
                rng = np.random.RandomState(int(p['t0'] * 1000) + 17 + int(p.get('spread', 0)))
                if p.get('kind') == 'pattern':
                    self.shells.append(PatternShell(p, rng))
                elif p.get('kind') == 'gather':
                    self.shells.append(GatherShell(p, rng))
                else:
                    self.shells.append(Shell(p, rng))

    def burst_times(self):
        return [s.tb for s in self.shells]

    def draw(self, t, light, img):
        for s in self.shells:
            s.draw(t, light, img)

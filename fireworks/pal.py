"""Shared palette, pixel font, text plates and image helpers for the fireworks film.

Art canvas is 540x1200 (the camera window is 540x960 and slides down for the
finale), everything is doubled with nearest neighbour to 1080x2400 -> 1080x1920.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

MW, MH = 540, 1200          # master canvas (art resolution)
VW, VH = 540, 960           # camera window
SCALE = 2                   # nearest upscale
FPS = 30

INK = (12, 10, 18)

# ---------------------------------------------------------------- font (5x5)
FONT = {
    'A': ("  #  ", " # # ", "#####", "#   #", "#   #"),
    'B': ("#### ", "#   #", "#### ", "#   #", "#### "),
    'C': (" ####", "#    ", "#    ", "#    ", " ####"),
    'D': ("#### ", "#   #", "#   #", "#   #", "#### "),
    'E': ("#####", "#    ", "#### ", "#    ", "#####"),
    'F': ("#####", "#    ", "#### ", "#    ", "#    "),
    'G': (" ####", "#    ", "#  ##", "#   #", " ####"),
    'H': ("#   #", "#   #", "#####", "#   #", "#   #"),
    'I': ("#####", "  #  ", "  #  ", "  #  ", "#####"),
    'J': ("    #", "    #", "    #", "#   #", " ### "),
    'K': ("#   #", "#  # ", "###  ", "#  # ", "#   #"),
    'L': ("#    ", "#    ", "#    ", "#    ", "#####"),
    'M': ("#   #", "## ##", "# # #", "#   #", "#   #"),
    'N': ("#   #", "##  #", "# # #", "#  ##", "#   #"),
    'O': (" ### ", "#   #", "#   #", "#   #", " ### "),
    'P': ("#### ", "#   #", "#### ", "#    ", "#    "),
    'Q': (" ### ", "#   #", "# # #", " ### ", "    #"),
    'R': ("#### ", "#   #", "#### ", "#  # ", "#   #"),
    'S': (" ####", "#    ", " ### ", "    #", "#### "),
    'T': ("#####", "  #  ", "  #  ", "  #  ", "  #  "),
    'U': ("#   #", "#   #", "#   #", "#   #", " ### "),
    'V': ("#   #", "#   #", "#   #", " # # ", "  #  "),
    'W': ("#   #", "#   #", "# # #", "## ##", "#   #"),
    'X': ("#   #", " # # ", "  #  ", " # # ", "#   #"),
    'Y': ("#   #", " # # ", "  #  ", "  #  ", "  #  "),
    'Z': ("#####", "   # ", "  #  ", " #   ", "#####"),
    '0': (" ### ", "#  ##", "# # #", "##  #", " ### "),
    '1': ("  #  ", " ##  ", "  #  ", "  #  ", " ### "),
    '2': ("#### ", "    #", " ### ", "#    ", "#####"),
    '3': ("#### ", "    #", " ### ", "    #", "#### "),
    '4': ("#  # ", "#  # ", "#####", "   # ", "   # "),
    '5': ("#####", "#    ", "#### ", "    #", "#### "),
    '6': (" ### ", "#    ", "#### ", "#   #", " ### "),
    '7': ("#####", "    #", "   # ", "  #  ", "  #  "),
    '8': (" ### ", "#   #", " ### ", "#   #", " ### "),
    '9': (" ### ", "#   #", " ####", "    #", " ### "),
    '?': (" ### ", "#   #", "  ## ", "     ", "  #  "),
    '.': ("     ", "     ", "     ", "     ", "  #  "),
    ',': ("     ", "     ", "     ", "  #  ", "  #  "),
    "'": ("  #  ", "  #  ", "     ", "     ", "     "),
    '-': ("     ", "     ", "#####", "     ", "     "),
    '+': ("     ", "  #  ", "#####", "  #  ", "     "),
    ':': ("     ", "  #  ", "     ", "  #  ", "     "),
    '/': ("    #", "   # ", "  #  ", " #   ", "#    "),
    '!': ("  #  ", "  #  ", "  #  ", "     ", "  #  "),
    ' ': ("     ", "     ", "     ", "     ", "     "),
}


def text_w(t, sc):
    return (len(t) * 6 - 1) * sc


def draw_text(d, x, y, t, sc, col=(238, 244, 250), shadow=None):
    if shadow is not None:
        for (ox, oy) in ((1, 1), (1, 0), (0, 1)):
            _draw_text_raw(d, x + ox * sc, y + oy * sc, t, sc, shadow)
    _draw_text_raw(d, x, y, t, sc, col)


def _draw_text_raw(d, x, y, t, sc, col):
    cx = x
    for ch in t.upper():
        g = FONT.get(ch, FONT[' '])
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == '#':
                    d.rectangle([cx + c * sc, y + r * sc, cx + c * sc + sc - 1, y + r * sc + sc - 1],
                                fill=col)
        cx += 6 * sc


def text_w_num(t, sc):
    """width of a single glyph"""
    return 5 * sc


# ---------------------------------------------------------------- dithering
_BAY = (np.array([
    [0, 32, 8, 40, 2, 34, 10, 42],
    [48, 16, 56, 24, 50, 18, 58, 26],
    [12, 44, 4, 36, 14, 46, 6, 38],
    [60, 28, 52, 20, 62, 30, 54, 22],
    [3, 35, 11, 43, 1, 33, 9, 41],
    [51, 19, 59, 27, 49, 17, 57, 25],
    [15, 47, 7, 39, 13, 45, 5, 37],
    [63, 31, 55, 23, 61, 29, 53, 21]], dtype=np.float32) + 0.5) / 64.0


def bayer(h, w):
    return np.tile(_BAY, (h // 8 + 2, w // 8 + 2))[:h, :w]


BAYER = bayer(MH, MW)


# ---------------------------------------------------------------- gradients
def ramp(stops, n):
    """stops: [(pos0..1, (r,g,b)), ...] -> (n,3) float array"""
    out = np.zeros((n, 3), np.float32)
    ps = [s[0] for s in stops]
    for c in range(3):
        out[:, c] = np.interp(np.linspace(0, 1, n), ps, [s[1][c] for s in stops])
    return out


def vertical(stops, h=MH, w=MW, dither=1.0):
    g = ramp(stops, h)[:, None, :]
    a = np.repeat(g, w, axis=1)
    if dither:
        a = a + (BAYER[:h, :w, None] - 0.5) * dither * 3.0
    return np.clip(a, 0, 255)


# ---------------------------------------------------------------- blur / glow
def box_blur(a, r, passes=2):
    """separable box blur on (H,W,C) float array; r in pixels"""
    if r < 1:
        return a
    k = 2 * r + 1
    out = a.astype(np.float32)
    for _ in range(passes):
        for ax in (0, 1):
            pad = [(0, 0)] * out.ndim
            pad[ax] = (r + 1, r)
            p = np.pad(out, pad, mode='edge')
            cs = np.cumsum(p, axis=ax, dtype=np.float32)
            sl_hi = [slice(None)] * out.ndim
            sl_lo = [slice(None)] * out.ndim
            sl_hi[ax] = slice(k, None)
            sl_lo[ax] = slice(0, -k)
            out = (cs[tuple(sl_hi)] - cs[tuple(sl_lo)]) / k
    return out


def glow(light, radii=((1, 0.9), (3, 0.55), (7, 0.32), (15, 0.18))):
    """soft bloom from an additive light buffer (H,W,3) float"""
    out = light.copy()
    for r, w in radii:
        out += box_blur(light, r, passes=2) * w
    return out


# ---------------------------------------------------------------- compositing
def over(base, rgb, alpha, x, y):
    """alpha-composite a small (h,w,3)/(h,w) sprite onto base uint8 at (x,y)"""
    h, w = rgb.shape[:2]
    H, W = base.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    dx1 = min(W, x0 + w)
    dy1 = min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sub = rgb[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)].astype(np.float32)
    if alpha is None:
        base[dy0:dy1, dx0:dx1] = sub.astype(np.uint8)
        return
    al = alpha[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)].astype(np.float32)
    if al.max() > 1.5:
        al = al / 255.0
    al = al[..., None]
    dst = base[dy0:dy1, dx0:dx1].astype(np.float32)
    base[dy0:dy1, dx0:dx1] = (dst * (1 - al) + sub * al).astype(np.uint8)


def add_light(light, x, y, col, power=1.0, rad=0.0):
    """additive point light with optional soft radius into (H,W,3) float"""
    H, W = light.shape[:2]
    xi, yi = int(round(x)), int(round(y))
    if rad < 0.6:
        if 0 <= xi < W and 0 <= yi < H:
            light[yi, xi] += np.array(col, np.float32) * power
        return
    r = int(math.ceil(rad))
    x0, x1 = max(0, xi - r), min(W, xi + r + 1)
    y0, y1 = max(0, yi - r), min(H, yi + r + 1)
    if x1 <= x0 or y1 <= y0:
        return
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] - yi
    xs = np.arange(x0, x1, dtype=np.float32)[None, :] - xi
    d2 = (xs * xs + ys * ys) / max(1.0, rad * rad)
    f = np.exp(-d2 * 2.2)
    if rad > 6.0:
        # taper to exactly zero at the patch edge so big halos never show a square seam
        edge = math.exp(-2.2)
        f = np.clip(f - edge, 0.0, None) / (1.0 - edge)
    light[y0:y1, x0:x1] += f[..., None] * np.array(col, np.float32) * power


def light_points(light, xs, ys, cols, power):
    """vectorised additive points: xs, ys int arrays, cols (n,3) or (3,)"""
    H, W = light.shape[:2]
    m = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H)
    if not m.any():
        return
    idx = (ys[m].astype(np.int64) * W + xs[m].astype(np.int64))
    c = np.asarray(cols, np.float32)
    p = np.asarray(power, np.float32)
    if c.ndim == 1:
        c = np.broadcast_to(c, (len(idx), 3))
    else:
        c = c[m]
    if p.ndim == 0:
        p = np.full(len(idx), float(p), np.float32)
    else:
        p = p[m]
    flat = light.reshape(-1, 3)
    for ch in range(3):
        flat[:, ch] += np.bincount(idx, weights=c[:, ch] * p, minlength=flat.shape[0])[:flat.shape[0]]


# ---------------------------------------------------------------- text plate
GOLD = (247, 197, 84)
CREAM = (243, 238, 226)
PLATE_BG = (14, 13, 26, 236)
PLATE_EDGE = (58, 62, 96)


# ---------------------------------------------------------------- arabic text
AR_FONT_PATH = '/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf'
_AR_FONTS = {}


def ar_font(px):
    f = _AR_FONTS.get(px)
    if f is None:
        f = ImageFont.truetype(AR_FONT_PATH, int(px), layout_engine=ImageFont.Layout.RAQM)
        _AR_FONTS[px] = f
    return f


def ar_word_w(word, px):
    return ar_font(px).getlength(word)


def ar_line_w(line, px):
    f = ar_font(px)
    words = line.split(' ')
    return sum(f.getlength(w) for w in words) + f.getlength(' ') * max(0, len(words) - 1)


def ar_metrics(px):
    return ar_font(px).getmetrics()


def draw_ar_line(d, x_right, baseline, line, px, gold, li):
    """draw one arabic line right-to-left, word by word, so gold words stay gold"""
    f = ar_font(px)
    gap = f.getlength(' ')
    x = x_right
    for wi, wd in enumerate(line.split(' ')):
        col = GOLD if (li, wi) in gold else CREAM
        d.text((x, baseline), wd, font=f, fill=col, anchor='rs')
        x -= f.getlength(wd) + gap


def plate(d, lines, gold, x_center, y_top, num=None, num_sc=6, sc=3, pad=10,
          bg=PLATE_BG, edge=PLATE_EDGE, alpha=255, rtl=False, ar_px=20):
    """caption plate: optional big numeral on the left, up to 3 text lines on the right.

    gold: set of (line_index, word_index) drawn in gold.
    """
    num_s = '' if num is None else str(num)
    num_w = 0 if num is None else len(num_s) * 6 * num_sc + 12
    if rtl:
        tw = int(round(max(ar_line_w(l, ar_px) for l in lines)))
        asc, desc = ar_metrics(ar_px)
        lh = asc + desc + 5
        text_h = len(lines) * lh - 5
    else:
        tw = max(text_w(l, sc) for l in lines)
        lh = 5 * sc + 5
        text_h = len(lines) * lh - 5
    w = num_w + tw + 2 * pad
    h = max(text_h, (5 * num_sc) if num is not None else 0) + 2 * pad
    x0 = int(round(x_center - w / 2))
    y0 = int(y_top)
    d.rectangle([x0 + 3, y0 + 4, x0 + w + 3, y0 + h + 4], fill=(0, 0, 0, 130))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=bg)
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=edge)
    d.rectangle([x0 + 1, y0 + 1, x0 + w - 1, y0 + 2], fill=(92, 88, 132))
    if num is not None:
        ny = y0 + (h - 5 * num_sc) // 2
        draw_text(d, x0 + pad, ny, num_s, num_sc, col=GOLD)
        d.rectangle([x0 + pad + num_w - 8, y0 + pad, x0 + pad + num_w - 8, y0 + h - pad],
                    fill=(50, 48, 74))
    tx = x0 + pad + num_w
    ty = y0 + (h - text_h) // 2
    if rtl:
        xr = tx + tw
        for i, line in enumerate(lines):
            draw_ar_line(d, xr, ty + asc + i * lh, line, ar_px, gold, i)
    else:
        for i, line in enumerate(lines):
            gy = ty + i * lh
            cx = tx
            for wi, wd in enumerate(line.split(' ')):
                col = GOLD if (i, wi) in gold else CREAM
                draw_text(d, cx, gy, wd, sc, col=col)
                cx += text_w(wd, sc) + 6 * sc
    return (x0, y0, w, h)


def plate_layer(draw_fn, size=(MW, VH)):
    """run draw_fn(draw, ov_image) on a transparent overlay and return float RGB + alpha"""
    ov = Image.new('RGBA', size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_fn(d)
    a = np.array(ov)
    return a[:, :, :3], a[:, :, 3]


def compose(base, rgb, alpha):
    al = (alpha.astype(np.float32) / 255.0)[..., None]
    return (base.astype(np.float32) * (1 - al) + rgb.astype(np.float32) * al).astype(np.uint8)

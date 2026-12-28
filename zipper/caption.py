"""On-screen type drawn on the 540x960 art canvas, both languages.

Latin is the 5x5 pixel font (pixfont.py, ported from the fireworks film) so the
type sits on the same grid as the drawing. Arabic is shaped Noto Sans Arabic,
rasterised at art resolution and thresholded to solid pixels, so it reads as
pixel type instead of smooth type pasted over pixel art. One gold word per line,
as the film's caption sheet requires.
"""
import glob
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import pixfont as PF

W, H = 540, 960

FONT_AR_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansArabic-Bold.otf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
]

CREAM = (244, 239, 228)
GOLD = (242, 193, 78)
PLATE = (9, 11, 16)
PLATE_A = 0.86
EDGE = (70, 60, 34)

_AR_FONT = {}


def _find_ar():
    for p in FONT_AR_CANDIDATES:
        if os.path.exists(p):
            return p
    hits = sorted(glob.glob("/usr/share/fonts/**/*SansArabic*", recursive=True))
    hits = [h for h in hits if "Bold" in h] or hits
    if hits:
        return hits[0]
    raise RuntimeError("no Noto Sans Arabic font found; install fonts-noto-core")


def check_arabic():
    """Fail loudly if this machine cannot shape Arabic."""
    from PIL import features
    _find_ar()
    if not features.check("raqm"):
        raise RuntimeError("Pillow was built without RaQM: Arabic would render unshaped")


def _font(size):
    f = _AR_FONT.get(size)
    if f is None:
        f = ImageFont.truetype(_find_ar(), size)
        _AR_FONT[size] = f
    return f


# ---------------------------------------------------------------- plate
def plate(a, x0, y0, x1, y1, alpha=1.0, edge=None):
    """A solid dark bar behind the type, no outline: the earlier films set the
    caption on a filled bar and a thin box round it read as another wireframe."""
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    if alpha >= 0.999:
        a[y0:y1, x0:x1] = np.array(PLATE, np.uint8)
        return
    sub = a[y0:y1, x0:x1].astype(np.float32)
    a[y0:y1, x0:x1] = np.clip(sub * (1 - alpha) + np.array(PLATE, np.float32) * alpha,
                              0, 255).astype(np.uint8)


# ---------------------------------------------------------------- latin
def wrap_en(text, sc, max_w):
    words = text.split()
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and PF.text_w(trial, sc) > max_w:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def draw_en(a, text, gold_word=None, sc=3, top=None, max_w=470):
    lines = wrap_en(text, sc, max_w)
    lh = 5 * sc + 3 * sc
    if top is None:
        top = int(H * 0.075)
    widest = max(PF.text_w(" ".join(ln), sc) for ln in lines)
    pad = 8
    cx0 = (W - widest) // 2
    plate(a, cx0 - pad, top - pad, cx0 + widest + pad, top + lh * len(lines) - 3 * sc + pad)
    y = top
    for ln in lines:
        x = (W - PF.text_w(" ".join(ln), sc)) // 2
        for w in ln:
            col = GOLD if (gold_word and w.strip(".,:;!?").lower() == gold_word.lower()) else CREAM
            PF.draw_text(a, x, y, w, sc, col)
            x += PF.text_w(w, sc) + 3 * sc
        y += lh
    return lh * len(lines)


# ---------------------------------------------------------------- arabic
def _word_mask(word, size):
    """Shaped Arabic word rasterised at art resolution, thresholded to pixels."""
    f = _font(size)
    wpx = int(np.ceil(f.getlength(word))) + 12
    im = Image.new("L", (max(1, wpx), int(size * 2.2)), 0)
    d = ImageDraw.Draw(im)
    d.text((4, 0), word, font=f, fill=255, direction="rtl", language="ar")
    m = np.array(im) >= 96
    ys, xs = np.where(m)
    if not len(xs):
        return None
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def _paste(a, m, x, y, col):
    h, w = m.shape
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = m[y0 - y:y1 - y, x0 - x:x1 - x]
    dst = a[y0:y1, x0:x1]
    dst[sub] = np.array(col, np.uint8)


def wrap_ar(text, size, max_w):
    f = _font(size)
    sp = f.getlength(" ")
    words = text.split()
    lines, cur, curw = [], [], 0.0
    for w in words:
        ww = f.getlength(w)
        add = ww if not cur else ww + sp
        if cur and curw + add > max_w:
            lines.append(cur)
            cur, curw = [w], ww
        else:
            cur.append(w)
            curw += add
    if cur:
        lines.append(cur)
    return lines


def draw_ar(a, text, gold_word=None, size=30, top=None, max_w=450):
    lines = wrap_ar(text, size, max_w)
    f = _font(size)
    sp = f.getlength(" ")
    lh = int(size * 1.42)
    if top is None:
        top = int(H * 0.075)
    widths = [sum(f.getlength(w) for w in ln) + sp * max(0, len(ln) - 1) for ln in lines]
    widest = int(max(widths)) + 8
    pad = 10
    cx0 = (W - widest) // 2
    plate(a, cx0 - pad, top - pad, cx0 + widest + pad, top + lh * len(lines) - 4 + pad)
    y = top
    for ln, lw in zip(lines, widths):
        x = (W + lw) / 2.0
        for w in ln:
            col = GOLD if (gold_word and w.strip("،.:!؟") == gold_word) else CREAM
            m = _word_mask(w, size)
            if m is None:
                continue
            x -= m.shape[1]
            _paste(a, m, x, y, col)
            x -= sp
        y += lh
    return lh * len(lines)


# ---------------------------------------------------------------- question card
QUESTION_EN = "How does a zip stay shut?"
QUESTION_AR = "كيف يُغلق السحّاب ولا ينفتح؟"


def draw_question_en(a, text):
    return draw_en(a, text, sc=4, top=int(H * 0.07), max_w=430)


def draw_question_ar(a, text):
    return draw_ar(a, text, size=36, top=int(H * 0.07), max_w=430)

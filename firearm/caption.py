"""On-screen type at 1080x1920 (crisp TTF over the pixel art)."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np

W, H = 1080, 1920
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_AR = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
RTL = dict(direction="rtl", language="ar")

CREAM = (244, 239, 228)
GOLD = (242, 193, 78)
PLATE = (9, 11, 16, 214)


def _font(sz, rtl=False):
    return ImageFont.truetype(FONT_AR if rtl else FONT_BOLD, sz)


def _w(d, word, font, rtl=False):
    return d.textlength(word, font=font, **(RTL if rtl else {}))


def wrap_rtl(d, words, font, max_w):
    lines, cur, curw = [], [], 0
    sp = _w(d, " ", font, True)
    for w in words:
        ww = _w(d, w, font, True)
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


def line_w(d, ln, font, rtl=False):
    sp = _w(d, " ", font, rtl)
    return sum(_w(d, w, font, rtl) for w in ln) + sp * max(0, len(ln) - 1)


def _measure(d, words, font):
    sp = d.textlength(" ", font=font)
    widths = [d.textlength(w, font=font) for w in words]
    return widths, sp


def wrap_words(d, words, font, max_w):
    lines, cur, curw = [], [], 0
    sp = d.textlength(" ", font=font)
    for w in words:
        ww = d.textlength(w, font=font)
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


def draw_text_block(img, words, gold_word=None, size=50, max_w=880, top=None, gap=12,
                    plate=True, color=CREAM, gold=GOLD, upper=False, tracking=0, pad=(34, 20),
                    rtl=False):
    """Draw a centred block of words on a dark plate; one word in gold."""
    d = ImageDraw.Draw(img, "RGBA")
    font = _font(size, rtl)
    if upper:
        words = [w.upper() for w in words]
    lines = wrap_rtl(d, words, font, max_w) if rtl else wrap_words(d, words, font, max_w)
    lh = int(size * 1.22)
    block_h = lh * len(lines) + gap * (len(lines) - 1)
    if top is None:
        top = int(H * 0.085)
    # plate
    if plate:
        widest = max(line_w(d, ln, font, rtl) for ln in lines)
        pw = int(widest + pad[0] * 2)
        ph = int(block_h + pad[1] * 2)
        px0 = (W - pw) // 2
        py0 = top - pad[1]
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=14, fill=PLATE)
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=14, outline=(70, 60, 34, 120), width=2)
    y = top
    for ln in lines:
        widths = [_w(d, w, font, rtl) for w in ln]
        sp = _w(d, " ", font, rtl)
        total = sum(widths) + (sp + tracking) * (len(ln) - 1)
        if rtl:
            x = (W + total) / 2
            for w, ww in zip(ln, widths):
                x -= ww
                col = gold if (gold_word and w.strip(".,:;!؟") == gold_word) else color
                d.text((x, y), w, font=font, fill=col, **RTL)
                x -= sp + tracking
        else:
            x = (W - total) / 2
            for w, ww in zip(ln, widths):
                col = gold if (gold_word and w.strip(".,:;!?").lower() == gold_word.lower()) else color
                d.text((x, y), w, font=font, fill=col)
                x += ww + sp + tracking
        y += lh + gap
    return block_h


def draw_question(img, text, rtl=False):
    """The opening question: big caps, gold rule underneath."""
    d = ImageDraw.Draw(img, "RGBA")
    size = 58 if rtl else 62
    font = _font(size, rtl)
    words = text.split() if rtl else text.upper().split()
    lines = wrap_rtl(d, words, font, 900) if rtl else wrap_words(d, words, font, 900)
    lh = int(size * 1.18)
    block_h = lh * len(lines)
    top = int(H * 0.075)
    widest = max(line_w(d, ln, font, rtl) for ln in lines)
    pw = int(widest + 76)
    ph = int(block_h + 92)
    px0 = (W - pw) // 2
    d.rounded_rectangle([px0, top - 22, px0 + pw, top - 22 + ph], radius=16, fill=PLATE)
    d.rounded_rectangle([px0, top - 22, px0 + pw, top - 22 + ph], radius=16, outline=(90, 76, 40, 130), width=2)
    y = top
    for ln in lines:
        widths = [_w(d, w, font, rtl) for w in ln]
        sp = _w(d, " ", font, rtl)
        total = sum(widths) + sp * (len(ln) - 1)
        if rtl:
            x = (W + total) / 2
            for w, ww in zip(ln, widths):
                x -= ww
                d.text((x, y), w, font=font, fill=CREAM, **RTL)
                x -= sp
        else:
            x = (W - total) / 2
            for w, ww in zip(ln, widths):
                d.text((x, y), w, font=font, fill=CREAM)
                x += ww + sp
        y += lh
    # gold rule
    rule_w = int(widest * 0.55)
    ry = top + block_h + 26
    d.rounded_rectangle([(W - rule_w) // 2, ry, (W + rule_w) // 2, ry + 7], radius=4, fill=GOLD)
    return block_h

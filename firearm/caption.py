"""On-screen type at 1080x1920 (crisp TTF over the pixel art)."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np

W, H = 1080, 1920
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

CREAM = (244, 239, 228)
GOLD = (242, 193, 78)
PLATE = (9, 11, 16, 214)


def _font(sz):
    return ImageFont.truetype(FONT_BOLD, sz)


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
                    plate=True, color=CREAM, gold=GOLD, upper=False, tracking=0, pad=(34, 20)):
    """Draw a centred block of words on a dark plate; one word in gold."""
    d = ImageDraw.Draw(img, "RGBA")
    font = _font(size)
    if upper:
        words = [w.upper() for w in words]
    lines = wrap_words(d, words, font, max_w)
    lh = int(size * 1.22)
    block_h = lh * len(lines) + gap * (len(lines) - 1)
    if top is None:
        top = int(H * 0.085)
    # plate
    if plate:
        widest = max(sum(d.textlength(w, font=font) for w in ln) + d.textlength(" ", font=font) * (len(ln) - 1) for ln in lines)
        pw = int(widest + pad[0] * 2)
        ph = int(block_h + pad[1] * 2)
        px0 = (W - pw) // 2
        py0 = top - pad[1]
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=14, fill=PLATE)
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=14, outline=(70, 60, 34, 120), width=2)
    y = top
    for ln in lines:
        widths = [d.textlength(w, font=font) for w in ln]
        sp = d.textlength(" ", font=font)
        total = sum(widths) + sp * (len(ln) - 1) + tracking * (len(ln) - 1)
        x = (W - total) / 2
        for w, ww in zip(ln, widths):
            col = gold if (gold_word and w.strip(".,:;!?").lower() == gold_word.lower()) else color
            d.text((x, y), w, font=font, fill=col)
            x += ww + sp + tracking
        y += lh + gap
    return block_h


def draw_question(img, text):
    """The opening question: big caps, gold rule underneath."""
    d = ImageDraw.Draw(img, "RGBA")
    size = 62
    font = _font(size)
    words = text.upper().split()
    lines = wrap_words(d, words, font, 900)
    lh = int(size * 1.18)
    block_h = lh * len(lines)
    top = int(H * 0.075)
    widest = max(sum(d.textlength(w, font=font) for w in ln) + d.textlength(" ", font=font) * (len(ln) - 1) for ln in lines)
    pw = int(widest + 76)
    ph = int(block_h + 92)
    px0 = (W - pw) // 2
    d.rounded_rectangle([px0, top - 22, px0 + pw, top - 22 + ph], radius=16, fill=PLATE)
    d.rounded_rectangle([px0, top - 22, px0 + pw, top - 22 + ph], radius=16, outline=(90, 76, 40, 130), width=2)
    y = top
    for ln in lines:
        widths = [d.textlength(w, font=font) for w in ln]
        sp = d.textlength(" ", font=font)
        total = sum(widths) + sp * (len(ln) - 1)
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

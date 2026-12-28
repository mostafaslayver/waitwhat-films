"""5x5 pixel font for Latin captions, ported from the fireworks film.

Captions used to be DejaVu Bold drawn at 1080 after the upscale, which reads as
smooth type pasted onto pixel art. This draws glyphs as blocks of art pixels on
the 540x960 canvas, so the type belongs to the same grid as the drawing.
"""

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
    return max(0, len(t) * (5 * sc + sc) - sc)


def draw_text(a, x, y, t, sc, col=(238, 244, 250), shadow=None, alpha=1.0):
    """Draw text into a uint8 (H, W, 3) array. sc = pixel size of one glyph dot."""
    import numpy as np
    H, W = a.shape[:2]
    c = np.array(col, np.float32)
    if shadow is not None:
        draw_text(a, x + sc, y + sc, t, sc, shadow)
    cx = int(round(x))
    for ch in t.upper():
        g = FONT.get(ch)
        if g is None:
            cx += 6 * sc
            continue
        for ry, row in enumerate(g):
            for rx, px_ in enumerate(row):
                if px_ != '#':
                    continue
                x0 = cx + rx * sc
                y0 = int(round(y)) + ry * sc
                x1, y1 = min(W, x0 + sc), min(H, y0 + sc)
                if x1 <= max(0, x0) or y1 <= max(0, y0):
                    continue
                xs, ys = max(0, x0), max(0, y0)
                if alpha >= 0.999:
                    a[ys:y1, xs:x1] = c.astype(np.uint8)
                else:
                    sub = a[ys:y1, xs:x1].astype(np.float32)
                    a[ys:y1, xs:x1] = np.clip(sub * (1 - alpha) + c * alpha, 0, 255).astype(np.uint8)
        cx += 5 * sc + sc

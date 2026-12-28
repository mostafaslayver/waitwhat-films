"""Tiny pixel-art drawing library (logical canvas 270x480, upscaled 4x)."""
import numpy as np

W, H = 540, 960
SCALE = 2

# ---------------------------------------------------------------- palette
INK      = (10, 12, 18)
BG       = (16, 20, 28)
SLATE0   = (24, 30, 40)
SLATE1   = (34, 42, 55)
SLATE2   = (48, 58, 74)
STEEL0   = (58, 70, 86)
STEEL1   = (86, 100, 118)
STEEL2   = (128, 144, 162)
STEEL3   = (182, 196, 210)
GUN0     = (40, 46, 56)
GUN1     = (58, 66, 80)
GUN2     = (82, 92, 108)
GUN3     = (118, 130, 148)
BRASS0   = (120, 80, 26)
BRASS1   = (196, 142, 44)
BRASS2   = (232, 184, 76)
BRASS3   = (252, 226, 140)
LEAD0    = (96, 100, 108)
LEAD1    = (140, 146, 156)
LEAD2    = (186, 192, 202)
COPPER0  = (128, 66, 34)
COPPER1  = (178, 104, 58)
FIRE0    = (255, 122, 40)
FIRE1    = (255, 170, 60)
FIRE2    = (255, 214, 110)
FIRE3    = (255, 246, 206)
GAS0     = (232, 150, 52)
GAS1     = (255, 200, 96)
GOLD     = (242, 193, 78)
CREAM    = (244, 239, 228)
RED0     = (150, 40, 44)
RED1     = (206, 66, 58)
SKY0     = (38, 58, 96)
SKY1     = (86, 96, 140)
SKY2     = (198, 128, 96)
SKY3     = (240, 172, 104)
SKY4     = (252, 210, 140)
HILL0    = (34, 42, 60)
HILL1    = (48, 56, 74)
BERM0    = (44, 50, 38)
BERM1    = (62, 70, 48)
GRASS0   = (46, 52, 34)
GRASS1   = (64, 72, 44)
GRASS2   = (84, 92, 54)
GRASS3   = (108, 116, 68)
WOOD0    = (72, 48, 32)
WOOD1    = (108, 74, 44)
WOOD2    = (146, 104, 60)
SKIN0    = (120, 74, 50)
SKIN1    = (168, 108, 72)
SKIN2    = (206, 148, 104)
CLOTH0   = (44, 54, 66)
CLOTH1   = (66, 80, 94)
CLOTH2   = (96, 112, 126)
JEAN0    = (42, 48, 66)
JEAN1    = (60, 70, 92)
PAPER0   = (196, 190, 176)
PAPER1   = (228, 224, 210)

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], float) / 16.0


def pix(a, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < W and 0 <= y < H:
        a[y, x] = c


def blade(a, x, y, h, c, lean=0.0):
    """A single grass blade drawn pixel by pixel."""
    for i in range(int(h)):
        xx = int(round(x + lean * i * i / max(h, 1)))
        yy = int(round(y - i))
        if 0 <= xx < W and 0 <= yy < H:
            a[yy, xx] = c


class Canvas(np.ndarray):
    """The painted frame: RGB albedo plus the height field the light pass reads.

    Every paint stamps the height, so a shape drawn later sits above what was
    drawn before it and the light pass gets real relief from the drawing order.
    """

    def __array_finalize__(self, obj):
        if obj is None:
            return
        self.z = getattr(obj, "z", None)


def canvas(bg=BG):
    a = np.empty((H, W, 3), np.uint8)
    a[:] = np.array(bg, np.uint8)
    a = a.view(Canvas)
    a.z = np.zeros((H, W), np.float32)
    return a


def _clip(x0, y0, x1, y1):
    return max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))


def mask_rect(x0, y0, x1, y1):
    m = np.zeros((H, W), bool)
    x0, y0, x1, y1 = _clip(round(x0), round(y0), round(x1), round(y1))
    if x1 > x0 and y1 > y0:
        m[y0:y1, x0:x1] = True
    return m


def mask_rrect(x0, y0, x1, y1, r):
    """Rounded rectangle mask (r in logical px)."""
    m = mask_rect(x0, y0, x1, y1)
    r = int(r)
    if r <= 0:
        return m
    for cx, cy, sx, sy in ((x0 + r, y0 + r, -1, -1), (x1 - r - 1, y0 + r, 1, -1),
                           (x0 + r, y1 - r - 1, -1, 1), (x1 - r - 1, y1 - r - 1, 1, 1)):
        yy, xx = np.ogrid[max(0, int(cy) - r - 1):min(H, int(cy) + r + 2), max(0, int(cx) - r - 1):min(W, int(cx) + r + 2)]
        q = (((xx - cx) * sx > 0) & ((yy - cy) * sy > 0) & ((xx - cx) ** 2 + (yy - cy) ** 2 > (r + 0.4) ** 2))
        sub = m[max(0, int(cy) - r - 1):min(H, int(cy) + r + 2), max(0, int(cx) - r - 1):min(W, int(cx) + r + 2)]
        sub &= ~q
        m[max(0, int(cy) - r - 1):min(H, int(cy) + r + 2), max(0, int(cx) - r - 1):min(W, int(cx) + r + 2)] = sub
    return m


def mask_disc(cx, cy, r):
    m = np.zeros((H, W), bool)
    r = float(r)
    if r <= 0:
        return m
    x0, x1 = max(0, int(np.floor(cx - r))), min(W, int(np.ceil(cx + r)) + 1)
    y0, y1 = max(0, int(np.floor(cy - r))), min(H, int(np.ceil(cy + r)) + 1)
    if x1 <= x0 or y1 <= y0:
        return m
    yy, xx = np.ogrid[y0:y1, x0:x1]
    m[y0:y1, x0:x1] = ((xx - cx) ** 2 + (yy - cy) ** 2) <= r * r
    return m


def mask_ellipse(cx, cy, rx, ry):
    m = np.zeros((H, W), bool)
    if rx <= 0 or ry <= 0:
        return m
    x0, x1 = max(0, int(np.floor(cx - rx))), min(W, int(np.ceil(cx + rx)) + 1)
    y0, y1 = max(0, int(np.floor(cy - ry))), min(H, int(np.ceil(cy + ry)) + 1)
    if x1 <= x0 or y1 <= y0:
        return m
    yy, xx = np.ogrid[y0:y1, x0:x1]
    m[y0:y1, x0:x1] = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) <= 1.0
    return m


def mask_line(x0, y0, x1, y1, w=1):
    """Thick line mask (distance to segment)."""
    m = np.zeros((H, W), bool)
    hw = max(0.5, w / 2.0)
    xa, xb = max(0, int(np.floor(min(x0, x1) - hw))), min(W, int(np.ceil(max(x0, x1) + hw)) + 1)
    ya, yb = max(0, int(np.floor(min(y0, y1) - hw))), min(H, int(np.ceil(max(y0, y1) + hw)) + 1)
    if xb <= xa or yb <= ya:
        return m
    yy, xx = np.ogrid[ya:yb, xa:xb]
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        d2 = (xx - x0) ** 2 + (yy - y0) ** 2
    else:
        t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
        d2 = (xx - (x0 + t * dx)) ** 2 + (yy - (y0 + t * dy)) ** 2
    m[ya:yb, xa:xb] = d2 <= hw * hw
    return m


def mask_poly(pts):
    """Scanline polygon fill."""
    m = np.zeros((H, W), bool)
    pts = [(float(x), float(y)) for x, y in pts]
    if len(pts) < 3:
        return m
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(np.floor(min(ys)))), min(H - 1, int(np.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            xa, ya = pts[i]
            xb, yb = pts[(i + 1) % n]
            if (ya <= yc < yb) or (yb <= yc < ya):
                t = (yc - ya) / (yb - ya)
                xs.append(xa + t * (xb - xa))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            a0 = max(0, int(np.ceil(xs[i] - 0.5)))
            a1 = min(W, int(np.ceil(xs[i + 1] - 0.5)))
            if a1 > a0:
                m[y, a0:a1] = True
    return m


def mask_line(x0, y0, x1, y1, w=1):
    """Thick line mask."""
    m = np.zeros((H, W), bool)
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    ts = np.linspace(0, 1, n)
    hw = max(0.5, w / 2.0)
    for t in ts:
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        if w <= 1.2:
            xi, yi = int(round(x)), int(round(y))
            if 0 <= xi < W and 0 <= yi < H:
                m[yi, xi] = True
        else:
            m |= mask_disc(x, y, hw)
    return m


def paint(a, m, color):
    a[m] = np.array(color, np.uint8)
    z = getattr(a, "z", None)
    if z is not None:
        z[m] += 1.0


def blend(a, m, color, alpha):
    if alpha <= 0:
        return
    z = getattr(a, "z", None)
    if z is not None:
        z[m] += 0.35
    c = np.array(color, np.float32)
    sub = a[m].astype(np.float32)
    a[m] = np.clip(sub * (1 - alpha) + c * alpha, 0, 255).astype(np.uint8)


def edge_top(m):
    e = m.copy()
    e[1:] &= ~m[:-1]
    e[0] = m[0]
    return e


def edge_bottom(m):
    e = m.copy()
    e[:-1] &= ~m[1:]
    e[-1] = m[-1]
    return e


def edge_left(m):
    e = m.copy()
    e[:, 1:] &= ~m[:, :-1]
    e[:, 0] = m[:, 0]
    return e


def edge_right(m):
    e = m.copy()
    e[:, :-1] &= ~m[:, 1:]
    e[:, -1] = m[:, -1]
    return e


def outline(a, m, color, diag=False):
    """Paint a 1px ring just outside mask m."""
    grown = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)) + (((1, 1), (1, -1), (-1, 1), (-1, -1)) if diag else ()):
        g = np.zeros_like(m)
        ys = slice(max(0, dy), H + min(0, dy))
        yd = slice(max(0, -dy), H + min(0, -dy))
        xs = slice(max(0, dx), W + min(0, dx))
        xd = slice(max(0, -dx), W + min(0, -dx))
        g[yd, xd] = m[ys, xs]
        grown |= g
    paint(a, grown & ~m, color)


def shaded(a, m, base, hi=None, lo=None, hi_c=None, lo_c=None):
    paint(a, m, base)
    if hi_c is not None:
        paint(a, edge_top(m), hi_c)
    if lo_c is not None:
        paint(a, edge_bottom(m), lo_c)


def box(a, x0, y0, x1, y1, base, hi, lo, line_c=INK, r=0):
    m = mask_rrect(x0, y0, x1, y1, r) if r else mask_rect(x0, y0, x1, y1)
    paint(a, m, base)
    paint(a, edge_top(m), hi)
    paint(a, edge_left(m) & ~edge_top(m), hi)
    paint(a, edge_bottom(m), lo)
    paint(a, edge_right(m) & ~edge_bottom(m), lo)
    if line_c is not None:
        outline(a, m, line_c)
    return m


def vgrad(a, x0, y0, x1, y1, c_top, c_bot, steps=None, dither=True):
    x0, y0, x1, y1 = _clip(x0, y0, x1, y1)
    if x1 <= x0 or y1 <= y0:
        return
    c0 = np.array(c_top, np.float32)
    c1 = np.array(c_bot, np.float32)
    h = y1 - y0
    for y in range(y0, y1):
        t = (y - y0) / max(1, h - 1)
        c = c0 * (1 - t) + c1 * t
        a[y, x0:x1] = c.astype(np.uint8)
    if dither:
        # ordered dither to break banding
        yy, xx = np.mgrid[y0:y1, x0:x1]
        b = BAYER4[yy % 4, xx % 4]
        noise = ((b - 0.5) * 10).astype(np.int16)[..., None]
        a[y0:y1, x0:x1] = np.clip(a[y0:y1, x0:x1].astype(np.int16) + noise, 0, 255).astype(np.uint8)


def dither_fill(a, m, c1, c2, density):
    """Fill mask m with c1, sprinkling c2 at `density` (0..1) using a bayer pattern."""
    paint(a, m, c1)
    yy, xx = np.mgrid[0:H, 0:W]
    sel = m & (BAYER4[yy % 4, xx % 4] < density)
    paint(a, sel, c2)


def glow(a, cx, cy, r, color, strength=0.6, power=2.0):
    x0, y0, x1, y1 = _clip(cx - r, cy - r, cx + r, cy + r)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    f = np.clip(1 - d, 0, 1) ** power * strength
    sub = a[y0:y1, x0:x1].astype(np.float32)
    c = np.array(color, np.float32)
    a[y0:y1, x0:x1] = np.clip(sub + f[..., None] * c, 0, 255).astype(np.uint8)


def sparkle(a, x, y, r, color):
    m = mask_line(x - r, y, x + r, y, 1) | mask_line(x, y - r, x, y + r, 1)
    paint(a, m, color)


def blit(a, sprite, x, y, mask=None):
    """sprite: (h,w,3) uint8; mask optional (h,w) bool of opaque pixels."""
    sh, sw = sprite.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + sw), min(H, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - x, y0 - y
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
    if mask is None:
        a[y0:y1, x0:x1] = sprite[sy0:sy1, sx0:sx1]
    else:
        sub = mask[sy0:sy1, sx0:sx1]
        a[y0:y1, x0:x1][sub] = sprite[sy0:sy1, sx0:sx1][sub]


def upscale(a, k=SCALE):
    return np.repeat(np.repeat(np.asarray(a), k, axis=0), k, axis=1)


def finish(a, **kw):
    """Run the light pass. See light.py: scenes paint material, this makes the picture."""
    import light
    return light.finish(a, **kw)


def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    return t * t * (3 - 2 * t)


def clamp01(x):
    return max(0.0, min(1.0, x))

# ---------------------------------------------------------------- sprites with alpha
def relief(m, soft=2.5, cap=5.0, flat=0.0):
    """A height field for a silhouette: blurred mask scaled to `cap`, so the
    middle of a shape stands proud of its edge and the light pass can give it a
    round body, a rim and contact shadow instead of a flat cut-out."""
    a = box_blur(m.astype(np.float32), max(1, int(round(soft))), passes=2)
    mx = float(a.max())
    if mx <= 0:
        return a
    h = (a / mx) * cap
    if flat:
        h = np.maximum(h, m.astype(np.float32) * flat)
    return h.astype(np.float32)


def box_blur(a, r, passes=2):
    """Local box blur for sprite relief (kept here so px has no import cycle)."""
    if r < 1:
        return a
    k = 2 * r + 1
    out = np.asarray(a, np.float32)
    for _ in range(passes):
        for ax in (0, 1):
            pad = [(0, 0)] * out.ndim
            pad[ax] = (r + 1, r)
            p = np.pad(out, pad, mode="edge")
            cs = np.cumsum(p, axis=ax, dtype=np.float32)
            sl_hi = [slice(None)] * out.ndim
            sl_lo = [slice(None)] * out.ndim
            sl_hi[ax] = slice(k, None)
            sl_lo[ax] = slice(0, -k)
            out = (cs[tuple(sl_hi)] - cs[tuple(sl_lo)]) / float(k)
    return out


def blit_alpha(a, rgb, alpha, x, y, zh=None, part=None):
    """Composite an alpha sprite onto a Canvas and stamp its relief.

    rgb: (h, w, 3) uint8. alpha: (h, w) float 0..1 or bool. zh: optional
    (h, w) float height, stamped into the canvas height field with max(), so a
    sprite sits above what is already painted and is lit by the same light pass
    as the rest of the frame. This is the port the teeth needed: through a
    boolean mask they were invisible to the light pass.
    """
    rgb = np.asarray(rgb)
    al = np.asarray(alpha)
    if al.dtype == bool:
        al = al.astype(np.float32)
    sh, sw = rgb.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + sw), min(H, y + sh)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - x, y0 - y
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
    sub_a = al[sy0:sy1, sx0:sx1]
    if part is not None:
        sub_a = sub_a * part[sy0:sy1, sx0:sx1].astype(np.float32)
    if sub_a.max() <= 0:
        return
    dst = a[y0:y1, x0:x1]
    if sub_a.min() >= 0.999:
        dst[:] = rgb[sy0:sy1, sx0:sx1]
    else:
        src = rgb[sy0:sy1, sx0:sx1].astype(np.float32)
        cur = dst.astype(np.float32)
        w = sub_a[..., None]
        dst[:] = np.clip(cur * (1 - w) + src * w, 0, 255).astype(np.uint8)
    z = getattr(a, "z", None)
    if z is not None and zh is not None:
        sub_z = np.asarray(zh, np.float32)[sy0:sy1, sx0:sx1] * np.clip(sub_a, 0.0, 1.0)
        np.maximum(z[y0:y1, x0:x1], sub_z, out=z[y0:y1, x0:x1])

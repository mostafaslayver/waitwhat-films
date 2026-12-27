"""The shooting-range scene, 540x960, drawn with detail."""
import numpy as np
import px as P

HORIZON = 596
SUN = (470, 505)
TARGET = (430, 588)
GUN = (316, 604)          # rear top of the slide in the range view
MUZZLE = (352, 600)

# shooter skeleton
S_FEET = 944
S_HIP = 802
S_SHOULDER = 632
S_HEAD = (212, 588)


# ------------------------------------------------------------------ sky
def _grade(a):
    yy = np.linspace(1.04, 0.92, P.H)[:, None, None]
    xx = np.linspace(0.99, 1.03, P.W)[None, :, None]
    a[:] = np.clip(a.astype(np.float32) * yy * xx, 0, 255).astype(np.uint8)


def _sky(a, t):
    P.vgrad(a, 0, 0, P.W, 560, (30, 44, 78), (150, 112, 116), dither=True)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    band = np.clip(1 - np.abs(yy - 520) / 150.0, 0, 1) ** 2
    side = np.clip((xx - 60) / 480.0, 0, 1) ** 1.1
    w = (band * (0.25 + 0.75 * side))[..., None]
    a[:] = np.clip(a.astype(np.float32) * (1 - w) + np.array((236, 150, 96), np.float32) * w, 0, 255).astype(np.uint8)
    # sun glow
    P.glow(a, SUN[0], SUN[1], 300, (255, 176, 96), 0.42, 2.3)
    P.glow(a, SUN[0], SUN[1], 120, (255, 214, 150), 0.55, 2.0)
    P.paint(a, P.mask_disc(SUN[0], SUN[1], 34), (255, 232, 178))
    P.paint(a, P.mask_disc(SUN[0], SUN[1], 26), (255, 244, 208))
    # clouds: stacked pixel cumulus, lit from the low sun
    for i, (cy, cw, ch, sp, al) in enumerate((
            (232, 62, 26, 0.9, 0.40), (300, 96, 34, 0.6, 0.48), (360, 54, 22, 1.3, 0.36),
            (186, 44, 18, 0.7, 0.26), (410, 118, 30, 0.45, 0.42), (458, 70, 20, 0.35, 0.32))):
        cx = (t * sp * 6 + i * 173) % (P.W + 420) - 210
        _cloud(a, cx, cy, cw, ch, al)
    # a few birds crossing the bright band
    for i, (bx, by, sp, sc) in enumerate(((120, 268, 3.0, 1.0), (146, 258, 3.0, 0.8), (96, 282, 3.0, 0.7))):
        x = (bx + t * sp) % (P.W + 120) - 60
        y = by + np.sin(t * 1.7 + i) * 2
        P.paint(a, P.mask_line(x - 5 * sc, y - 2 * sc, x, y + 1 * sc, 1), (44, 40, 48))
        P.paint(a, P.mask_line(x, y + 1 * sc, x + 5 * sc, y - 2 * sc, 1), (44, 40, 48))


# ------------------------------------------------------------------ hills
def _shift(m, dy):
    out = np.zeros_like(m)
    if dy > 0:
        out[dy:, :] = m[:-dy, :]
    elif dy < 0:
        out[:dy, :] = m[-dy:, :]
    else:
        out = m.copy()
    return out


def _cloud(a, cx, cy, w, h, al):
    """Chunky pixel cumulus: stacked lobes, bright crown, warm shaded belly."""
    m = np.zeros((P.H, P.W), bool)
    lobes = [(0.0, 0.0, 0.46, 1.0), (-0.34, 0.26, 0.30, 0.60), (0.34, 0.24, 0.32, 0.64),
             (-0.16, -0.34, 0.28, 0.66), (0.18, -0.40, 0.24, 0.58), (0.52, 0.34, 0.20, 0.40),
             (-0.52, 0.32, 0.18, 0.38), (0.02, -0.52, 0.18, 0.34)]
    for fx, fy, fw, fh in lobes:
        m |= P.mask_ellipse(cx + fx * w, cy + fy * h, fw * w, fh * h * 0.9)
    m |= P.mask_rect(cx - 0.42 * w, cy, cx + 0.42 * w, cy + 0.34 * h)
    P.blend(a, m, (238, 206, 196), al)
    # lit crown, warm belly
    P.blend(a, P.edge_top(m) & m, (255, 236, 216), al * 0.95)
    P.blend(a, P.edge_top(_shift(m, 1)) & m, (250, 220, 200), al * 0.6)
    P.blend(a, P.edge_bottom(m) & m, (206, 150, 148), al * 0.75)
    P.blend(a, P.edge_bottom(_shift(m, -1)) & m, (222, 170, 162), al * 0.45)


def _hills(a, t):
    # far ridge
    P.paint(a, P.mask_poly([(0, 570), (70, 560), (150, 566), (230, 556), (320, 564), (410, 556), (480, 562), (540, 556),
                            (540, 600), (0, 600)]), (44, 52, 74))
    P.blend(a, P.mask_poly([(0, 578), (120, 572), (240, 578), (360, 570), (480, 576), (540, 572), (540, 600), (0, 600)]), (34, 40, 58), 0.5)
    # near ridge with trees
    P.paint(a, P.mask_poly([(0, 586), (80, 580), (170, 586), (260, 578), (350, 584), (450, 578), (540, 584),
                            (540, 604), (0, 604)]), (34, 40, 50))
    rng = np.random.RandomState(5)
    for i in range(34):
        x = rng.rand() * P.W
        h = 6 + rng.rand() * 12
        base = 582 + rng.rand() * 6
        P.paint(a, P.mask_ellipse(x, base - h, 3 + rng.rand() * 2.5, h * 0.75), (26, 32, 40))
    # haze over the ridge
    for i in range(18):
        P.blend(a, P.mask_rect(0, 560 + i, P.W, 561 + i), (240, 186, 150), 0.09 - i * 0.004)
    # berm behind the target
    m = P.mask_poly([(250, 604), (330, 588), (420, 596), (500, 590), (540, 594), (540, 626), (250, 626)])
    P.paint(a, m, (48, 50, 36))
    P.paint(a, P.edge_top(m), (68, 70, 48))
    P.blend(a, P.mask_poly([(250, 610), (330, 598), (420, 604), (540, 600), (540, 626), (250, 626)]), (38, 40, 30), 0.55)


# ------------------------------------------------------------------ field
def _field(a, t):
    P.vgrad(a, 0, 586, P.W, P.H, (86, 92, 58), (40, 46, 30), dither=True)
    # light falling off the horizon
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    k = np.clip((760 - yy) / 200.0, 0, 1) ** 1.6
    a[:] = np.clip(a.astype(np.float32) + (k[..., None] * np.array((30, 26, 8), np.float32)), 0, 255).astype(np.uint8)
    # mown lane down to the target
    lane = P.mask_poly([(300, 626), (500, 626), (540, 960), (200, 960)])
    P.blend(a, lane, (104, 108, 66), 0.18)
    # grass texture: short strokes, denser in the foreground
    rng = np.random.RandomState(9)
    for i in range(1400):
        u = rng.rand() ** 0.75
        y = int(600 + u * 360)
        x = int(rng.rand() * P.W)
        h = 1 + int(u * 7)
        lean = (rng.rand() - 0.5) * 0.5 + 0.25 * np.sin(t * 1.6 + i * 0.7)
        c = (58, 66, 38) if u < 0.4 else ((78, 88, 48) if u < 0.8 else (100, 112, 62))
        P.blade(a, x, y, h, c, lean)
    # foreground blades
    for i in range(180):
        x = int(rng.rand() * P.W)
        y = int(880 + rng.rand() * 80)
        h = 8 + int(rng.rand() * 14)
        lean = (rng.rand() - 0.5) * 0.8 + 0.35 * np.sin(t * 1.9 + i)
        P.blade(a, x, y, h, (46, 52, 30), lean)
        P.blade(a, x + 1, y, h - 2, (66, 74, 42), lean * 1.1)


# ------------------------------------------------------------------ target
def _target(a, t, hit_age=None, hole=False):
    tx, ty = TARGET
    # A-frame
    P.paint(a, P.mask_line(tx - 22, ty + 24, tx - 34, ty + 96, 5), (66, 46, 30))
    P.paint(a, P.mask_line(tx + 22, ty + 24, tx + 34, ty + 96, 5), (66, 46, 30))
    P.paint(a, P.mask_line(tx - 30, ty + 66, tx + 30, ty + 66, 3), (58, 40, 26))
    # backer board
    bm = P.mask_rect(tx - 32, ty - 40, tx + 32, ty + 28)
    P.paint(a, bm, (74, 60, 44))
    P.paint(a, P.edge_top(bm), (104, 86, 62))
    P.paint(a, P.edge_bottom(bm), (50, 40, 30))
    P.outline(a, bm, (16, 14, 16))
    # paper
    pm = P.mask_rect(tx - 27, ty - 35, tx + 27, ty + 22)
    P.paint(a, pm, (196, 188, 170))
    P.paint(a, P.edge_top(pm), (226, 218, 200))
    P.paint(a, P.edge_left(pm), (214, 206, 188))
    P.paint(a, P.edge_right(pm), (150, 142, 128))
    P.paint(a, P.edge_bottom(pm), (140, 132, 120))
    # rings
    for r, c in ((23, (176, 60, 52)), (19, (206, 198, 180)), (15, (176, 60, 52)), (11, (206, 198, 180)),
                 (7, (176, 60, 52)), (3, (48, 44, 44))):
        ring = P.mask_disc(tx, ty - 6, r) & ~P.mask_disc(tx, ty - 6, r - 1)
        P.paint(a, ring, c)
    # staple + paper edge shadow
    P.paint(a, P.mask_rect(tx - 4, ty - 35, tx + 4, ty - 32), (150, 150, 150))
    P.outline(a, pm, (24, 22, 24))
    if hole:
        hx, hy = tx + 3, ty - 9
        P.paint(a, P.mask_disc(hx, hy, 3.4), (18, 16, 18))
        P.paint(a, P.mask_disc(hx, hy, 5.2) & ~P.mask_disc(hx, hy, 3.4), (238, 232, 216))
        P.paint(a, P.mask_line(hx + 3, hy + 1, hx + 9, hy + 6, 2), (204, 196, 180))
        P.paint(a, P.mask_line(hx - 3, hy - 2, hx - 8, hy - 5, 1), (228, 220, 204))
    if hit_age is not None and 0 <= hit_age < 1.0:
        k = hit_age
        for i in range(14):
            ang = -1.3 + i * 0.19
            d = 8 + k * 34
            x = tx + np.cos(ang) * d
            y = ty - 6 + np.sin(ang) * d * 0.7
            P.blend(a, P.mask_disc(x, y, 2 + k * 4), (220, 202, 172), 0.42 * (1 - k))


def _bird(a, t, mode, prog=0.0):
    if mode == "perch":
        bx, by = TARGET[0] - 2, TARGET[1] - 44
        bob = 1 if (np.sin(t * 2.2) > 0.7) else 0
        body = P.mask_ellipse(bx, by + bob, 5.2, 4.0)
        P.paint(a, body, (30, 26, 34))
        P.paint(a, P.edge_top(body), (58, 52, 62))
        P.paint(a, P.mask_rect(bx + 4, by - 3 + bob, bx + 8, by + bob), (30, 26, 34))
        P.paint(a, P.mask_rect(bx + 8, by - 2 + bob, bx + 11, by + 2 + bob), (66, 54, 46))
        P.paint(a, P.mask_rect(bx + 6, by - 2 + bob, bx + 7, by - 1 + bob), (240, 236, 220))
        P.paint(a, P.mask_line(bx - 4, by + 4 + bob, bx - 6, by + 9 + bob, 2), (30, 26, 34))
    elif mode == "fly":
        k = prog
        bx = TARGET[0] - 2 - 90 * k + 12 * np.sin(k * 6)
        by = TARGET[1] - 44 - 80 * k - 24 * np.sin(k * 3)
        flap = 1 if (int(k * 24) % 2 == 0) else -1
        P.paint(a, P.mask_ellipse(bx, by, 4.6, 3.2), (30, 26, 34))
        P.paint(a, P.mask_line(bx, by, bx - 7, by - 5 * flap, 2), (30, 26, 34))
        P.paint(a, P.mask_line(bx, by, bx + 7, by - 5 * flap, 2), (30, 26, 34))


# ------------------------------------------------------------------ bench
def _bench(a, t):
    # foreground bench, left
    top = P.mask_rect(18, 826, 168, 842)
    P.paint(a, top, (92, 62, 38))
    P.paint(a, P.edge_top(top), (140, 96, 58))
    P.paint(a, P.edge_bottom(top), (60, 40, 24))
    P.outline(a, top, (16, 12, 10))
    for i in range(6):
        P.blend(a, P.mask_rect(18, 828 + i * 2, 168, 829 + i * 2), (120, 82, 48), 0.35)
    for x in (34, 148):
        leg = P.mask_rect(x, 842, x + 10, 944)
        P.paint(a, leg, (66, 44, 28))
        P.paint(a, P.edge_left(leg), (96, 64, 40))
        P.outline(a, leg, (14, 10, 8))
    # ammo box
    bx0, by0 = 42, 782
    bm = P.mask_rect(bx0, by0, bx0 + 74, by0 + 44)
    P.paint(a, bm, (60, 66, 50))
    P.paint(a, P.edge_top(bm), (92, 100, 74))
    P.paint(a, P.edge_bottom(bm), (38, 42, 32))
    P.outline(a, bm, (14, 16, 12))
    P.paint(a, P.mask_rect(bx0 + 8, by0 + 12, bx0 + 66, by0 + 18), (150, 138, 96))
    P.paint(a, P.mask_rect(bx0 + 8, by0 + 24, bx0 + 40, by0 + 30), (150, 138, 96))
    # loose rounds + spent cases on the bench
    for i, x in enumerate((122, 132, 142)):
        P.paint(a, P.mask_rect(x, 810, x + 4, 826), P.BRASS1)
        P.paint(a, P.mask_rect(x, 810, x + 1, 826), P.BRASS3)
        P.paint(a, P.mask_rect(x, 804, x + 4, 811), P.COPPER1)
        P.outline(a, P.mask_rect(x, 804, x + 4, 826), (18, 14, 10))
    for x in (104, 112):
        c = P.mask_rect(x, 816, x + 10, 826)
        P.paint(a, c, P.BRASS0)
        P.paint(a, P.edge_top(c), P.BRASS1)
        P.outline(a, c, (18, 14, 10))


# ------------------------------------------------------------------ shooter
def _shadow(a, t):
    """Long low-sun shadows cast left across the grass."""
    sm = P.mask_poly([(196, 900), (300, 900), (188, 962), (60, 962)])
    P.blend(a, sm, (26, 40, 22), 0.30)
    sm2 = P.mask_poly([(276, 892), (318, 892), (250, 962), (170, 962)])
    P.blend(a, sm2, (26, 40, 22), 0.18)
    tx, ty = TARGET
    tm = P.mask_poly([(tx - 30, ty + 96), (tx + 34, ty + 96), (tx - 20, ty + 120), (tx - 96, ty + 120)])
    P.blend(a, tm, (26, 40, 22), 0.22)


def _shooter(a, t, recoil=0.0, trigger=0.0):
    """Backlit profile figure: one silhouette, tonal materials, no interior outlines."""
    r = recoil
    br = np.sin(t * 1.25) * 1.0 + np.sin(t * 0.43) * 0.6
    hx, hy = S_HEAD[0] + br * 0.4 - 7.0 * r, S_HEAD[1] + br * 0.4 - 2.0 * r
    hip = S_HIP + br * 0.3
    sho = S_SHOULDER + br * 0.4 - 2.0 * r
    sx_off = -5.0 * r          # shoulders driven back by the recoil
    hx_off = -2.0 * r
    JEAN, SHIRT, SKIN, CLOTH = (34, 42, 58), (40, 50, 66), (96, 62, 44), (44, 56, 72)
    RIM = (255, 198, 134)

    P.blend(a, P.mask_ellipse(214, 950, 106, 14), (16, 18, 12), 0.45)

    # ---- geometry
    legs = P.mask_poly([(184, hip - 14), (252, hip - 14), (276, 928), (238, 928)]) & ~P.mask_poly([(210, hip - 14), (218, hip - 14), (222, 928), (214, 928)])
    back_leg = P.mask_poly([(184, hip - 14), (212, hip - 14), (204, 928), (172, 928)])
    b1 = P.mask_rrect(166, 916, 226, 946, 6) | P.mask_poly([(206, 916), (232, 938), (232, 946), (200, 946)])
    b2 = P.mask_rrect(230, 916, 292, 946, 6) | P.mask_poly([(272, 916), (298, 938), (298, 946), (266, 946)])
    soles = P.mask_rect(164, 944, 234, 950) | P.mask_rect(228, 944, 300, 950)
    boots = b1 | b2 | soles
    torso = P.mask_poly([(186 + sx_off, sho + 10), (244 + sx_off, sho - 4), (254, hip - 2), (174, hip - 2)])
    neck = P.mask_poly([(hx - 7, hy + 18), (hx + 9, hy + 20), (hx + 12 + sx_off, sho + 4), (hx - 9 + sx_off, sho + 4)])
    head = P.mask_ellipse(hx, hy + 8, 16, 19)
    head |= P.mask_poly([(hx + 12, hy + 2), (hx + 19, hy + 9), (hx + 12, hy + 12)])      # nose
    head |= P.mask_poly([(hx + 10, hy + 18), (hx + 15, hy + 22), (hx + 9, hy + 25)])      # chin
    head |= P.mask_poly([(hx + 8, hy + 14), (hx + 14, hy + 16), (hx + 8, hy + 18)])       # lip
    cap = P.mask_ellipse(hx - 1, hy - 8, 17, 11)
    brim = P.mask_poly([(hx + 3, hy - 8), (hx + 28, hy - 5), (hx + 31, hy + 1), (hx + 3, hy - 2)])
    muff = P.mask_ellipse(hx - 11, hy + 7, 9, 11)
    band = P.mask_line(hx - 17, hy - 8, hx + 3, hy - 16, 3)
    # arms: shoulder -> elbow -> wrist, as one bent limb
    gx, gy = 330, 620 - 8 * r
    far = P.mask_line(204 + sx_off, sho + 12, 262 + sx_off * 0.6, 664 - 9 * r, 13) | P.mask_line(262 + sx_off * 0.6, 664 - 9 * r, gx - 8, gy + 6, 10)
    near = P.mask_line(242 + sx_off, sho + 8, 274 + sx_off * 0.6, 660 - 11 * r, 15) | P.mask_line(274 + sx_off * 0.6, 660 - 11 * r, gx + 2, gy + 14, 12)
    palm = P.mask_rrect(gx - 15, gy - 6, gx + 4, gy + 27, 7)
    fingers = P.mask_rect(gx - 3, gy + 1, gx + 19, gy + 8) | P.mask_rect(gx - 3, gy + 10, gx + 19, gy + 17) | P.mask_rect(gx - 3, gy + 19, gx + 17, gy + 25)
    sup = P.mask_rrect(gx - 10, gy + 24, gx + 15, gy + 38, 6)
    thumb = P.mask_line(gx - 13, gy + 2, gx - 3, gy + 15, 6)

    fig = legs | boots | torso | neck | head | cap | brim | muff | band | far | near | palm | fingers | sup | thumb
    # ---- paint materials (no interior outlines)
    P.paint(a, fig, SHIRT)
    P.paint(a, legs, JEAN)
    P.paint(a, back_leg, (26, 32, 46))
    P.paint(a, boots, (26, 24, 28))
    P.paint(a, neck, SKIN)
    P.paint(a, head, SKIN)
    P.paint(a, cap | brim, CLOTH)
    P.paint(a, muff | band, (32, 36, 44))
    P.paint(a, far, (34, 42, 56))
    P.paint(a, palm | fingers | thumb, SKIN)
    P.paint(a, sup, (74, 46, 34))
    P.paint(a, P.edge_bottom(sup) & sup, (54, 34, 26))
    # ---- tonal shading inside the figure
    P.paint(a, P.edge_bottom(fig) & fig, (22, 26, 38))
    # elbow crease and sleeve cuff so the bent arm reads as a limb, not a bar
    P.blend(a, P.mask_disc(274 + sx_off * 0.6, 660 - 11 * r, 9) & near, (28, 36, 50), 0.75)
    P.blend(a, P.mask_disc(268 + sx_off * 0.6, 646 - 11 * r, 5) & near, (58, 70, 90), 0.45)
    P.blend(a, P.mask_line(300 + sx_off * 0.3, 640 - 6 * r, 306 + sx_off * 0.3, 652 - 6 * r, 3) & near, (26, 32, 44), 0.8)
    P.blend(a, P.mask_rect(196 + sx_off, 612 - 2 * r, 214 + sx_off, 618 - 2 * r) & torso, (54, 66, 86), 0.35)
    P.paint(a, P.edge_left(fig) & fig, (20, 24, 34))
    # shirt folds
    for (x0, y0, x1, y1) in ((204, 686, 212, 782), (232, 678, 240, 758), (188, 726, 194, 792)):
        P.blend(a, P.mask_line(x0, y0, x1, y1, 2) & torso, (26, 32, 46), 0.7)
    # arm separation: shade under the near arm
    P.blend(a, P.mask_line(246 + sx_off, sho + 18, 276 + sx_off * 0.6, 664 - 9 * r, 3), (26, 32, 46), 0.55)
    # sleeve edge + forearm skin split
    sleeve_end = (274 + sx_off * 0.6 + (gx + 2 - 274 - sx_off * 0.6) * 0.42, 660 - 11 * r + (gy + 14 - (660 - 11 * r)) * 0.42)
    P.blend(a, P.mask_line(sleeve_end[0] - 8, sleeve_end[1] + 2, sleeve_end[0] + 8, sleeve_end[1] - 4, 3), (74, 88, 108), 0.8)
    # face: eye, brow, cheek, jaw shade
    P.paint(a, P.mask_rect(hx + 6, hy + 2, hx + 12, hy + 5), (32, 20, 18))
    P.paint(a, P.mask_rect(hx + 9, hy + 3, hx + 10, hy + 4), (168, 122, 92))
    P.paint(a, P.mask_rect(hx + 5, hy - 2, hx + 13, hy), (46, 30, 22))
    P.blend(a, P.mask_rect(hx + 2, hy - 4, hx + 13, hy + 1), (34, 22, 18), 0.45)
    P.blend(a, P.mask_ellipse(hx + 4, hy + 13, 8, 6), (72, 46, 34), 0.45)
    P.blend(a, P.mask_rect(hx + 11, hy + 15, hx + 15, hy + 16), (56, 34, 26), 0.8)
    # cap seams + button
    P.paint(a, P.mask_rect(hx - 3, hy - 17, hx + 1, hy - 14), (66, 80, 98))
    P.blend(a, P.mask_line(hx - 10, hy - 14, hx - 6, hy - 2, 1) & cap, (34, 44, 58), 0.8)
    P.blend(a, P.mask_line(hx + 2, hy - 15, hx + 1, hy - 3, 1) & cap, (34, 44, 58), 0.8)
    # belt
    P.paint(a, P.mask_rect(176, hip - 20, 252, hip - 8) & fig, (24, 22, 26))
    P.paint(a, P.mask_rect(202, hip - 18, 218, hip - 10) & fig, (126, 104, 60))
    # jeans creases
    for (x0, y0, x1, y1) in ((240, 848, 252, 920), (196, 856, 204, 918), (228, 812, 240, 838)):
        P.blend(a, P.mask_line(x0, y0, x1, y1, 2) & legs, (18, 22, 32), 0.6)
    # ---- one outline around the whole silhouette
    P.outline(a, fig, (8, 8, 12))
    # ---- warm rim light on the sun side
    rim = (P.edge_right(fig) & fig)
    P.blend(a, rim, RIM, 0.62)
    P.blend(a, (P.edge_top(fig) & fig) & (cap | brim | head), (255, 216, 164), 0.42)
    P.blend(a, (P.edge_right(palm | fingers) & (palm | fingers)), RIM, 0.5)
    return (gx, gy)


def _pistol(a, t, recoil=0.0):
    """Side view pistol, pointing right. Origin = rear top of the slide."""
    r = recoil
    ox, oy = GUN[0], GUN[1] - 8 * r
    ang = np.radians(-9 * r)
    ca, sa = np.cos(ang), np.sin(ang)

    def T(x, y):
        return (ox + (x * ca - y * sa), oy + (x * sa + y * ca))

    def poly(pts, c, line=(10, 12, 16)):
        m = P.mask_poly([T(*p) for p in pts])
        P.paint(a, m, c)
        if line:
            P.outline(a, m, line)
        return m

    # slide: 44 long, 15 tall
    poly([(0, -15), (43, -15), (45, -11), (45, 0), (0, 0)], P.GUN1)
    P.paint(a, P.mask_poly([T(1, -15), T(43, -15), T(43, -12), T(1, -12)]), P.GUN3)
    P.paint(a, P.mask_poly([T(1, -12), T(42, -12), T(42, -10), T(1, -10)]), P.GUN2)
    # serrations
    for i in range(5):
        x = 4 + i * 4
        P.paint(a, P.mask_poly([T(x, -13), T(x + 2, -13), T(x + 2, -1), T(x, -1)]), (34, 40, 50))
    # ejection port
    P.paint(a, P.mask_poly([T(14, -13), T(28, -13), T(28, -7), T(14, -7)]), (22, 26, 34))
    # front + rear sight
    P.paint(a, P.mask_poly([T(38, -18), T(41, -18), T(41, -15), T(38, -15)]), P.GUN2)
    P.paint(a, P.mask_poly([T(0, -18), T(4, -18), T(4, -15), T(0, -15)]), P.GUN2)
    # frame
    poly([(0, 0), (38, 0), (38, 5), (26, 5), (26, 9), (14, 9), (14, 5), (0, 5)], P.GUN0)
    # grip
    poly([(2, 5), (18, 5), (22, 38), (6, 38)], (54, 46, 40))
    P.paint(a, P.mask_poly([T(4, 7), T(16, 7), T(20, 36), T(8, 36)]), (72, 62, 52))
    for i in range(4):
        P.paint(a, P.mask_poly([T(6, 11 + i * 6), T(18, 11 + i * 6), T(18, 13 + i * 6), T(6, 13 + i * 6)]), (58, 50, 42))
    # trigger guard + trigger
    P.paint(a, P.mask_line(*T(15, 6), *T(17, 16), 2), P.GUN1)
    P.paint(a, P.mask_line(*T(17, 16), *T(28, 16), 2), P.GUN1)
    P.paint(a, P.mask_line(*T(28, 16), *T(30, 6), 2), P.GUN1)
    P.paint(a, P.mask_rect(int(T(19, 7)[0]), int(T(19, 7)[1]), int(T(21, 13)[0]), int(T(21, 13)[1])), P.STEEL1)
    # muzzle
    P.paint(a, P.mask_rect(int(T(43, -13)[0]), int(T(43, -13)[1]), int(T(45, -2)[0]), int(T(45, -2)[1])), (18, 20, 26))
    return T(46, -7)


def draw(t, st=None):
    st = st or {}
    a = P.canvas((12, 14, 20))
    _sky(a, t)
    _hills(a, t)
    _field(a, t)
    _target(a, t, st.get("hit_age"), st.get("hole", False))
    bird = st.get("bird", ("perch", 0.0))
    _bird(a, t, bird[0], bird[1])
    recoil = st.get("recoil", 0.0)
    _shadow(a, t)
    hand = _shooter(a, t, recoil, st.get("trigger", 0.0))
    muz = _pistol(a, t, recoil)
    fl = st.get("flash", 0.0)
    if fl > 0.001:
        mx, my = muz[0] + 2, muz[1]
        P.glow(a, mx, my, 108 * fl, (255, 184, 86), 0.80 * fl, 1.6)
        P.glow(a, mx, my, 48 * fl, (255, 236, 186), 0.95 * fl, 1.4)
        r = 20 * fl
        star = P.mask_poly([(mx, my - r), (mx + r * 0.5, my - r * 0.3), (mx + r * 1.8, my), (mx + r * 0.5, my + r * 0.3),
                            (mx, my + r), (mx - r * 0.5, my + r * 0.3), (mx - r * 0.9, my), (mx - r * 0.5, my - r * 0.3)])
        P.paint(a, star, (255, 238, 182))
        P.paint(a, P.mask_poly([(mx, my - r * 0.45), (mx + r * 1.1, my), (mx, my + r * 0.45), (mx - r * 0.3, my)]), (255, 252, 238))
        P.glow(a, hand[0] - 14, hand[1], 56, (255, 170, 90), 0.35 * fl, 2.0)
    sm = st.get("smoke", 0.0)
    if sm > 0:
        for i in range(22):
            k = sm - i * 0.04
            if k <= 0:
                continue
            x = muz[0] + 6 + k * 90 + np.sin(i * 2.1) * 8
            y = muz[1] - 6 - k * 40 - i * 2.4 + np.sin(i * 1.7 + k * 4) * 5
            P.blend(a, P.mask_disc(x, y, 4 + k * 14), (214, 208, 200), 0.26 * max(0, 1 - k))
    ct = st.get("case_age")
    if ct is not None and 0 <= ct < 1.6:
        cx = GUN[0] + 12 + ct * 64
        cy = GUN[1] - 18 - (ct * 140 - 0.5 * 320 * ct * ct)
        if cy < 950:
            rot = ct * 7
            for i in range(5):
                t2 = (i / 4.0 - 0.5) * 8
                x = cx + np.cos(rot) * t2
                y = cy + np.sin(rot) * t2
                P.paint(a, P.mask_rect(x - 2, y - 2, x + 2, y + 2), P.BRASS2 if i % 2 else P.BRASS1)
            P.outline(a, P.mask_rect(cx - 5, cy - 3, cx + 5, cy + 3), (16, 12, 10))
    _bench(a, t)
    _grade(a)
    return a

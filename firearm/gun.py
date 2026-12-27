"""Cutaway of a hammer-fired, locked-breech pistol at 540x960, plus zoom panels."""
import numpy as np
from PIL import Image
import px as P

# ---- geometry (2x the v1 layout) --------------------------------------------
SLIDE_TOP, SLIDE_BOT = 392, 492
BARREL_TOP, BARREL_BOT = 404, 452
BORE_Y, BORE_R = 428, 12
SLIDE_X0, MUZZLE_X = 80, 420
CHAMBER_X0, CHAMBER_X1 = 124, 212
CASE_L, BULLET_L, CASE_R = 46, 38, 12
GRIP_TOP, GRIP_BOT = 496, 752

STEEL_D = (44, 52, 66)
STEEL_M = (62, 72, 88)
STEEL_L = (92, 106, 126)
STEEL_H = (146, 162, 182)
STEEL_X = (196, 210, 226)


def _grade(a):
    """Soft top light + warm right side, to give flat fills some depth."""
    yy = np.linspace(1.06, 0.88, P.H)[:, None, None]
    xx = np.linspace(0.97, 1.05, P.W)[None, :, None]
    a[:] = np.clip(a.astype(np.float32) * yy * xx, 0, 255).astype(np.uint8)


def _vgrad_on(a, m, c_top, c_bot, alpha=0.6):
    """Give a part a real top-to-bottom form gradient instead of a flat fill."""
    ys, xs = np.where(m)
    if len(ys) == 0:
        return
    y0, y1 = int(ys.min()), int(ys.max())
    t = np.clip((np.arange(P.H) - y0) / max(1.0, (y1 - y0)), 0, 1)[:, None, None]
    ct = np.array(c_top, np.float32)
    cb = np.array(c_bot, np.float32)
    grad = np.broadcast_to(ct * (1 - t) + cb * t, (P.H, P.W, 3))
    a[m] = np.clip(a[m].astype(np.float32) * (1 - alpha) + grad[m] * alpha, 0, 255).astype(np.uint8)


def hatch(a, m, color=(120, 136, 158), step=8, alpha=0.22):
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, m & (((xx + yy) % step) == 0), color, alpha)


def _bg(a, t, glow_at=None, glow_amt=0.0):
    a[:] = np.array((16, 20, 28), np.uint8)
    for x in range(0, P.W, 36):
        P.blend(a, P.mask_rect(x, 0, x + 1, P.H), (28, 36, 48), 0.5)
    for y in range(0, P.H, 36):
        P.blend(a, P.mask_rect(0, y, P.W, y + 1), (28, 36, 48), 0.5)
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    d = np.sqrt(((xx - 270) / 400.0) ** 2 + ((yy - 540) / 620.0) ** 2)
    a[:] = np.clip(a.astype(np.float32) * (1.0 - 0.42 * np.clip(d, 0, 1)[..., None]), 0, 255).astype(np.uint8)
    if glow_at is not None and glow_amt > 0:
        P.glow(a, glow_at[0], glow_at[1], 190, (255, 168, 78), 0.30 * glow_amt, 2.2)


def _dust(a, t, n=40):
    for i in range(n):
        x = (i * 47 + t * (6 + i % 5)) % P.W
        y = (i * 83 + 60 + np.sin(t * 0.8 + i) * 16) % P.H
        P.blend(a, P.mask_rect(x, y, x + 1, y + 1), (150, 165, 185), 0.18)


def _metal(a, m, base=STEEL_M, hi=STEEL_H, lo=STEEL_D, edge=(10, 12, 18), line=True):
    P.paint(a, m, base)
    P.paint(a, P.edge_top(m), hi)
    P.paint(a, P.edge_bottom(m), lo)
    if line:
        P.outline(a, m, edge)


def _grain(a, x, y, s, lit=False, seed=0):
    """A single propellant flake: irregular disc, lit top edge, dark rim."""
    r = max(2.0, s * 0.5)
    m = P.mask_disc(x, y, r)
    m |= P.mask_disc(x + r * 0.45, y - r * 0.35, r * 0.6)
    m |= P.mask_disc(x - r * 0.4, y + r * 0.3, r * 0.55)
    base = (168, 112, 58) if lit else (104, 84, 58)
    P.paint(a, m, base)
    P.paint(a, P.edge_top(m), (226, 168, 96) if lit else (146, 122, 86))
    P.paint(a, P.edge_bottom(m), (86, 56, 30) if lit else (62, 48, 34))
    P.outline(a, m, (26, 20, 16))
    if lit:
        P.glow(a, x, y, r * 2.2, (255, 170, 70), 0.30, 1.9)
    return m


def _screw(a, x, y, r=5):
    P.paint(a, P.mask_disc(x, y, r), STEEL_L)
    P.paint(a, P.mask_disc(x, y, r) & ~P.mask_disc(x, y, r - 1), STEEL_D)
    P.paint(a, P.mask_disc(x - 1, y - 1, r - 2), STEEL_H)
    P.paint(a, P.mask_rect(x - r + 2, y, x + r - 2, y + 1), STEEL_D)


def _hand(a, t, ghost=False):
    """Right hand on the pistol, seen from the gun's right side.

    One silhouette: palm, thumb, index finger into the trigger guard and the
    three fingers wrapping the front strap are filled as a single mass, so the
    only internal lines are creases and shading. Light from the upper left."""
    G = (120, 150, 180)
    SD, SS, SM, SL, SH = (92, 50, 34), (136, 82, 54), (176, 114, 80), (212, 152, 114), (246, 200, 164)
    NM, NH, NC = (224, 188, 174), (252, 236, 226), (170, 124, 106)
    EDGE = (16, 11, 12)

    palm = P.mask_poly([(4, 806), (0, 712), (10, 636), (28, 576), (56, 534),
                        (90, 510), (128, 500), (158, 514), (154, 556), (146, 616),
                        (138, 676), (134, 736), (118, 792), (76, 814), (34, 818)])
    wrist = P.mask_poly([(8, 866), (6, 806), (76, 800), (104, 830), (108, 866)])
    sleeve = P.mask_poly([(0, 960), (4, 846), (110, 842), (124, 960)])
    thumb = P.mask_poly([(52, 556), (66, 524), (92, 504), (124, 494), (158, 490),
                         (172, 498), (166, 514), (136, 516), (108, 530), (82, 548), (64, 574)])
    idx = P.mask_poly([(96, 496), (150, 492), (196, 494), (216, 502), (222, 518),
                       (210, 528), (186, 526), (150, 528), (100, 528)])
    FING = []
    for fy, fx in ((564, 142), (606, 138), (648, 134)):
        f = P.mask_poly([(fx - 56, fy - 3), (fx + 22, fy), (fx + 36, fy + 13),
                         (fx + 24, fy + 28), (fx - 56, fy + 26)])
        f |= P.mask_disc(fx + 20, fy + 14, 14)
        FING.append((f, fy, fx))

    mass = palm | wrist | thumb | idx
    for f, _, _ in FING:
        mass |= f

    if ghost:
        P.outline(a, mass, G)
        return

    # ---- sleeve ---------------------------------------------------------
    P.paint(a, sleeve, (44, 56, 70))
    P.paint(a, P.edge_top(sleeve), (82, 98, 118))
    P.paint(a, P.edge_bottom(sleeve), (24, 32, 44))
    P.outline(a, sleeve, (10, 10, 14))
    P.paint(a, P.mask_rect(4, 848, 116, 860), (62, 76, 96))
    P.blend(a, P.mask_rect(6, 862, 118, 890), (32, 42, 56), 0.5)

    # ---- one skin mass, then a form gradient across it ------------------
    P.paint(a, mass, SM)
    for i in range(14):
        k = i / 13.0
        band = P.mask_poly([(0 + 12 * k, 880), (0 + 12 * k, 488), (14 + 12 * k, 488), (14 + 12 * k, 880)]) & mass
        col = SH if k < 0.13 else (SL if k < 0.30 else (SM if k < 0.56 else (SS if k < 0.82 else SD)))
        P.blend(a, band, col, 0.45)
    P.paint(a, P.edge_left(mass) & mass, SL)
    P.paint(a, P.edge_bottom(mass) & mass, SS)
    P.blend(a, P.mask_poly([(14, 700), (20, 630), (40, 584), (72, 550), (104, 530),
                            (98, 596), (86, 660), (70, 706), (42, 716)]), SL, 0.26)
    P.blend(a, P.mask_poly([(110, 780), (122, 700), (130, 630), (144, 552), (148, 512),
                            (138, 590), (128, 664), (120, 730)]), SS, 0.34)
    P.outline(a, mass, EDGE)

    # ---- tendons, soft, from the wrist to the knuckles ------------------
    for i, (x0, x1) in enumerate(((14, 84), (24, 94), (36, 102))):
        y1 = 566 + i * 34
        P.blend(a, P.mask_line(x0, 796 - i * 6, x1, y1, 3) & mass, SH, 0.10)
        P.blend(a, P.mask_line(x0 + 3, 799 - i * 6, x1 + 3, y1 + 4, 2) & mass, SS, 0.20)
    P.blend(a, P.mask_ellipse(28, 774, 30, 26) & mass, SH, 0.18)

    # ---- creases: thumb web, thumb joint, finger joints -----------------
    P.blend(a, P.mask_line(56, 566, 82, 548, 3) & mass, SD, 0.50)
    P.blend(a, P.mask_line(58, 570, 84, 552, 1) & mass, SH, 0.26)
    P.blend(a, P.mask_line(92, 508, 96, 530, 2) & mass, SD, 0.42)
    P.blend(a, P.mask_ellipse(106, 514, 15, 7) & mass, SH, 0.30)
    P.blend(a, P.mask_line(150, 496, 152, 526, 2) & mass, SD, 0.46)
    P.blend(a, P.mask_line(184, 498, 186, 524, 2) & mass, SD, 0.42)
    # each finger is a tube: lit top, shadowed underside, dark crease between
    for f, fy, fx in FING:
        P.blend(a, P.mask_rect(fx - 56, fy - 2, fx + 34, fy + 7) & mass, SH, 0.34)
        P.blend(a, P.mask_rect(fx - 56, fy + 17, fx + 32, fy + 27) & mass, SD, 0.46)
        P.blend(a, P.mask_ellipse(fx + 20, fy + 10, 16, 7) & mass, SH, 0.34)
        P.blend(a, P.mask_ellipse(fx + 22, fy + 20, 14, 5) & mass, SD, 0.34)
        # crease above the finger, and the fold where it leaves the palm
        P.blend(a, P.mask_rect(fx - 56, fy - 4, fx + 20, fy - 1) & mass, SD, 0.60)
        P.blend(a, P.mask_rect(fx - 56, fy - 6, fx + 20, fy - 4) & mass, SH, 0.28)
        P.blend(a, P.mask_line(fx + 4, fy - 1, fx + 6, fy + 24, 2) & mass, SD, 0.34)
        # shadow the tip drops on the grip
        P.blend(a, P.mask_ellipse(fx + 30, fy + 30, 12, 5) & mass, SD, 0.30)

    # ---- nails: thumb, and the index fingertip --------------------------
    P.blend(a, P.mask_line(104, 500, 108, 522, 2) & mass, SD, 0.40)
    P.blend(a, P.mask_ellipse(140, 502, 16, 8) & mass, SH, 0.30)
    P.blend(a, P.mask_rect(100, 518, 168, 524) & mass, SD, 0.30)
    tn = P.mask_poly([(150, 494), (164, 492), (170, 500), (166, 511), (152, 512), (147, 503)]) & mass
    P.paint(a, tn, (198, 158, 142))
    P.paint(a, P.mask_ellipse(157, 499, 6, 3) & tn, (228, 202, 188))
    P.blend(a, P.edge_bottom(tn) & tn, (150, 106, 92), 0.5)
    P.blend(a, P.edge_bottom(tn) & tn, NC, 0.5)
    P.outline(a, tn, (120, 84, 74))

    # ---- knuckle ridge along the top of the finger row, and the wrist hollow
    P.blend(a, P.mask_poly([(70, 552), (120, 540), (150, 548), (148, 566), (100, 566)]), SH, 0.22)
    P.blend(a, P.mask_poly([(20, 800), (60, 786), (104, 792), (100, 812), (48, 820)]), SS, 0.26)
    # ---- warm rim from the chamber --------------------------------------
    P.blend(a, P.edge_top(mass), (255, 198, 142), 0.20)


def draw_gun(t, st):
    a = P.canvas((16, 20, 28))
    trig = st.get("trigger", 0.0)
    ham = st.get("hammer", 0.0)
    pin = st.get("pin", 0.0)
    primer = st.get("primer", 0.0)
    burn = st.get("burn", 0.0)
    gas = st.get("gas", 0.0)
    bulge = st.get("bulge", 0.0)
    bx = st.get("bullet_x", 0.0)
    slide = st.get("slide_x", 0.0)
    drop = st.get("barrel_drop", 0.0)
    case_mode = st.get("case_mode", "loaded")
    round_in = st.get("round_in", 1.0)
    mag = st.get("mag", 6)
    flash = st.get("flash", 0.0)
    smoke = st.get("smoke", 0.0)
    hand_a = st.get("hand_alpha", 1.0)
    blast = st.get("blast", 0.0)
    by = BORE_Y + drop
    _bg(a, t, (CHAMBER_X1, by), min(1.0, gas * 1.3 + flash))
    _dust(a, t)

    # ---- recoil spring (coils compress as the slide comes back)
    sx0, sx1 = 250, MUZZLE_X - 14 - slide
    if sx1 > sx0 + 12:
        P.paint(a, P.mask_rect(sx0, BARREL_BOT + 12, sx1, BARREL_BOT + 16), STEEL_M)
        n = 18
        for i in range(n + 1):
            x = sx0 + i * (sx1 - sx0) / n
            w = max(2.0, (sx1 - sx0) / n * 0.62)
            ring = P.mask_ellipse(x, BARREL_BOT + 14, w, 11) & ~P.mask_ellipse(x, BARREL_BOT + 14, max(1.0, w - 3), 8)
            P.paint(a, ring, STEEL_L)
            P.blend(a, P.edge_top(ring), STEEL_X, 0.8)
            P.blend(a, P.edge_bottom(ring), STEEL_D, 0.8)
        P.paint(a, P.mask_rect(sx0 - 6, BARREL_BOT + 2, sx0 + 2, BARREL_BOT + 26), STEEL_M)
        P.paint(a, P.edge_top(P.mask_rect(sx0 - 6, BARREL_BOT + 2, sx0 + 2, BARREL_BOT + 26)), STEEL_H)

    # ---- barrel
    bar = P.mask_rect(112 - slide, BARREL_TOP + drop, MUZZLE_X, BARREL_BOT + drop)
    _metal(a, bar, STEEL_M, STEEL_L, STEEL_D)
    # chamber hood + shoulder
    hood = P.mask_rect(112 - slide, BARREL_TOP + drop, 224 - slide, BARREL_BOT + drop)
    P.paint(a, hood, STEEL_L)
    P.paint(a, P.edge_top(hood), STEEL_H)
    bore = P.mask_rect(112 - slide, by - BORE_R, MUZZLE_X, by + BORE_R)
    P.paint(a, bore, (18, 22, 30))
    P.paint(a, P.mask_rect(112 - slide, by - BORE_R, MUZZLE_X, by - BORE_R + 2), (44, 52, 66))
    cham = P.mask_rect(CHAMBER_X0 - slide, by - CASE_R - 2, CHAMBER_X1 - slide, by + CASE_R + 2)
    P.paint(a, cham, (22, 26, 34))
    # locking lugs
    for i in range(3):
        lx = 236 + i * 24
        lug = P.mask_rect(lx - slide, BARREL_TOP + drop, lx + 16 - slide, BARREL_TOP + drop + 14)
        P.paint(a, lug, STEEL_L)
        P.paint(a, P.edge_top(lug), STEEL_X)
        P.paint(a, P.edge_bottom(lug), STEEL_D)
        P.outline(a, lug, (10, 12, 18))

    if st.get("lock_glow", 0.0) > 0.01:
        g = st["lock_glow"]
        for i in range(3):
            lx = 236 + i * 24 - slide
            P.glow(a, lx + 8, BARREL_TOP + drop + 7, 30, (255, 214, 120), 0.45 * g, 1.8)
            P.outline(a, P.mask_rect(lx, BARREL_TOP + drop, lx + 16, BARREL_TOP + drop + 14), (252, 220, 140))
            P.outline(a, P.mask_rect(lx, SLIDE_TOP + 4, lx + 16, SLIDE_TOP + 12), (252, 220, 140))

    # ---- gas in the bore
    if gas > 0.02:
        gx0 = CHAMBER_X0 + CASE_L - slide
        gx1 = min(MUZZLE_X, gx0 + max(0, bx) - BULLET_L + 8)
        if gx1 > gx0:
            P.blend(a, P.mask_rect(gx0, by - BORE_R + 2, gx1, by + BORE_R - 2), P.GAS0, 0.10 + 0.14 * min(1, gas))
            for i in range(14):
                px3 = gx0 + (i * 23 + t * 60) % max(1, int(gx1 - gx0))
                P.blend(a, P.mask_disc(px3, by + np.sin(i * 1.7 + t * 5) * 7, 5), P.GAS1, 0.30 * min(1, gas))
            for i in range(10):
                px2 = gx0 + (i * 19 + t * 44) % max(1, int(gx1 - gx0))
                P.blend(a, P.mask_disc(px2, by + np.sin(i + t * 3) * 5, 2.4), P.GAS1, 0.45 * min(1, gas))

    # ---- slide shell
    outer = P.mask_rect(SLIDE_X0 - slide, SLIDE_TOP, MUZZLE_X, SLIDE_BOT)
    window = P.mask_rect(112 - slide, SLIDE_TOP + 15, MUZZLE_X - 4, SLIDE_BOT - 17)
    sl = outer & ~window
    sl &= ~P.mask_rect(146 - slide, SLIDE_TOP, 214 - slide, SLIDE_TOP + 10)   # ejection port
    _metal(a, sl, STEEL_M, STEEL_L, STEEL_D)
    _vgrad_on(a, sl, (128, 144, 166), (40, 48, 62), 0.55)
    hatch(a, sl, (120, 136, 158), step=7, alpha=0.16)
    # top chamfer: a bright worn edge over a shadowed bevel
    P.paint(a, P.mask_rect(SLIDE_X0 - slide + 2, SLIDE_TOP + 1, MUZZLE_X - 2, SLIDE_TOP + 3), STEEL_X)
    P.paint(a, P.mask_rect(SLIDE_X0 - slide + 2, SLIDE_TOP + 3, MUZZLE_X - 2, SLIDE_TOP + 7), STEEL_H)
    P.paint(a, P.mask_rect(SLIDE_X0 - slide + 2, SLIDE_TOP + 7, MUZZLE_X - 2, SLIDE_TOP + 9), STEEL_L)
    P.paint(a, P.mask_rect(SLIDE_X0 - slide, SLIDE_BOT - 5, MUZZLE_X, SLIDE_BOT), (26, 32, 44))
    P.paint(a, P.mask_rect(SLIDE_X0 - slide, SLIDE_BOT - 1, MUZZLE_X, SLIDE_BOT), (14, 16, 22))
    # ---- serrations: short raked grooves on the slide's own metal only.
    # Clipped to the slide shell, so they can never cross the open window or
    # reach the frame below. Dark inside, a bright worn lip on the trailing
    # edge, a soft highlight on the leading edge.
    def _serr(x0, n, pitch, w, rake):
        y0, y1 = SLIDE_TOP + 3, SLIDE_TOP + 14
        for i in range(n):
            x = x0 + i * pitch - slide
            g = P.mask_poly([(x, y0), (x + w, y0), (x + w + rake, y1), (x + rake, y1)]) & sl
            P.paint(a, g, (24, 29, 40))
            lip = P.mask_poly([(x + w, y0), (x + w + 2, y0),
                               (x + w + 2 + rake, y1), (x + w + rake, y1)]) & sl
            P.paint(a, lip, STEEL_X)
            lead = P.mask_poly([(x, y0), (x + 1, y0), (x + 1 + rake, y1), (x + rake, y1)]) & sl
            P.blend(a, lead, (96, 110, 132), 0.75)
    _serr(SLIDE_X0 + 6, 7, 9, 5, 3.5)
    _serr(MUZZLE_X - 88, 4, 9, 4, 3.0)
    # ejection port bevel
    P.outline(a, P.mask_rect(146 - slide, SLIDE_TOP, 214 - slide, SLIDE_TOP + 10), (10, 12, 18))
    # sights
    P.paint(a, P.mask_rect(MUZZLE_X - 28, SLIDE_TOP - 8, MUZZLE_X - 18, SLIDE_TOP), STEEL_D)
    P.paint(a, P.mask_rect(MUZZLE_X - 26, SLIDE_TOP - 8, MUZZLE_X - 20, SLIDE_TOP - 5), (240, 200, 90))
    P.paint(a, P.mask_rect(SLIDE_X0 + 2 - slide, SLIDE_TOP - 8, SLIDE_X0 + 12 - slide, SLIDE_TOP), STEEL_D)
    # slide locking recesses
    for i in range(3):
        lx = 236 + i * 24 - slide
        P.paint(a, P.mask_rect(lx, SLIDE_TOP + 4, lx + 16, SLIDE_TOP + 12), STEEL_D)
    # breech block
    breech = P.mask_rect(SLIDE_X0 - slide, SLIDE_TOP, CHAMBER_X0 - slide, SLIDE_BOT)
    _metal(a, breech, STEEL_M, STEEL_L, STEEL_D)
    P.paint(a, P.mask_rect(SLIDE_X0 + 4 - slide, by - 4, CHAMBER_X0 - slide, by + 4), (28, 32, 40))
    _screw(a, SLIDE_X0 + 26 - slide, SLIDE_BOT - 18, 5)

    # ---- frame
    frame = P.mask_rect(SLIDE_X0 - slide, SLIDE_BOT, 300 - slide, SLIDE_BOT + 24)
    _metal(a, frame, STEEL_M, STEEL_L, STEEL_D)
    _vgrad_on(a, frame, (112, 128, 150), (34, 40, 52), 0.60)
    hatch(a, frame, (120, 136, 158), step=7, alpha=0.14)
    _screw(a, 118 - slide, SLIDE_BOT + 12, 5)
    # slide stop lever
    P.paint(a, P.mask_rect(150 - slide, SLIDE_BOT + 4, 214 - slide, SLIDE_BOT + 14), STEEL_L)
    P.paint(a, P.mask_rect(150 - slide, SLIDE_BOT + 4, 214 - slide, SLIDE_BOT + 6), STEEL_H)
    P.outline(a, P.mask_rect(150 - slide, SLIDE_BOT + 4, 214 - slide, SLIDE_BOT + 14), (10, 12, 18))

    # ---- grip with checkering
    grip = P.mask_poly([(72, GRIP_TOP), (184, GRIP_TOP), (148, GRIP_BOT), (32, GRIP_BOT)])
    _metal(a, grip, (64, 56, 48), (96, 84, 70), (42, 36, 30))
    _vgrad_on(a, grip, (104, 92, 76), (34, 28, 24), 0.50)
    # checkering
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    chk = grip & ((((xx - yy) % 7) < 1) | (((xx + yy) % 7) < 1))
    P.blend(a, chk, (86, 74, 60), 0.46)
    # magazine body inside the grip, cut away so the rounds show
    magm = P.mask_poly([(88, GRIP_TOP + 16), (172, GRIP_TOP + 16), (136, GRIP_BOT - 16), (56, GRIP_BOT - 16)])
    P.paint(a, magm, (26, 28, 34))
    _vgrad_on(a, magm, (46, 50, 60), (14, 16, 22), 0.60)
    P.paint(a, P.edge_top(magm), (74, 82, 96))
    P.paint(a, P.edge_bottom(magm), (8, 9, 13))
    P.outline(a, magm, (8, 9, 13))
    for i in range(mag):
        ry = GRIP_TOP + 22 + i * 30
        rx = 96 - i * 6.4
        if ry > GRIP_BOT - 56:
            break
        # a real cartridge: rim, tapered case with a form gradient, bullet nose
        case = P.mask_poly([(rx, ry + 4), (rx + 34, ry + 2), (rx + 34, ry + 17), (rx, ry + 19)])
        P.paint(a, case, P.BRASS1)
        P.paint(a, P.mask_poly([(rx, ry + 4), (rx + 34, ry + 2), (rx + 34, ry + 7), (rx, ry + 9)]), P.BRASS3)
        P.paint(a, P.mask_poly([(rx, ry + 15), (rx + 34, ry + 13), (rx + 34, ry + 17), (rx, ry + 19)]), P.BRASS0)
        P.paint(a, P.mask_rect(rx - 2, ry + 3, rx + 2, ry + 20), P.BRASS2)
        P.outline(a, case | P.mask_rect(rx - 2, ry + 3, rx + 2, ry + 20), (14, 12, 10))
        nose = P.mask_poly([(rx + 34, ry + 2), (rx + 48, ry + 5), (rx + 54, ry + 9), (rx + 48, ry + 13), (rx + 34, ry + 17)])
        P.paint(a, nose, (196, 126, 74))
        P.paint(a, P.mask_poly([(rx + 34, ry + 2), (rx + 48, ry + 5), (rx + 52, ry + 8), (rx + 36, ry + 7)]), (236, 174, 120))
        P.paint(a, P.mask_poly([(rx + 36, ry + 13), (rx + 50, ry + 12), (rx + 54, ry + 9), (rx + 48, ry + 14)]), (146, 86, 48))
        P.outline(a, nose, (14, 12, 10))
    # magazine base plate with a worn top lip and a shadow under it
    P.paint(a, P.mask_rect(40, GRIP_BOT - 8, 148, GRIP_BOT + 6), STEEL_D)
    P.paint(a, P.mask_rect(40, GRIP_BOT - 8, 148, GRIP_BOT - 6), STEEL_L)
    P.paint(a, P.mask_rect(40, GRIP_BOT + 4, 148, GRIP_BOT + 6), (8, 10, 14))
    P.outline(a, P.mask_rect(40, GRIP_BOT - 8, 148, GRIP_BOT + 6), (8, 10, 14))
    # front strap and back strap: solid grip metal either side of the cutaway,
    # so the grip reads as a grip and not as a floating magazine
    fstrap = P.mask_poly([(72, GRIP_TOP), (85, GRIP_TOP), (45, GRIP_BOT), (32, GRIP_BOT)])
    _metal(a, fstrap, (70, 62, 52), (104, 92, 76), (44, 38, 30))
    _vgrad_on(a, fstrap, (108, 96, 78), (36, 30, 24), 0.45)
    bstrap = P.mask_poly([(173, GRIP_TOP), (184, GRIP_TOP), (148, GRIP_BOT), (137, GRIP_BOT)])
    _metal(a, bstrap, (62, 54, 46), (96, 84, 70), (38, 32, 26))
    yy2, xx2 = np.mgrid[0:P.H, 0:P.W]
    P.blend(a, (fstrap | bstrap) & (((xx2 + 2 * yy2) % 5) == 0), (18, 15, 12), 0.45)
    P.blend(a, (fstrap | bstrap) & (((xx2 + 2 * yy2) % 5) == 2), (126, 112, 92), 0.30)

    # with a hand on the grip the near panel is solid: the palm covers it
    # ---- trigger guard + trigger
    guard = P.mask_line(192, SLIDE_BOT + 8, 200, SLIDE_BOT + 54, 11) | \
            P.mask_line(200, SLIDE_BOT + 54, 252, SLIDE_BOT + 54, 11) | \
            P.mask_line(252, SLIDE_BOT + 54, 262, SLIDE_BOT + 10, 11)
    guard |= P.mask_disc(200, SLIDE_BOT + 54, 6) | P.mask_disc(252, SLIDE_BOT + 54, 6)
    P.paint(a, guard, STEEL_M)
    _vgrad_on(a, guard, (158, 174, 194), (50, 58, 74), 0.62)
    P.paint(a, P.edge_top(guard) & guard, STEEL_X)
    P.paint(a, P.edge_bottom(guard) & guard, (18, 22, 30))
    P.paint(a, P.edge_left(guard) & guard, STEEL_L)
    P.blend(a, P.mask_line(206, SLIDE_BOT + 50, 250, SLIDE_BOT + 50, 5) & guard, (16, 20, 28), 0.60)
    P.outline(a, guard, (10, 12, 18))
    tx = 206 + trig * 10
    tr = P.mask_poly([(tx, SLIDE_BOT + 16), (tx + 10, SLIDE_BOT + 16), (tx + 8 + trig * 4, SLIDE_BOT + 48), (tx + trig * 4, SLIDE_BOT + 48)])
    P.paint(a, tr, STEEL_L)
    _vgrad_on(a, tr, (206, 220, 238), (72, 82, 98), 0.60)
    P.paint(a, P.mask_line(tx + 3, SLIDE_BOT + 18, tx + 2 + trig * 4, SLIDE_BOT + 45, 2), (232, 240, 252))
    P.outline(a, tr, (10, 12, 18))
    P.paint(a, P.mask_rect(SLIDE_X0 + 8 - slide, SLIDE_BOT + 4, tx + 4, SLIDE_BOT + 8), STEEL_L)

    # ---- hammer
    hpx, hpy = 48, SLIDE_BOT + 16
    ang = np.radians(-70 + 70 * ham)
    ca, sa = np.cos(ang), np.sin(ang)

    def H(x, y):
        return (hpx + x * ca - y * sa, hpy + x * sa + y * ca)

    hm = P.mask_poly([H(-14, 8), H(-16, -36), H(-8, -52), H(6, -52), H(12, -36), H(12, 8)])
    P.paint(a, hm, STEEL_L)
    P.paint(a, P.edge_left(hm), STEEL_H)
    P.paint(a, P.edge_bottom(hm), STEEL_D)
    P.outline(a, hm, (10, 12, 18))
    # spur serrations
    for i in range(3):
        P.paint(a, P.mask_line(*H(-8 + i * 6, -48), *H(-8 + i * 6, -38), 2), STEEL_D)
    P.paint(a, P.mask_disc(hpx, hpy, 7), STEEL_L)
    P.paint(a, P.mask_disc(hpx, hpy, 3), (10, 12, 18))

    # ---- firing pin
    pin_x1 = CHAMBER_X0 - slide - pin * 10
    P.paint(a, P.mask_rect(SLIDE_X0 + 6 - slide, by - 3, pin_x1, by + 3), STEEL_X)
    if pin > 0.05:
        P.paint(a, P.mask_rect(pin_x1 - 2, by - 4, pin_x1 + 4, by + 4), (240, 244, 250))

    # ---- cartridge
    cr = CHAMBER_X0 - slide
    if case_mode == "loaded":
        ox_r, oy_r = (1 - round_in) * -28, (1 - round_in) * 52
        cr += ox_r
        byy = by + oy_r
        cs = P.mask_rect(cr, byy - CASE_R, cr + CASE_L, byy + CASE_R)
        if bulge > 0:
            cs |= P.mask_rect(cr + 4, byy - CASE_R - 2, cr + CASE_L - 4, byy + CASE_R + 2)
        P.paint(a, cs, P.BRASS1)
        P.paint(a, P.edge_top(cs), P.BRASS2)
        P.paint(a, P.edge_bottom(cs), P.BRASS0)
        P.outline(a, cs, (12, 10, 8))
        # extractor groove + rim + headstamp
        P.paint(a, P.mask_rect(cr - 2, byy - CASE_R - 2, cr + 4, byy + CASE_R + 2), P.BRASS2)
        P.paint(a, P.mask_rect(cr + 2, byy - CASE_R + 2, cr + 6, byy + CASE_R - 2), P.BRASS0)
        P.paint(a, P.mask_rect(cr, byy - 4, cr + 4, byy + 4), STEEL_L if primer < 0.1 else P.FIRE2)
        P.paint(a, P.mask_rect(cr + 1, byy - 2, cr + 3, byy + 2), (70, 66, 60) if primer < 0.1 else P.FIRE3)
        if burn < 0.99:
            P.paint(a, P.mask_rect(cr + 6, byy - CASE_R + 2, cr + CASE_L - 2, byy + CASE_R - 2), (40, 36, 32))
            for i in range(16):
                gx = cr + 8 + (i * 7) % (CASE_L - 10)
                gy = byy - CASE_R + 2 + (i * 5) % (2 * CASE_R - 4)
                if (i / 16.0) > burn * 0.85:
                    P.paint(a, P.mask_rect(gx, gy, gx + 4, gy + 3), (86, 76, 60))
        if gas > 0.02:
            P.blend(a, P.mask_rect(cr + 6, byy - CASE_R + 2, cr + CASE_L - 2, byy + CASE_R - 2), P.GAS0, 0.45 * min(1, gas))
    elif case_mode == "empty":
        cs = P.mask_rect(cr, by - CASE_R, cr + CASE_L, by + CASE_R)
        P.paint(a, cs, P.BRASS1)
        P.paint(a, P.edge_top(cs), P.BRASS2)
        P.paint(a, P.edge_bottom(cs), P.BRASS0)
        P.outline(a, cs, (12, 10, 8))
        P.paint(a, P.mask_rect(cr + 4, by - CASE_R + 4, cr + CASE_L - 4, by + CASE_R - 4), (20, 18, 20))
        P.paint(a, P.mask_rect(cr + CASE_L - 6, by - CASE_R + 4, cr + CASE_L - 4, by + CASE_R - 4), P.BRASS0)
        P.paint(a, P.mask_rect(cr - 2, by - CASE_R - 2, cr + 4, by + CASE_R + 2), P.BRASS2)
        P.paint(a, P.mask_rect(cr, by - 4, cr + 4, by + 4), (54, 50, 46))
        ex = P.mask_poly([(cr - 8, by - CASE_R - 6), (cr + 6, by - CASE_R - 6), (cr + 6, by - CASE_R + 2), (cr - 8, by - CASE_R + 2)])
        P.paint(a, ex, STEEL_L)
        P.outline(a, ex, (10, 12, 18))
    elif case_mode == "ejected":
        k = st.get("case_out") or 0.0
        ccx = cr + 16 + k * 86
        ccy = by - 18 - (k * 270 - 0.5 * 300 * k * k)
        rot = k * 3.4
        ca2, sa2 = np.cos(rot), np.sin(rot)

        def C(x, y):
            return (ccx + x * ca2 - y * sa2, ccy + x * sa2 + y * ca2)

        body = P.mask_poly([C(-23, -11), C(23, -11), C(23, 11), C(-23, 11)])
        P.paint(a, body, P.BRASS1)
        P.paint(a, P.mask_poly([C(-23, -11), C(23, -11), C(23, -5), C(-23, -5)]) & body, P.BRASS3)
        P.paint(a, P.mask_poly([C(-23, 5), C(23, 5), C(23, 11), C(-23, 11)]) & body, P.BRASS0)
        P.paint(a, P.mask_poly([C(-23, -2), C(23, -2), C(23, 1), C(-23, 1)]) & body, P.BRASS2)
        P.paint(a, P.mask_poly([C(19, -9), C(23, -9), C(23, 9), C(19, 9)]) & body, (42, 30, 12))
        P.paint(a, P.mask_poly([C(22, -10), C(24, -10), C(24, 10), C(22, 10)]) & body, P.BRASS3)
        P.paint(a, P.mask_poly([C(-27, -13), C(-19, -13), C(-19, 13), C(-27, 13)]), P.BRASS2)
        P.paint(a, P.mask_poly([C(-27, -13), C(-19, -13), C(-19, -8), C(-27, -8)]), P.BRASS3)
        P.paint(a, P.mask_poly([C(-21, -11), C(-18, -11), C(-18, 11), C(-21, 11)]), (74, 52, 20))
        P.outline(a, body, (12, 10, 8))

    # ---- primer flash
    if primer > 0.02:
        P.glow(a, cr + 2, by, 36, (255, 208, 128), 0.85 * min(1, primer), 1.8)
        if primer > 0.25:
            P.paint(a, P.mask_poly([(cr, by - 2), (cr + 22, by - 10), (cr + 30, by), (cr + 22, by + 10), (cr, by + 2)]), P.FIRE2)
            P.paint(a, P.mask_poly([(cr, by - 2), (cr + 12, by - 4), (cr + 14, by), (cr + 12, by + 4), (cr, by + 2)]), P.FIRE3)

    # ---- slide motion streaks
    ss = st.get("slide_speed", 0.0)
    if ss > 0.05:
        for i in range(5):
            y = SLIDE_TOP + 12 + i * 20
            L = 20 + 50 * ss
            P.blend(a, P.mask_rect(SLIDE_X0 - slide - L, y, SLIDE_X0 - slide - 4, y + 3), (190, 206, 226), 0.28 * ss)

    # ---- muzzle flash + blast + smoke
    if flash > 0.01:
        P.glow(a, MUZZLE_X - 8, by, 104 * flash, (255, 178, 88), 0.85 * flash, 1.9)
        r = 20 * flash
        star = P.mask_poly([(MUZZLE_X - 4, by - r * 1.15), (MUZZLE_X + r * 0.45, by - r * 0.45),
                            (MUZZLE_X + r * 0.55, by), (MUZZLE_X + r * 0.45, by + r * 0.45),
                            (MUZZLE_X - 4, by + r * 1.15), (MUZZLE_X - r * 0.9, by + r * 0.4),
                            (MUZZLE_X - r * 1.0, by), (MUZZLE_X - r * 0.9, by - r * 0.4)])
        P.paint(a, star, P.FIRE2)
        P.paint(a, P.mask_poly([(MUZZLE_X - 4, by - r * 0.55), (MUZZLE_X + r * 0.35, by),
                                (MUZZLE_X - 4, by + r * 0.55), (MUZZLE_X - r * 0.5, by)]), P.FIRE3)
    if blast > 0.01:
        r = 24 + 68 * blast
        P.blend(a, P.mask_ellipse(MUZZLE_X - 10, by, r * 0.72, r * 1.15), P.FIRE0, 0.28 * blast)
        P.blend(a, P.mask_ellipse(MUZZLE_X - 12, by, r * 0.56, r * 0.90), P.FIRE1, 0.38 * blast)
        P.blend(a, P.mask_ellipse(MUZZLE_X - 14, by, r * 0.36, r * 0.58), P.FIRE2, 0.52 * blast)
        P.blend(a, P.mask_ellipse(MUZZLE_X - 16, by, r * 0.19, r * 0.30), P.FIRE3, 0.68 * blast)
        for i in range(6):
            ang = i * 1.05 + 0.3
            x = MUZZLE_X - 10 + np.cos(ang) * r * 0.72
            y = by + np.sin(ang) * r * 1.05
            P.blend(a, P.mask_disc(x, y, r * 0.16), P.FIRE1, 0.15 * blast)
        P.blend(a, P.mask_disc(MUZZLE_X - 14, by, 9 + 13 * blast), P.FIRE3, 0.92 * blast)
        P.glow(a, MUZZLE_X - 10, by, 66 + 44 * blast, (255, 180, 90), 0.40 * blast, 1.9)
    if smoke > 0.01:
        for i in range(24):
            k = smoke - i * 0.035
            if k <= 0:
                continue
            x = MUZZLE_X + 8 + k * 60 + np.sin(i * 2.3) * 8
            y = by - 4 - k * 50 - i * 2.8 + np.sin(i * 1.9 + k * 4) * 6
            P.blend(a, P.mask_disc(x, y, 4 + k * 16), (206, 200, 194), 0.24 * max(0, 1 - k))

    # ---- bullet: in the bore, then in flight past the muzzle
    if 0.0 < bx < 700.0:
        bxs = CHAMBER_X0 + CASE_L + bx
        byy = by
        bl = P.mask_rect(bxs - BULLET_L + 4, byy - CASE_R + 2, bxs, byy + CASE_R - 2)
        bl |= P.mask_poly([(bxs, byy - CASE_R + 2), (bxs + 12, byy - 4), (bxs + 12, byy + 4), (bxs, byy + CASE_R - 2)])
        P.paint(a, bl, (206, 132, 78))
        P.paint(a, P.edge_top(bl), (246, 190, 134))
        P.paint(a, P.edge_bottom(bl), (150, 84, 46))
        # rifling spin: helical grooves travelling along the bullet as it turns
        spin_ph = (bx * 0.55) % 9.0
        for i in range(4):
            gx0 = bxs - BULLET_L + 6 + i * 9 + spin_ph
            if gx0 < bxs - 2:
                P.blend(a, P.mask_line(gx0, byy - CASE_R + 2, gx0 + 4, byy + CASE_R - 2, 2) & bl, (150, 84, 46), 0.55)
                P.blend(a, P.mask_line(gx0 + 1, byy - CASE_R + 2, gx0 + 5, byy + CASE_R - 2, 1) & bl, (238, 178, 122), 0.40)
        P.outline(a, bl, (12, 10, 10))
        P.paint(a, P.mask_rect(bxs - 6, byy - CASE_R + 2, bxs - 2, byy + CASE_R - 2), P.LEAD2)
        if bx > 190.0:
            P.glow(a, bxs - 10, byy, 30, (255, 186, 120), 0.42, 1.6)
            P.paint(a, P.edge_top(bl) & bl, (255, 226, 176))
            P.paint(a, P.edge_right(bl) & bl, (255, 236, 196))
            P.blend(a, bl, (255, 176, 116), 0.14)

    if hand_a > 0.55:
        gp = P.mask_poly([(30, GRIP_TOP + 2), (150, GRIP_TOP + 2), (134, GRIP_BOT - 4),
                          (16, GRIP_BOT - 4)])
        P.paint(a, gp, (52, 56, 66))
        _vgrad_on(a, gp, (78, 84, 96), (30, 34, 42), 0.75)
        rng2 = np.random.RandomState(21)
        for i in range(190):
            sx2 = 34 + rng2.rand() * 96
            sy2 = GRIP_TOP + 10 + rng2.rand() * 226
            P.blend(a, P.mask_disc(sx2, sy2, 1.6), (110, 118, 132), 0.30)
        P.outline(a, gp, (12, 14, 20))
        P.paint(a, P.mask_line(150, GRIP_TOP + 2, 134, GRIP_BOT - 4, 2), (104, 112, 126))

    if hand_a > 0.55:
        _hand(a, t)
    elif hand_a > 0.02:
        _hand(a, t, ghost=True)
    _grade(a)
    return _tighten(a)


def _tighten(a, s=1.20, cx=282.0, cy=470.0):
    """Tighten the framing so the pistol fills the tall frame instead of
    floating in it. Nearest-neighbour, so the pixel grid stays crisp."""
    img = Image.fromarray(a).resize((int(P.W * s), int(P.H * s)), Image.NEAREST)
    x0, y0 = int(cx * s - P.W / 2), int(cy * s - P.H / 2)
    x0 = max(0, min(x0, img.width - P.W))
    y0 = max(0, min(y0, img.height - P.H))
    return np.asarray(img.crop((x0, y0, x0 + P.W, y0 + P.H)))


# ============================================================ zoom panels
def panel_primer(t, st):
    a = P.canvas((14, 17, 24))
    _bg(a, t, (300, 580), 0.28 + 0.55 * st.get("primer", 0))
    _dust(a, t, 16)
    pin = st.get("pin", 0.0)
    primer = st.get("primer", 0.0)
    burn = st.get("burn", 0.0)
    cy = 580
    # breech block
    bb = P.mask_rect(0, 300, 148, 848)
    _metal(a, bb, STEEL_M, STEEL_L, STEEL_D)
    hatch(a, bb, (126, 142, 162), step=8, alpha=0.22)
    # case head
    head = P.mask_rect(148, 352, 316, 800)
    P.paint(a, head, P.BRASS1)
    P.paint(a, P.edge_top(head), P.BRASS2)
    P.paint(a, P.edge_bottom(head), P.BRASS0)
    P.outline(a, head, (12, 10, 8))
    hatch(a, head, (236, 190, 104), step=9, alpha=0.16)
    rim = P.mask_rect(148, 332, 168, 820)
    P.paint(a, rim, P.BRASS2)
    P.paint(a, P.edge_top(rim), P.BRASS3)
    P.outline(a, rim, (12, 10, 8))
    # primer pocket
    pocket = P.mask_rect(168, 504, 272, 656)
    P.paint(a, pocket, (22, 20, 22))
    P.outline(a, pocket, (8, 8, 10))
    # primer cup
    dent = 10 * primer
    cup = P.mask_poly([(176 + dent, 516), (256, 516), (256, 644), (176 + dent, 644)])
    cup &= ~P.mask_rect(188 + dent, 532, 264, 628)
    P.paint(a, cup, (198, 192, 178))
    P.paint(a, P.edge_top(cup), (242, 236, 220))
    P.paint(a, P.edge_bottom(cup), (150, 144, 132))
    P.outline(a, cup, (10, 10, 12))
    # compound
    comp = P.mask_rect(192 + dent, 536, 220, 624)
    P.paint(a, comp, (126, 44, 40))
    for i in range(18):
        gx = 194 + dent + (i * 5) % 22
        gy = 540 + (i * 9) % 76
        P.paint(a, P.mask_rect(gx, gy, gx + 3, gy + 2), (182, 68, 52) if i % 2 else (94, 30, 30))
    P.outline(a, comp, (10, 8, 8))
    # anvil
    anv = P.mask_rect(220, 564, 236, 596)
    anv |= P.mask_poly([(220, 568), (204, 540), (212, 536), (236, 568)])
    anv |= P.mask_poly([(220, 592), (204, 620), (212, 624), (236, 592)])
    P.paint(a, anv, STEEL_L)
    P.paint(a, P.edge_top(anv), STEEL_X)
    P.outline(a, anv, (10, 12, 18))
    # flash hole
    hole = P.mask_rect(272, 560, 320, 600)
    P.paint(a, hole, (16, 14, 16))
    P.outline(a, hole, (8, 8, 10))
    # case walls + interior
    for y0, y1 in ((352, 404), (748, 800)):
        w = P.mask_rect(316, y0, 540, y1)
        P.paint(a, w, P.BRASS1)
        P.paint(a, P.edge_top(w), P.BRASS2)
        P.paint(a, P.edge_bottom(w), P.BRASS0)
        P.outline(a, w, (12, 10, 8))
    P.paint(a, P.mask_rect(316, 404, 540, 748), (32, 26, 22))
    # powder grains
    rng = np.random.RandomState(4)
    for i in range(70):
        gx = 330 + rng.rand() * 200
        gy = 414 + rng.rand() * 320
        s2 = 7 + rng.rand() * 7
        lit = primer > 0.28 and gx < 336 + burn * 120
        _grain(a, gx, gy, s2, lit, i)
    # firing pin
    tip = 176 - 52 * (1 - pin)
    pinm = P.mask_rect(0, cy - 26, tip, cy + 26)
    P.paint(a, pinm, STEEL_L)
    P.paint(a, P.edge_top(pinm), STEEL_X)
    P.paint(a, P.edge_bottom(pinm), STEEL_D)
    P.outline(a, pinm, (10, 12, 18))
    tipm = P.mask_poly([(tip, cy - 26), (tip + 16, cy - 14), (tip + 16, cy + 14), (tip, cy + 26)])
    P.paint(a, tipm, STEEL_X)
    P.outline(a, tipm, (10, 12, 18))
    # ignition
    if primer > 0.04:
        P.glow(a, 204 + dent, cy, 68, (255, 190, 110), 0.9 * min(1, primer), 1.6)
    if primer > 0.26:
        j = P.mask_poly([(208, cy - 20), (320, cy - 30), (320, cy + 30), (208, cy + 20)])
        P.blend(a, j, P.FIRE1, 0.8)
        j2 = P.mask_poly([(212, cy - 10), (320, cy - 14), (320, cy + 14), (212, cy + 10)])
        P.blend(a, j2, P.FIRE3, 0.85)
        P.glow(a, 360, cy, 92, (255, 166, 62), 0.6, 1.8)
    if 0.12 < primer < 0.65:
        P.sparkle(a, 200, cy, 30, (255, 248, 210))
    _grade(a)
    return a


def panel_gas(t, st):
    """Cross-section of a cartridge seated in the chamber, cut along its axis:
    bullet at the top, powder inside, case head at the bottom, chamber walls
    either side. The wall swells out until it grips the chamber."""
    a = P.canvas((14, 17, 24))
    burn = st.get("burn", 0.0)
    gas = st.get("gas", 0.0)
    bulge = st.get("bulge", 0.0)
    cx = 270
    _bg(a, t, (cx, 520), 0.25 + 0.55 * gas)
    _dust(a, t, 14)

    # ---- chamber walls either side, breech face at the bottom
    for x0, x1 in ((88, 150), (390, 452)):
        w = P.mask_rect(x0, 150, x1, 902)
        _metal(a, w, STEEL_M, STEEL_L, STEEL_D)
        hatch(a, w, (128, 144, 164), step=8, alpha=0.24)
        P.outline(a, w, (10, 12, 16))
    floor = P.mask_rect(88, 902, 452, 960)
    _metal(a, floor, STEEL_M, STEEL_L, STEEL_D)
    P.paint(a, P.edge_top(floor), STEEL_H)
    P.outline(a, floor, (10, 12, 16))

    # ---- case geometry: wall swells outward against the chamber
    gap = 22.0 * (1.0 - bulge)
    ol, orr = 150 + gap, 390 - gap
    il, ir = ol + 16, orr - 16
    top, bot = 300, 846

    # ---- bullet: bearing surface inside the mouth, then an ogive to the tip
    bl = P.mask_rect(il, 236, ir, top + 8)
    bl |= P.mask_poly([(il, 244), (il + 26, 186), (cx - 20, 158), (cx + 20, 158), (ir - 26, 186), (ir, 244)])
    bl |= P.mask_ellipse(cx, 162, 21, 9)
    # copper jacket: a real form gradient across the width, a narrow specular
    # streak following the ogive, and a shadow under the nose overhang
    P.paint(a, bl, (188, 112, 58))
    # smooth per-column shading, interpolated so there is no banding
    _kx = np.clip((np.arange(P.W) - il) / float(max(1, ir - il)), 0.0, 1.0)
    _d = _kx - 0.34
    _lit = np.clip(1.0 - np.abs(_d) / 0.34, 0.0, 1.0) ** 1.4
    _dark = np.clip(_d / 0.62, 0.0, 1.0) ** 1.2
    _amt = (0.62 * _lit - 0.55 * _dark).astype(np.float32)[None, :, None]
    _sub = a.astype(np.float32)
    _bright = np.array((248, 194, 142), np.float32)[None, None, :]
    _shadow = np.array((104, 56, 28), np.float32)[None, None, :]
    _m = bl[..., None]
    _amtp = np.clip(_amt, 0, 1)
    _amtn = np.clip(-_amt, 0, 1)
    _sub = np.where(_m, _sub + (_bright - _sub) * _amtp, _sub)
    _sub = np.where(_m, _sub + (_shadow - _sub) * _amtn, _sub)
    a[:] = np.clip(_sub, 0, 255).astype(np.uint8)
    P.blend(a, P.mask_ellipse(cx + 34, 208, 9, 34) & bl, (120, 66, 34), 0.18)
    P.paint(a, P.mask_rect(il, 292, ir, 296) & bl, (150, 92, 52))
    P.paint(a, P.mask_rect(il, 296, ir, 299) & bl, (236, 178, 126))
    cann = P.mask_line(il + 2, 262, ir - 2, 262, 5) & bl
    P.blend(a, cann, (146, 84, 46), 0.75)
    P.blend(a, P.mask_line(il + 2, 259, ir - 2, 259, 2) & bl, (240, 182, 130), 0.55)
    P.blend(a, P.mask_rect(il, 240, ir, 252) & bl, (150, 88, 48), 0.45)
    P.outline(a, bl, (12, 10, 10))

    # ---- case wall, both sides, plus the mouth lip
    for x0, x1 in ((ol, il), (ir, orr)):
        w = P.mask_rect(x0, top, x1, bot)
        P.paint(a, w, P.BRASS1)
        n2 = max(4, int(x1 - x0))
        for i in range(n2):
            k = i / float(n2 - 1)
            # light from the left: bright outer edge, dark toward the bore
            f = (1.0 - k) if x0 < cx else k
            col = P.BRASS3 if f > 0.80 else (P.BRASS2 if f > 0.55 else (P.BRASS1 if f > 0.30 else P.BRASS0))
            P.paint(a, P.mask_rect(x0 + i, top, x0 + i + 1, bot), col)
        P.blend(a, P.mask_rect(x0 + (0 if x0 < cx else (x1 - x0) - 2), top, x0 + (2 if x0 < cx else (x1 - x0)), bot), (250, 226, 176), 0.55)
        P.outline(a, w, (12, 10, 8))
    lip = P.mask_rect(ol - 5, top - 10, orr + 5, top + 4)
    P.paint(a, lip, P.BRASS2)
    P.paint(a, P.edge_top(lip), P.BRASS3)
    P.outline(a, lip, (12, 10, 8))

    # ---- case head: rim, extractor groove, primer pocket
    head = P.mask_rect(ol - 6, bot, orr + 6, 890)
    P.paint(a, head, P.BRASS1)
    P.paint(a, P.edge_top(head), P.BRASS2)
    P.outline(a, head, (12, 10, 8))
    groove = P.mask_rect(ol + 3, bot + 12, orr - 3, bot + 28)
    P.paint(a, groove, (48, 34, 14))
    P.paint(a, P.edge_top(groove), P.BRASS0)
    rim = P.mask_rect(ol - 14, 878, orr + 14, 894)
    P.paint(a, rim, P.BRASS2)
    P.paint(a, P.edge_top(rim), P.BRASS3)
    P.outline(a, rim, (12, 10, 8))
    # primer, cut open: a bore down from the powder space, the anvil in a
    # shadowed cavity, then the cup seated flush in the base with a dark
    # seating seam and brass still showing below it
    P.paint(a, P.mask_rect(cx - 4, 852, cx + 4, 880), (32, 25, 20))
    P.paint(a, P.mask_rect(cx - 4, 852, cx - 2, 880), (62, 49, 31))
    P.paint(a, P.mask_rect(cx - 4, 852, cx + 4, 855), (20, 16, 13))
    cav = P.mask_rect(cx - 17, 878, cx + 17, 886)
    P.paint(a, cav, (54, 42, 24))
    P.paint(a, P.edge_top(cav), (34, 26, 16))
    anv = P.mask_rect(cx - 2, 878, cx + 2, 884)
    anv |= P.mask_poly([(cx - 2, 878), (cx - 15, 882), (cx - 11, 885), (cx - 2, 882)])
    anv |= P.mask_poly([(cx + 2, 878), (cx + 15, 882), (cx + 11, 885), (cx + 2, 882)])
    P.paint(a, anv, (118, 114, 102))
    P.paint(a, P.mask_rect(cx - 2, 878, cx + 2, 882), (168, 164, 150))
    P.outline(a, anv, (26, 22, 18))
    P.paint(a, P.mask_rect(cx - 23, 884, cx + 23, 886), (26, 22, 18))
    cup = P.mask_rect(cx - 22, 886, cx + 22, 892)
    P.paint(a, cup, (170, 174, 184))
    P.paint(a, P.mask_rect(cx - 22, 886, cx + 22, 888), (210, 214, 222))
    P.paint(a, P.mask_rect(cx - 22, 889, cx + 22, 891), (146, 150, 160))
    P.paint(a, P.mask_rect(cx - 22, 891, cx + 22, 892), (104, 108, 118))
    P.outline(a, cup, (28, 30, 36))

    # ---- inside the case: dark, warming as the powder burns
    inner = P.mask_rect(il, top + 4, ir, bot)
    P.paint(a, inner, (24, 20, 18))
    if gas > 0.01:
        P.blend(a, inner, (250, 158, 62), 0.08 + 0.22 * min(1, gas))
        P.glow(a, cx, 560, 210, (255, 150, 50), 0.30 * min(1, gas), 2.2)

    # ---- powder grains burning from their surfaces inward
    rng = np.random.RandomState(8)
    for i in range(54):
        x0 = il + 8 + rng.rand() * (ir - il - 16)
        y0 = top + 24 + rng.rand() * (bot - top - 40)
        s2 = max(0.0, 1 - burn * 1.08) * (14 + rng.rand() * 14)
        if s2 < 4:
            continue
        jx = np.sin(t * 5 + i) * 3
        jy = np.cos(t * 4 + i * 2) * 3
        _grain(a, x0 + jx, y0 + jy, s2, False, i)

    # ---- gas molecules
    if gas > 0.04:
        for i in range(46):
            ph = i * 1.7
            x = il + 14 + ((i * 37 + t * 26 * (1 + i % 3)) % max(12, (ir - il - 28)))
            y = top + 20 + ((i * 61 + np.sin(t * 1.6 + ph) * 90 + t * 46) % (bot - top - 40))
            r = 5 + (i % 3) * 2
            m = P.mask_disc(x, y, r)
            k2 = 0.92 * min(1, gas * 1.7)
            P.blend(a, m, (255, 216, 116), k2)
            P.blend(a, P.mask_disc(x + r * 0.30, y + r * 0.34, r * 0.86) & m, (214, 128, 40), 0.45 * k2)
            P.blend(a, P.mask_disc(x - r * 0.34, y - r * 0.36, r * 0.40) & m, (255, 250, 226), 0.70 * k2)
            P.outline(a, m, (146, 80, 18))

    # ---- pressure pushing out through the wall
    if gas > 0.22:
        L = 26 + 26 * min(1, gas)
        for y in (420, 560, 700):
            P.paint(a, P.mask_line(cx - 10, y, cx - 10 - L, y, 7), P.FIRE2)
            P.paint(a, P.mask_poly([(cx - 10 - L, y - 13), (cx - 10 - L - 17, y), (cx - 10 - L, y + 13)]), P.FIRE2)
            P.paint(a, P.mask_line(cx + 10, y, cx + 10 + L, y, 7), P.FIRE2)
            P.paint(a, P.mask_poly([(cx + 10 + L, y - 13), (cx + 10 + L + 17, y), (cx + 10 + L, y + 13)]), P.FIRE2)

    # ---- the wall gripping the chamber
    if bulge > 0.55:
        k = (bulge - 0.55) / 0.45
        for x0, x1 in ((150, 161), (379, 390)):
            P.blend(a, P.mask_rect(x0, top, x1, bot), (255, 214, 150), 0.34 * k)
        P.glow(a, 152, 560, 130, (255, 226, 160), 0.30 * k, 2.0)
        P.glow(a, 388, 560, 130, (255, 226, 160), 0.30 * k, 2.0)
    _grade(a)
    return a


def panel_rifling(t, st):
    """The bullet travelling down the bore: shaped projectile, the barrel's
    lands cutting into its surface, grooves spiralling as it spins."""
    a = P.canvas((14, 17, 24))
    prog = st.get("prog", 0.0)
    spin = st.get("spin", 0.0)
    _bg(a, t, (300, 500), 0.18)
    _dust(a, t, 14)

    BORE_T, BORE_B = 392, 648
    for y0, y1 in ((248, BORE_T), (BORE_B, 792)):
        w = P.mask_rect(0, y0, 540, y1)
        _metal(a, w, STEEL_M, STEEL_L, STEEL_D)
        hatch(a, w, (126, 142, 162), step=8, alpha=0.20)
    P.paint(a, P.mask_rect(0, BORE_T, 540, BORE_B), (18, 22, 30))
    P.blend(a, P.mask_rect(0, BORE_T, 540, BORE_T + 10), (8, 10, 14), 0.5)
    P.blend(a, P.mask_rect(0, BORE_B - 10, 540, BORE_B), (8, 10, 14), 0.5)

    bx = 34 + prog * 122
    BT, BB = 420, 620
    body = P.mask_rect(bx, BT, bx + 236, BB)
    # ogive: an elliptical taper to a small round nose, so the projectile reads
    # as a bullet and not as a block
    cyb0 = (BT + BB) / 2.0
    R0 = (BB - BT) / 2.0
    og = []
    NN = 26
    for k in range(NN + 1):
        f = k / float(NN)
        half = max(4.0, R0 * np.sqrt(max(0.0, 1.0 - f ** 1.7)))
        og.append((bx + 236 + 108 * f, cyb0 - half))
    for k in range(NN, -1, -1):
        f = k / float(NN)
        half = max(4.0, R0 * np.sqrt(max(0.0, 1.0 - f ** 1.7)))
        og.append((bx + 236 + 108 * f, cyb0 + half))
    nose = P.mask_poly(og)
    bl = body | nose
    P.paint(a, bl, (188, 112, 58))
    P.paint(a, P.mask_rect(bx, BT, bx + 340, BT + 22) & bl, (226, 158, 100))
    P.paint(a, P.mask_rect(bx, BT + 22, bx + 340, BT + 46) & bl, (206, 136, 80))
    P.paint(a, P.mask_rect(bx, BB - 40, bx + 340, BB) & bl, (136, 74, 38))
    P.paint(a, P.mask_rect(bx, BB - 18, bx + 340, BB) & bl, (110, 58, 28))
    P.blend(a, P.mask_ellipse(bx + 120, BT + 60, 90, 16), (250, 196, 148), 0.22)
    P.outline(a, bl, (12, 10, 10))
    P.blend(a, P.mask_rect(bx, BT + 4, bx + 5, BB - 4) & bl, (96, 50, 24), 0.55)
    P.paint(a, P.mask_rect(bx + 336, cyb0 - 5, bx + 344, cyb0 + 5) & bl, (206, 140, 92))

    # ---- metal form: light from above, a real gradient over the cylinder,
    # and a specular band that the grooves cut through as they pass it
    rows = np.clip((np.arange(P.H) - BT) / float(BB - BT), 0.0, 1.0)
    shade = (1.18 - 0.52 * rows ** 1.25)[:, None, None]
    sub = a.astype(np.float32)
    sub = np.where(bl[..., None], sub * shade, sub)
    a[:] = np.clip(sub, 0, 255).astype(np.uint8)
    P.blend(a, P.mask_rect(bx, BT + 20, bx + 236, BT + 52) & bl, (252, 198, 150), 0.20)
    P.blend(a, P.mask_ellipse(bx + 286, cyb0 - 46, 46, 12) & bl, (252, 206, 158), 0.26)
    for k in range(10):
        f = k / 9.0
        xx = bx + 200 + 120 * f
        P.blend(a, P.mask_ellipse(xx, BT + 30 + 16 * f * f, 34, max(4, 10 - 6 * f)) & bl,
                (255, 208, 158), 0.13 * (1.0 - 0.5 * f))
    P.blend(a, P.mask_ellipse(bx + 318, cyb0 + 44, 44, 46) & bl, (96, 46, 20), 0.30)
    P.blend(a, P.mask_rect(bx, BB - 26, bx + 236, BB) & bl, (74, 38, 20), 0.45)

    # ---- rifling grooves: six helical cuts, positions driven by the spin so
    # they scroll along the bullet frame to frame
    cyb = (BT + BB) / 2.0
    R = (BB - BT) / 2.0 - 2.0
    tw = 0.85 / 236.0 * 6.0
    th0 = 2.0 * np.pi * 2.2 * (t - 25.20) + spin * 0.35
    for gi in range(6):
        ang = th0 + gi * (2.0 * np.pi / 6.0)
        raw = []
        for xa in np.linspace(bx + 2, bx + 232, 24):
            pa = ang + tw * (xa - bx)
            ca = np.cos(pa)
            raw.append((xa, cyb - R * np.sin(pa), 13.0 * max(0.14, max(ca, 0.0) ** 0.85), ca > 0.05))
        runs, cur = [], []
        for xa, ya, w, ok in raw:
            if ok:
                cur.append((xa, ya, w))
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        for pts in runs:
            if len(pts) < 2:
                continue

            def band(o0, o1, pts=pts):
                up = [(x, y + w * o0) for x, y, w in pts]
                dn = [(x, y + w * o1) for x, y, w in pts][::-1]
                return P.mask_poly(up + dn) & bl

            P.blend(a, band(-0.50, 0.50), (46, 20, 8), 0.92)
            P.blend(a, band(-0.52, -0.28), (255, 216, 168), 0.62)
            P.blend(a, band(0.24, 0.52), (34, 13, 4), 0.55)
            P.blend(a, band(0.54, 1.02), (126, 66, 32), 0.24)

    # ---- the ogive turns with the same phase: its shading band shifts
    P.blend(a, P.mask_ellipse(bx + 150 + 26 * np.sin(th0), BT + 34, 62, 12) & bl,
            (255, 214, 170), 0.26)
    P.blend(a, P.mask_ellipse(bx + 150 - 40 * np.sin(th0), BB - 34, 54, 10) & bl,
            (52, 26, 12), 0.30)

    # ---- the lands bite into the jacket last, so they sit over the grooves
    for lx in (120, 236, 352, 468):
        for side in (0, 1):
            if not (bx + 12 < lx + 56 and lx < bx + 236):
                continue
            x0, x1, mid = lx, lx + 56, lx + 28
            if side == 0:
                ytop, yb, inw = BORE_T - 12, BT + 14, 1.0
            else:
                ytop, yb, inw = BORE_B + 12, BB - 14, -1.0
            # the jaw is a block whose biting face is a shallow arc, so it
            # wraps the jacket instead of sitting on it as a flat bar
            ygrid = np.arange(P.H)[:, None]
            ugrid = np.clip((np.arange(P.W)[None, :] - mid) / 28.0, -1.0, 1.0)
            ycont = yb - inw * 3.6 * (1.0 - ugrid * ugrid)
            xcol = (np.arange(P.W)[None, :] >= x0) & (np.arange(P.W)[None, :] < x1)
            if side == 0:
                jaw = (ygrid >= min(ytop, yb)) & (ygrid < ycont) & xcol
                face = (ygrid >= ycont - 1) & (ygrid < ycont) & xcol
            else:
                jaw = (ygrid <= max(ytop, yb)) & (ygrid > ycont) & xcol
                face = (ygrid > ycont) & (ygrid <= ycont + 1) & xcol
            P.paint(a, jaw, STEEL_M)
            P.blend(a, P.mask_ellipse(mid, ytop + inw * 14, 18, 7) & jaw, STEEL_L, 0.26)
            P.blend(a, jaw, STEEL_L, 0.10)
            P.paint(a, face, (14, 16, 22))
            # contact shadow under the biting face, following the same arc
            for k, al in ((2, 0.62), (5, 0.34), (9, 0.16)):
                sh = ((ygrid > ycont) & (ygrid <= ycont + k * inw) & xcol
                      if side == 0 else
                      (ygrid < ycont) & (ygrid >= ycont + k * inw) & xcol)
                P.blend(a, sh & bl, (14, 6, 2), al)
            # jacket squeezed out either side of the jaw
            P.blend(a, P.mask_ellipse(x0 - 2, yb + inw * 5, 7, 4) & bl, (255, 218, 176), 0.30)
            P.blend(a, P.mask_ellipse(x1 + 2, yb + inw * 5, 7, 4) & bl, (255, 218, 176), 0.30)
            P.blend(a, P.mask_ellipse(mid, yb + inw * 3, 24, 2) & bl, (255, 226, 186), 0.30)
            if prog > 0.25:
                k = min(1.0, (prog - 0.25) / 0.5)
                for j in range(3):
                    sx2 = lx - 8 - j * 9 * k
                    sy2 = (BT + 24 + j * 5) if side == 0 else (BB - 24 - j * 5)
                    P.blend(a, P.mask_disc(sx2, sy2, 3.0 - j * 0.5), (246, 196, 140), 0.45 * k)

    if spin > 0.05:
        cx, cy = bx + 366, 520
        for k in range(26):
            ang = spin * 1.2 + k * 0.10
            x = cx + np.cos(ang) * 58
            y = cy + np.sin(ang) * 104
            P.paint(a, P.mask_disc(x, y, 4.6), (255, 216, 132))
        ang = spin * 1.2 + 26 * 0.10
        axx = cx + np.cos(ang) * 58
        ayy = cy + np.sin(ang) * 104
        head = P.mask_poly([(axx - 14, ayy - 16), (axx + 16, ayy - 4), (axx - 4, ayy + 16)])
        P.paint(a, head, (255, 240, 186))
        P.outline(a, head, (120, 80, 20))
    _grade(a)
    return a

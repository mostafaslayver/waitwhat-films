"""Why do fireworks burst? - New Year fireworks film (English).

Timeline, camera, captions and the frame compositor. Pure function of t.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

import pal as P
import scene as S
import strings as ST
import crowd
import props
import fx

MW, MH = P.MW, P.MH
DUR = 48.0
FPS = P.FPS
TAU = 2.0 * math.pi / DUR

# ------------------------------------------------------------------ timeline
# each beat: launch time, fact, which words are gold, shell parameters
BEATS = [
    dict(t0=3.0, kind='peony', x=196, by=232, col=fx.GOLD, col2=fx.WHITE, n=190, spread=146, life=3.0,
         cap=['A BLAST OF BLACK POWDER', 'THROWS IT UP'], gold={(0, 3), (0, 4)}),
    dict(t0=6.4, kind='chrys', x=336, by=214, col=fx.WHITE, col2=fx.WHITE, n=200, spread=156, life=3.0,
         cap=['THE SAME BLAST LIGHTS', 'A FUSE INSIDE'], gold={(1, 1)}),
    dict(t0=9.8, kind='pistil', x=248, by=244, col=fx.GOLD, col2=fx.RED, n=210, spread=162, life=3.0,
         cap=['THE SHELL IS PACKED', 'WITH STARS'], gold={(1, 1)}),
    dict(t0=13.2, kind='peony', x=372, by=198, col=fx.TEAL, col2=fx.WHITE, n=220, spread=168, life=3.1,
         cap=['THE STARS FLY OUT', 'IN EVERY DIRECTION'], gold={(1, 1)}),
    dict(t0=16.6, kind='ring', x=168, by=222, col=fx.PINK, col2=fx.WHITE, n=150, spread=156, life=3.0,
         cap=['EACH COLOUR IS A', 'BURNING METAL'], gold={(1, 1)}),
    dict(t0=20.0, kind='peony', x=300, by=210, col=fx.BLUE, col2=fx.WHITE, n=180, spread=142, life=3.0,
         cap=['BLUE DIES ABOVE', '1200 C'], gold={(0, 0)}),
    dict(t0=23.4, kind='willow', x=212, by=202, col=fx.GOLD, col2=fx.GOLD, n=110, spread=124, life=3.8, grav=120.0, drag=1.15, trail=0.035, steps=12,
         cap=['SLOW STARS HANG', 'LIKE WILLOW BRANCHES'], gold={(1, 1)}),
    dict(t0=26.8, kind='multibreak', x=356, by=220, col=fx.GREEN, col2=fx.WHITE, n=200, spread=156, life=3.0,
         cap=['ONE SHELL CAN CARRY', 'SEVERAL BURSTS'], gold={(1, 0)}),
    dict(t0=30.2, kind='salute', x=248, by=194, col=fx.WHITE, col2=fx.WHITE, n=10, spread=60, life=0.7,
         cap=['THE BANG IS A', 'SONIC BOOM'], gold={(1, 0)}),
    dict(t0=33.6, kind='chrys', x=190, by=166, col=fx.RED, col2=fx.GOLD, n=230, spread=178, life=3.1,
         rise=1.55,
         cap=['THE BIGGER THE SHELL', 'THE HIGHER IT BREAKS'], gold={(1, 2)}),
]
FINALE = dict(t0=36.80, kind='gather', x=270, by=192, col=fx.GOLD, col2=fx.WHITE,
              text=['HAPPY', 'NEW YEAR'], sc=5.6, spread=12, life=5.2, rise=0.0, line_gap=3,
              cap=['STARS GLUED IN A SHAPE', 'ON A BOARD'], gold={(0, 4)})

QUESTION = ST.QUESTION

if ST.RTL:
    for _i, _b in enumerate(BEATS):
        _b['cap'] = [ST.CAPS[_i][0], ST.CAPS[_i][1]]
        _b['gold'] = ST.CAPS[_i][2]
    FINALE['cap'] = [ST.FINALE_CAP[0], ST.FINALE_CAP[1]]
    FINALE['gold'] = ST.FINALE_CAP[2]
    FINALE['text'] = ST.FINALE_TEXT
    FINALE['sc'] = 5.3

# camera window
PAD = 220                # extra sky above the master canvas, so the camera can tilt up
FIN_LAUNCH = 34.55       # the finale salvo leaves together
FIN_BURST = 36.80        # ... and breaks together
UP_MAX = 196.0           # how far the camera climbs with them
T_TILT_A, T_TILT_B = 41.9, 43.7
T_HOLD_A, T_HOLD_B = 43.7, 44.6
T_BACK_A, T_BACK_B = 44.6, 46.8
CAM_MAX = 236.0


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def up_shift(t):
    """one move only: the camera climbs with the salvo, holds, then settles back down"""
    if t < FIN_LAUNCH + 0.10:
        return 0.0
    if t < FIN_BURST:
        return UP_MAX * ease((t - FIN_LAUNCH - 0.10) / (FIN_BURST - FIN_LAUNCH - 0.10))
    if t < 42.6:
        return UP_MAX
    if t < 45.6:
        return UP_MAX * (1.0 - ease((t - 42.6) / 3.0))
    return 0.0


def cam_y(t):
    return 0.0


# ------------------------------------------------------------------ build
class Film:
    def __init__(self):
        self.static = S.build_static()
        self.crowd = crowd.Crowd()
        self.stalls = props.build_stalls()
        self.lantern = props.lantern_sprite()
        # the finale: a salvo of shells that leave together and break together
        self.fin_x = [92, 120, 158, 200, 248, 296, 340, 382, 420, 448, 270]
        self.fin_y = [150, 168, 140, 176, 152, 170, 144, 172, 148, 166, 128]
        salvo = []
        for i, (x, y) in enumerate(zip(self.fin_x, self.fin_y)):
            t0 = FIN_LAUNCH + 0.03 * i
            salvo.append(dict(t0=t0, kind='peony', x=x, by=y, rise=FIN_BURST - t0,
                              col=fx.GOLD if i % 2 == 0 else fx.WHITE, col2=fx.WHITE,
                              n=110, spread=86, life=0.55, power=0.28))
        self.show = fx.Show([dict(b, t0=b['t0'] - 1.05) for b in BEATS] + salvo)
        tail = [dict(t0=39.4, kind='chrys', x=92, by=372, col=fx.GOLD, col2=fx.WHITE,
                     n=170, spread=104, life=2.6, rise=1.0),
                dict(t0=41.0, kind='peony', x=452, by=352, col=fx.TEAL, col2=fx.WHITE,
                     n=160, spread=96, life=2.4, rise=1.0),
                dict(t0=42.4, kind='willow', x=200, by=330, col=fx.GOLD, col2=fx.GOLD,
                     n=90, spread=78, life=3.0, rise=1.0, grav=110.0, drag=1.1,
                     trail=0.03, steps=10),
                dict(t0=42.6, kind='chrys', x=390, by=300, col=fx.PINK, col2=fx.WHITE,
                     n=150, spread=88, life=2.4, rise=1.0)]
        for b in tail:
            self.show.shells.append(fx.Shell(b, np.random.RandomState(int(b['t0'] * 97))))
        self.show.shells.append(fx.GatherShell(
            dict(t0=FIN_BURST, rise=0.0, x=270, by=192, col=fx.GOLD, col2=fx.WHITE,
                 text=FINALE['text'], sc=FINALE['sc'], life=5.2,
                 arabic=ST.RTL, target_w=370, bold=0,
                 centres=list(zip(self.fin_x, self.fin_y)), ring=60.0),
            np.random.RandomState(5)))
        self.bursts = self.show.burst_times()
        # a little extra sky above the canvas, for the tilt-up in the finale
        top = self.static[0:1]
        fac = np.linspace(0.76, 1.0, PAD, dtype=np.float32)[:, None, None]
        ext = np.repeat(top, PAD, axis=0) * fac
        r2 = np.random.RandomState(23)
        for _ in range(170):
            xx = r2.randint(0, MW); yy = r2.randint(0, PAD)
            b = r2.uniform(0.25, 1.0)
            ext[yy, xx] = np.clip(ext[yy, xx] + np.array([170, 186, 222], np.float32) * b, 0, 255)
        self.sky_ext = ext
        # floating lanterns on the lake
        rng = np.random.RandomState(4)
        self.float_lanterns = [(rng.uniform(20, MW - 20), rng.uniform(536, 656),
                                rng.uniform(0.35, 1.0), rng.uniform(0, 6.28)) for _ in range(16)]
        # strings of festival lanterns across the bank
        self.strings = props.STRINGS

    # ---------------------------------------------------------------- pieces
    def draw_strings(self, img, light, t, wt):
        props.draw_strings(img, light, self.lantern, t, wt)

    def draw_float_lanterns(self, img, light, t, wt):
        for i, (x, y, s, ph) in enumerate(self.float_lanterns):
            xx = x + 9 * math.sin(wt * 2 + ph) + (wt * 3.0 * s) % 30
            xx = (xx + MW) % MW
            yy = y + 1.5 * math.sin(wt * 4 + ph)
            P.over(img, *self.lantern, xx - self.lantern[0].shape[1] // 2, yy - 2)
            P.add_light(light, xx, yy, (255, 186, 108), 0.34 * s, rad=3 + 2 * s)
            # streak reflection under it
            for k in range(1, 7):
                yy2 = yy + 3 + k * 2.2 * s
                if yy2 > S.Y_WATER_NEAR - 2:
                    break
                f = (1 - k / 7.0) * 0.30 * s
                P.add_light(light, xx + math.sin(k * 0.9 + wt * 3) * 1.6, yy2,
                            (255, 170, 96), f, rad=1.6)

    def reflection(self, lit, t):
        wy = int(S.Y_HORIZON) + 3
        yend = int(S.Y_WATER_NEAR)
        xs = np.arange(MW, dtype=np.float32)
        for j, y in enumerate(range(wy, yend)):
            sy = wy - 1 - int(j / 0.62)
            if sy < 0:
                break
            row = lit[sy].copy()
            sh = int(round(2.0 * math.sin(y * 0.30 + t * 2.0) + 1.1 * math.sin(y * 0.09 - t * 1.4)))
            if sh:
                row = np.roll(row, sh, axis=0)
            # vertical streaks: the reflection breaks into columns of light
            streak = 0.55 + 0.45 * np.sin(xs * 0.19 + j * 0.85 + t * 0.8) ** 2
            streak *= 0.75 + 0.25 * np.sin(xs * 0.07 - j * 0.4 + t * 0.5)
            att = 0.58 * math.exp(-j / 240.0)
            tint = np.array([0.72, 0.80, 1.02], np.float32)
            lit[y] = lit[y] * (1 - att) + (row * streak[:, None]) * tint * att
        return lit

    # ---------------------------------------------------------------- frame
    def frame(self, t):
        wt = TAU * t
        img = self.static.copy()
        light = np.zeros((MH, MW, 3), np.float32)

        # warm glow from the stalls and the far shore
        for x in range(0, MW, 3):
            P.add_light(light, x, S.Y_HORIZON - 5, (255, 176, 110), 0.10, rad=5)
        cheer = [b for b in self.bursts if b <= t]
        # stalls at the two edges of the bank, behind the crowd
        lrgb, lal = self.stalls[0]
        P.over(img, lrgb, lal, -66, 698)
        rrgb, ral = self.stalls[1]
        P.over(img, rrgb, ral, MW - 130, 698)
        for (sx, sy) in ((-16, 760), (62, 768), (MW - 10, 760), (MW - 88, 768)):
            P.add_light(light, sx, sy, (255, 178, 100), 0.9, rad=13)
        # the crowd is a thin strip along the bottom of the frame
        self.crowd.draw(img, wt, cheer, rows=(0, 1, 2, 3))
        # warm pools of lantern light on the ground
        for (gx, gy, gp, gr) in ((-20, 860, 0.5, 26), (110, 878, 0.34, 24),
                                 (MW - 20, 860, 0.5, 26), (MW - 130, 878, 0.34, 24),
                                 (MW * 0.5, 916, 0.22, 30)):
            P.add_light(light, gx, gy, (255, 168, 96), gp, rad=gr)

        self.draw_strings(img, light, t, wt)
        self.draw_float_lanterns(img, light, t, wt)

        # fireworks
        self.show.draw(t, light, img)

        # composite light with bloom
        bloom = P.glow(light)
        lit = np.clip(img + bloom, 0, 255)
        lit = self.reflection(lit, t)
        return lit

    def window(self, t):
        lit = self.frame(t)
        y0 = cam_y(t) - up_shift(t)
        if y0 >= 0:
            i0 = int(round(y0))
            return lit[i0:i0 + P.VH]
        need = int(round(-y0))
        win = np.empty((P.VH, MW, 3), np.float32)
        win[:need] = self.sky_ext[PAD - need:]
        win[need:] = lit[0:P.VH - need]
        return win

    def overlay(self, t):
        """caption / countdown plate in screen space"""
        return caption_at(t)


# ------------------------------------------------------------------ captions
def caption_state(t):
    """returns (num, lines, gold, alpha) or None"""
    if t < 3.0:
        # the question, with a gentle fade in
        a = min(1.0, t / 0.35) if t < 2.9 else 1.0
        return (None, QUESTION, set(), a)
    for i, b in enumerate(BEATS):
        a0 = b['t0'] + 0.10
        a1 = b['t0'] + 3.50 if i < len(BEATS) - 1 else FINALE['t0'] + 0.10
        if a0 <= t < a1:
            al = min(1.0, (t - a0) / 0.08)
            return (10 - i, b['cap'], b['gold'], al)
    if FINALE['t0'] + 0.10 <= t < 41.6:
        al = min(1.0, (t - FINALE['t0'] - 0.10) / 0.12, (41.6 - t) / 0.14)
        return (0, FINALE['cap'], FINALE['gold'], al)
    if 41.6 <= t < 44.6:
        al = min(1.0, (t - 41.6) / 0.25, (44.6 - t) / 0.25)
        return (0, ST.MID_LINES, ST.MID_GOLD, al)
    if 44.9 <= t < 46.2:
        al = min(1.0, (t - 44.9) / 0.2, (46.2 - t) / 0.25)
        return (10, [' '], set(), al)
    if t >= 46.2:
        a = min(1.0, (t - 46.2) / 0.5)
        return (None, QUESTION, set(), a)
    return None


def caption_at(t):
    st = caption_state(t)
    if st is None:
        return None
    num, lines, gold, al = st
    if al <= 0.01:
        return None
    return (num, lines, gold, al)


def draw_plate(d, num, lines, gold, alpha):
    w = P.MW
    if num is not None:
        x0, y0, pw, ph = P.plate(d, lines, gold, w // 2, 34, num=num, num_sc=5, sc=3,
                                 rtl=ST.RTL, ar_px=20)
    else:
        x0, y0, pw, ph = P.plate(d, lines, gold, w // 2, 34, num=None, sc=3,
                                 rtl=ST.RTL, ar_px=20)


def render(t):
    f = FILM
    win = f.window(t).astype(np.float32)
    st = caption_at(t)
    if st is not None:
        num, lines, gold, al = st
        ov = Image.new('RGBA', (P.VW, P.VH), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        draw_plate(d, num, lines, gold, al)
        a = np.array(ov).astype(np.float32)
        a[:, :, 3] *= al
        rgb = a[:, :, :3]
        alp = (a[:, :, 3:4] / 255.0)
        win = win * (1 - alp) + rgb * alp
    win = np.clip(win, 0, 255).astype(np.uint8)
    # loop seam: the last 0.6 s dissolve into the exact opening frame
    if t >= DUR - 0.6:
        global _F0
        if _F0 is None:
            _F0 = render(0.0)
        u = (t - (DUR - 0.6)) / 0.6
        u = u * u * (3 - 2 * u)
        win = (win.astype(np.float32) * (1 - u) + _F0.astype(np.float32) * u).astype(np.uint8)
    return win


FILM = None
_F0 = None


def get_film():
    global FILM
    if FILM is None:
        FILM = Film()
    return FILM


if __name__ == '__main__':
    import sys
    get_film()
    for tv in sys.argv[1:]:
        tt = float(tv)
        fr = render(tt)
        Image.fromarray(fr).resize((P.VW * P.SCALE, P.VH * P.SCALE), Image.NEAREST).save(
            '/downloads/fw_%05.2f.png' % tt)
        print('saved', tt)

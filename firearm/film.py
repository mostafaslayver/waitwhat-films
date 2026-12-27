"""Timeline: builds every frame of the film."""
import os
import numpy as np
import px as P
import range as R
import gun as G
import caption as C
from PIL import Image

FPS = 60
DUR = 50.0
NFRAMES = int(FPS * DUR)

# Language: FILM_LANG=ar builds the Arabic cut. Everything except the on-screen
# type is identical between the two: same picture, music, shot, loop, length.
LANG = os.environ.get("FILM_LANG", "en").strip().lower()
RTL = LANG == "ar"

QUESTION_EN = "What happens when you pull the trigger?"
QUESTION_AR = "ماذا يحدث عندما تضغط الزناد؟"
QUESTION = QUESTION_AR if RTL else QUESTION_EN

CAPTIONS_EN = [
    # (start, end, text, gold word)
    (4.10, 6.30, "One squeeze fires one shot", "fires"),
    (7.20, 9.45, "The trigger releases the hammer", "hammer"),
    (10.30, 12.45, "A pin crushes the primer", "primer"),
    (12.45, 14.60, "The primer is a tiny explosive", "explosive"),
    (15.10, 17.35, "Its flame lights the powder", "flame"),
    (17.35, 19.55, "It burns, it doesn't explode", "burns"),
    (19.55, 21.75, "The gas seals the case", "seals"),
    (22.10, 24.55, "Only the bullet can move", "bullet"),
    (25.40, 27.80, "Rifling grips it and spins it", "spins"),
    (27.80, 30.10, "The spin keeps it straight", "straight"),
    (30.90, 33.35, "Barrel and slide stay locked", "locked"),
    (33.35, 35.40, "The gas bursts out: the bang", "bang"),
    (35.40, 37.00, "The flash is gas meeting air", "air"),
    (37.00, 39.20, "Recoil throws the slide back", "recoil"),
    (39.20, 41.00, "Out goes the empty case", "case"),
    (41.00, 42.60, "A fresh round slides in", "fresh"),
    (42.60, 44.70, "Ready to fire again", "again"),
    (46.60, 49.10, "The whole chain: about a millisecond", "millisecond"),
]

# Arabic (fusha) set, approved line for line against the English. Same timings.
CAPTIONS_AR = [
    (4.10, 6.30, "ضغطة واحدة تُطلق رصاصة", "تُطلق"),
    (7.20, 9.45, "الزناد يُحرّر المطرقة", "المطرقة"),
    (10.30, 12.45, "الإبرة تسحق الكبسولة", "الكبسولة"),
    (12.45, 14.60, "الكبسولة مادة متفجرة صغيرة", "متفجرة"),
    (15.10, 17.35, "لهبها يُشعل البارود", "لهبها"),
    (17.35, 19.55, "يحترق ولا ينفجر", "يحترق"),
    (19.55, 21.75, "الغاز يُحكم إغلاق الظرف", "يُحكم"),
    (22.10, 24.55, "الرصاصة وحدها تتحرك", "وحدها"),
    (25.40, 27.80, "الحلزونات تشبكها وتُديرها", "تُديرها"),
    (27.80, 30.10, "الدوران يحفظها مستقيمة", "مستقيمة"),
    (30.90, 33.35, "الماسورة والمزلق مقفلان", "مقفلان"),
    (33.35, 35.40, "الغاز يندفع خارجًا: الدوي", "الدوي"),
    (35.40, 37.00, "اللهب غاز يلتقي بالهواء", "بالهواء"),
    (37.00, 39.20, "الارتداد يدفع المزلق للخلف", "الارتداد"),
    (39.20, 41.00, "الظرف الفارغ يخرج", "الفارغ"),
    (41.00, 42.60, "طلقة جديدة تنزلق", "جديدة"),
    (42.60, 44.70, "جاهز للإطلاق مرة أخرى", "أخرى"),
    (46.60, 49.10, "السلسلة كلها: نحو مللي ثانية", "مللي"),
]

CAPTIONS = CAPTIONS_AR if RTL else CAPTIONS_EN

# ---------------------------------------------------------------- helpers
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return max(0.0, min(1.0, (t - t0) / (t1 - t0)))


def pulse(t, t0, dur):
    if t < t0 or t > t0 + dur:
        return 0.0
    k = (t - t0) / dur
    return float(np.sin(np.pi * k) ** 0.6)


def reveal(a_from, a_to, center, k, maxr=None):
    """Cross-dissolve in art space, then a single ordered dither on the
    blended frame. Neither scene is dithered on its own, so a mid-transition
    frame cannot show two dither patterns beating against each other."""
    w = ease(k)
    mix = a_from.astype(np.float32) * (1.0 - w) + a_to.astype(np.float32) * w
    # one ordered dither, applied once, on the blended frame
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    thr = (P.BAYER4[yy % 4, xx % 4] - 0.5) * 5.0
    return np.clip(mix + thr[:, :, None], 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- range state
def range_state(t, opening=True):
    st = {"bird": ("perch", 0.0), "hole": False}
    if opening:
        # trigger squeeze, then the shot
        st["trigger"] = ramp(t, 2.90, 3.38)
        if t >= 3.40:
            k = t - 3.40
            st["flash"] = max(0.0, 1 - k / 0.26) ** 0.7 if k < 0.26 else 0.0
            st["recoil"] = float(np.exp(-k * 6.5) * np.cos(k * 13.5)) if k < 1.0 else 0.0
            st["smoke"] = min(1.0, k / 2.6)
            st["case_age"] = k - 0.06 if k > 0.06 else None
            if k > 0.33:
                st["hole"] = True
                st["hit_age"] = k - 0.33
            if k > 0.05:
                st["bird"] = ("fly", min(1.0, (k - 0.05) / 1.4))
    else:
        # closing: smoke clearing, hole visible, the bird comes back
        k = t - 45.60
        st["hole"] = True
        st["smoke"] = max(0.0, 0.55 - k * 0.7)
        if t < 48.60:
            st["bird"] = ("fly", max(0.0, 1.0 - (t - 46.40) / 2.2)) if t > 46.40 else ("perch", 0.0)
        else:
            st["bird"] = ("perch", 0.0)
        st["trigger"] = 0.0
    return st


GUN_K = 1.00          # whole pistol inside the frame: grip and magazine whole, muzzle just inside the right edge
GUN_OX, GUN_OY = 8.0, 30.0


def _gun(t, st):
    """draw_gun at 1.25x, anchored so the muzzle sits near the right edge and
    the grip runs off the bottom of the frame."""
    a = G.draw_gun(t, st)
    h, w = a.shape[:2]
    sw, sh = int(round(w * GUN_K)), int(round(h * GUN_K))
    big = np.asarray(Image.fromarray(a).resize((sw, sh), Image.LANCZOS))
    out = np.full((h, w, 3), (16, 20, 28), np.uint8)
    ox, oy = int(round(GUN_OX)), int(round(GUN_OY))
    x0, y0 = max(0, ox), max(0, oy)
    sx, sy = max(0, -ox), max(0, -oy)
    cw, ch = min(sw - sx, w - x0), min(sh - sy, h - y0)
    out[y0:y0 + ch, x0:x0 + cw] = big[sy:sy + ch, sx:sx + cw]
    return out


# ---------------------------------------------------------------- cutaway state
def cutaway_state(t):
    st = dict(trigger=0.0, hammer=0.0, pin=0.0, primer=0.0, burn=0.0, gas=0.0, bulge=0.0,
              bullet_x=0.0, slide_x=0.0, barrel_drop=0.0, case_out=None, mag=6, flash=0.0,
              smoke=0.0, hand_alpha=0.0, blast=0.0)

    st["case_mode"] = "loaded"
    if t < 9.6:                              # trigger, hammer, pin
        st["trigger"] = ease(ramp(t, 7.15, 7.65))
        st["hammer"] = ease(ramp(t, 8.15, 8.75))
        st["pin"] = ease(ramp(t, 8.72, 8.90))
    elif t < 14.2:                           # (panel 1 covers this)
        st["hammer"] = 1.0
        st["pin"] = 1.0
        st["hand_alpha"] = 0.0
    elif t < 21.4:                           # (panel 2 covers this)
        st["hammer"] = 1.0
        st["pin"] = 1.0
        st["primer"] = 1.0
        st["burn"] = ramp(t, 15.0, 18.4)
        st["gas"] = ramp(t, 15.3, 19.2)
        st["bulge"] = ramp(t, 17.8, 19.6)
        st["hand_alpha"] = 0.0
    elif t < 24.5:                           # the bullet breaks free
        st["hammer"] = 1.0
        st["pin"] = 1.0
        st["primer"] = 1.0
        st["burn"] = 1.0
        st["gas"] = 1.0
        st["bulge"] = 1.0
        st["bullet_x"] = 46 * ease(ramp(t, 22.15, 24.45))
        st["hand_alpha"] = 0.0
    elif t < 30.0:                           # (panel 3 covers this)
        st["hammer"] = 1.0
        st["pin"] = 1.0
        st["primer"] = 1.0
        st["burn"] = 1.0
        st["gas"] = 1.0
        st["bulge"] = 1.0
        st["bullet_x"] = 60.0
        st["hand_alpha"] = 0.0
    elif t < 36.8:                           # accelerate, exit, blast
        st["hammer"] = 1.0
        st["pin"] = 1.0
        st["primer"] = 1.0
        st["burn"] = 1.0
        st["gas"] = 1.0 - 0.85 * ramp(t, 34.6, 36.2)
        st["bulge"] = 1.0
        st["lock_glow"] = min(1.0, ramp(t, 30.8, 31.6)) * (1 - ramp(t, 34.3, 35.0))
        k = ramp(t, 30.75, 34.60)
        st["bullet_x"] = 60 + 130.5 * (k ** 1.7)   # nose reaches the muzzle at t=34.60
        if t >= 34.60:                           # then out of the bore and off frame
            st["bullet_x"] = 190.5 + 260.0 * (t - 34.60)
        if t > 34.58:
            st["case_mode"] = "empty"            # the case stays behind, empty
        st["barrel_drop"] = ease(ramp(t, 34.75, 35.35))
        st["flash"] = pulse(t, 34.60, 0.26)
        st["blast"] = max(0.0, ramp(t, 34.78, 35.10) - ramp(t, 35.3, 36.7))
        st["smoke"] = max(0.0, ramp(t, 34.75, 36.4))
        st["hand_alpha"] = 0.0
    else:                                    # recoil + cycle
        prev_slide = cutaway_state.prev if hasattr(cutaway_state, "prev") else 0.0
        st["case_mode"] = "empty"
        st["bullet_x"] = 1000.0        # already gone; keeps the drawn value continuous
        st["hammer"] = 1.0
        st["pin"] = 0.0
        st["primer"] = 0.0
        st["burn"] = 0.0
        st["gas"] = 0.15 * (1 - ramp(t, 36.8, 38.0))
        st["bulge"] = 0.0
        st["smoke"] = max(0.0, 1.0 - ramp(t, 36.9, 40.0)) * 0.9
        # slide: back, hold, return
        back = ease(ramp(t, 36.95, 38.85))
        fwd = ease(ramp(t, 40.95, 42.30))
        bounce = 0.06 * np.exp(-max(0.0, t - 38.85) * 9) * np.sin(max(0.0, t - 38.85) * 40) if t > 38.85 else 0.0
        st["slide_x"] = 36 * (back - fwd) + 2.4 * bounce
        if t > 42.30:                        # heavier settle after the slide closes
            d = t - 42.30
            st["slide_x"] += 3.4 * np.exp(-d * 6.5) * np.sin(d * 34) * min(1.0, d * 12.0)
        st["slide_speed"] = min(1.0, abs((back - fwd) - prev_slide) * 22)
        st["barrel_drop"] = ease(ramp(t, 37.1, 37.7)) - ease(ramp(t, 42.0, 42.5))
        st["hammer"] = 1.0 - ease(ramp(t, 38.4, 39.1))
        # case out
        if t > 38.85:
            # slower tumble: the case turns about half a revolution and drifts
            # up and right, leaving the frame at its edge instead of popping out
            st["case_out"] = min(1.15, (t - 38.85) * 0.62)
            st["case_mode"] = "ejected"
        if t > 40.75:
            st["case_mode"] = "none"
        if t > 42.35:
            st["case_mode"] = "loaded"
            st["round_in"] = ease(ramp(t, 41.70, 42.35))
        st["mag"] = 6 if t < 41.7 else 5
        cutaway_state.prev = st["slide_x"]
        st["hand_alpha"] = 0.0
        st["flash"] = 0.0
        st["blast"] = 0.0
    return st


def panel1_state(t):
    return dict(pin=ease(ramp(t, 10.20, 10.95)), primer=ease(ramp(t, 10.95, 11.30)),
                burn=ramp(t, 11.35, 13.60))


def panel2_state(t):
    return dict(burn=ramp(t, 15.00, 18.40), gas=ramp(t, 15.30, 19.20), bulge=ramp(t, 17.80, 19.60))


def panel3_state(t):
    return dict(prog=ease(ramp(t, 25.20, 28.60)), spin=ramp(t, 25.60, 29.20) * 6.0)


# ---------------------------------------------------------------- stage routing
STAGES = [
    (0.00, 6.30, "range_open"),
    (6.30, 7.00, "tr_range_gun"),
    (7.00, 9.40, "gun"),
    (9.40, 10.10, "tr_gun_p1"),
    (10.10, 14.20, "p1"),
    (14.20, 14.90, "tr_p1_p2"),
    (14.90, 21.40, "p2"),
    (21.40, 22.10, "tr_p2_gun"),
    (22.10, 24.50, "gun"),
    (24.50, 25.20, "tr_gun_p3"),
    (25.20, 30.00, "p3"),
    (30.00, 30.70, "tr_p3_gun"),
    (30.70, 45.60, "gun"),
    (45.60, 46.40, "tr_gun_range"),
    (46.40, DUR, "range_close"),
]


def art_at(t):
    # find stage
    stage = STAGES[-1][2]
    for a, b, s in STAGES:
        if a <= t < b:
            stage = s
            break
    if stage == "range_open":
        return R.draw(t, range_state(t, True))
    if stage == "range_close":
        return R.draw(t - DUR, range_state(t, False))
    if stage == "gun":
        return _gun(t, cutaway_state(t))
    if stage == "p1":
        return G.panel_primer(t, panel1_state(t))
    if stage == "p2":
        return G.panel_gas(t, panel2_state(t))
    if stage == "p3":
        return G.panel_rifling(t, panel3_state(t))
    # transitions
    if stage == "tr_range_gun":
        k = ramp(t, 6.30, 7.00)
        return reveal(R.draw(t, range_state(t, True)), _gun(t, cutaway_state(t)), (150, 300), k)
    if stage == "tr_gun_p1":
        k = ramp(t, 9.40, 10.10)
        return reveal(_gun(t, cutaway_state(t)), G.panel_primer(t, panel1_state(t)), (70, 214), k)
    if stage == "tr_p1_p2":
        k = ramp(t, 14.20, 14.90)
        return reveal(G.panel_primer(t, panel1_state(t)), G.panel_gas(t, panel2_state(t)), (180, 250), k)
    if stage == "tr_p2_gun":
        k = ramp(t, 21.40, 22.10)
        return reveal(G.panel_gas(t, panel2_state(t)), _gun(t, cutaway_state(t)), (110, 230), k)
    if stage == "tr_gun_p3":
        k = ramp(t, 24.50, 25.20)
        return reveal(_gun(t, cutaway_state(t)), G.panel_rifling(t, panel3_state(t)), (170, 214), k)
    if stage == "tr_p3_gun":
        k = ramp(t, 30.00, 30.70)
        return reveal(G.panel_rifling(t, panel3_state(t)), _gun(t, cutaway_state(t)), (170, 214), k)
    if stage == "tr_gun_range":
        k = ramp(t, 45.60, 46.40)
        return reveal(_gun(t, cutaway_state(t)), R.draw(t - DUR, range_state(t, False)), (150, 260), k)
    return R.draw(t, range_state(t, True))


def caption_at(t):
    for a, b, txt, gold in CAPTIONS:
        if a <= t < b:
            return txt, gold
    return None


def stage_at(t):
    for a, b, s in STAGES:
        if a <= t < b:
            return s
    return STAGES[-1][2]


def frame(t):
    a = art_at(t)
    img = Image.fromarray(P.upscale(a))
    if t < 3.40 or t >= 49.15:
        C.draw_question(img, QUESTION, rtl=RTL)
    cap = caption_at(t)
    if cap:
        low = stage_at(t) == "gun"
        C.draw_text_block(img, cap[0].split(), gold_word=cap[1],
                          top=int(C.H * 0.330) if low else None, rtl=RTL)
    return img


if __name__ == "__main__":
    import sys, time
    times = [float(x) for x in sys.argv[1:]] or [0.0]
    for tt in times:
        t0 = time.time()
        img = frame(tt)
        import os
        _d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test")
        os.makedirs(_d, exist_ok=True)
        img.save(os.path.join(_d, f"t{tt:05.2f}.png"))
        print(f"{tt:6.2f} {time.time()-t0:.3f}s")

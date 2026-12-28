"""Timeline: builds every frame of the zipper film.

The strip is endless: the teeth travel under a slider that never reaches an end,
so the loop is seamless by construction. One tooth passes every TOOTH seconds at
every zoom, and the film is exactly 40 teeth long, so frame 0 and the last frame
are the same picture.
"""
import numpy as np
from PIL import Image

import px as P
import zipper as Z
import caption as C
import light as L

FPS = 60
DUR = 48.0
NFRAMES = int(round(FPS * DUR))
TOOTH = 1.2                     # seconds per tooth at every zoom
NTEETH = int(round(DUR / TOOTH))

QUESTION_EN = "How does a zip stay shut?"
QUESTION_AR = "كيف يُغلق السحّاب ولا ينفتح؟"

# (start, end, english, gold_en, arabic, gold_ar)
CAPTIONS = [
    (7.80, 10.60, "Every tooth is a hook", "hook",
     "كلُّ سِنٍّ خَطّاف", "خَطّاف"),
    (10.60, 13.60, "Its claw turns down behind the next", "behind",
     "مِخلَبُهُ ينزل خلف السنّ التالي", "خلف"),
    (15.00, 17.90, "The claw sits in the throat opposite", "throat",
     "المِخلَب يستقرّ في حَلْق السنّ المقابل", "حَلْق"),
    (17.90, 20.90, "Pull the tapes apart: the hooks hold", "hold",
     "اشدد الشريطين فتتمسّك الخطاطيف", "الخطاطيف"),
    (22.20, 25.10, "The slider is a wedge in a box", "wedge",
     "رأس السحّاب إسفين في صندوق", "إسفين"),
    (25.10, 28.10, "Open below it, closed above", "closed",
     "مفتوح تحته، مغلق فوقه", "مغلق"),
    (29.40, 32.30, "The wedge forces them together", "together",
     "الإسفين يضمّ الصفّين", "الإسفين"),
    (32.30, 35.30, "The claw drops into the throat", "drops",
     "المِخلَب يهبط في الحَلْق", "يهبط"),
    (36.60, 39.00, "The pull locks the slider", "locks",
     "اللسان يُثبّت رأس السحّاب", "يُثبّت"),
    (39.00, 41.40, "It cannot slide back", "back",
     "لا يعود إلى الوراء", "الوراء"),
    (42.60, 45.20, "One pull, and it holds", "holds",
     "سحبة واحدة، فيثبت", "يثبت"),
    (45.20, 47.40, "The whole thing is one strip", "strip",
     "كلُّه شريط واحد", "شريط"),
]

# scene boundaries; the transition is a 0.7 s dissolve centred on each
SCENES = [(0.00, "wide"), (7.20, "column"), (14.40, "hook"), (21.60, "cut"),
          (28.80, "wedge"), (36.00, "lock"), (42.00, "wide2")]
TRANS = 0.70


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return max(0.0, min(1.0, (t - t0) / (t1 - t0)))


def scroll_at(t, k):
    """Distance the strip has travelled, in art pixels, wrapped to one pitch so
    the drawing never runs out of teeth."""
    pitch = Z.RP * k
    return ((t / TOOTH) % 1.0) * pitch


def reveal(a_from, a_to, center, w):
    """Cross-dissolve in art space, then one ordered dither on the blended frame."""
    w = ease(w)
    mix = a_from.astype(np.float32) * (1.0 - w) + a_to.astype(np.float32) * w
    yy, xx = np.mgrid[0:P.H, 0:P.W]
    thr = (P.BAYER4[yy % 4, xx % 4] - 0.5) * 5.0
    return np.clip(mix + thr[:, :, None], 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- scenes
def scene_wide(t, phase=0.0):
    """The garment: the closed column above the slider, the open chains below,
    and the strip running through it."""
    k = 1.70
    a = P.canvas((10, 11, 17))
    st = dict(slider_y=430.0, tab=0.05 + 0.05 * np.sin(2 * np.pi * (t / 6.0 + phase)),
              k=k, scroll=scroll_at(t, k))
    return Z.jacket(a, st, t)


def scene_column(t):
    """The same drawing at 3.4x: the teeth, their claws, and nothing else."""
    k = 3.40
    a = P.canvas((10, 11, 17))
    st = dict(slider_y=1600.0, tab=0.0, k=k, scroll=scroll_at(t, k), vig=0.40, grade=0.35)
    return Z.jacket(a, st, t)


def scene_hook(t):
    """The interlock at 4.2x, then the tapes pulled apart: the hooks hold."""
    a = P.canvas((13, 15, 22))
    pull = ease(ramp(t, 18.00, 20.60))
    litv = 0.25 * (1.0 - pull)
    st = dict(k=4.2, pull=pull, lit=lambda y: litv)
    return Z.panel_hook(a, st, t)


def scene_cut(t):
    """The slider in section: open below, closed above, the wedge between."""
    a = P.canvas((13, 15, 22))
    glow = 0.20 + 0.30 * abs(np.sin(np.pi * ramp(t, 21.60, 28.80)))
    st = dict(slider_y=430.0, tab=1.15, glow=glow, k=2.2, sk=1.0)
    return Z.cut(a, st, t)


def scene_wedge(t):
    """The nose of the wedge at 3.6x: one tooth carried up and in, and locked."""
    a = P.canvas((13, 15, 22))
    ph = ease(ramp(t, 29.60, 34.60))
    return Z.panel_wedge(a, st=dict(k=3.6, ph=ph), t=t)


def scene_lock(t):
    """The pull: the tab folded down, the pin in the teeth, the slider held."""
    a = P.canvas((13, 16, 24))
    lift = 1.0 - ease(ramp(t, 37.20, 38.60))
    return Z.panel_lock(a, dict(lift=lift), t)


SCENE_FN = dict(wide=scene_wide, column=scene_column, hook=scene_hook,
                cut=scene_cut, wedge=scene_wedge, lock=scene_lock, wide2=scene_wide)


def scene_at(t):
    name = SCENES[-1][1]
    for i, (t0, nm) in enumerate(SCENES):
        t1 = SCENES[i + 1][0] if i + 1 < len(SCENES) else DUR
        if t0 <= t < t1:
            name = nm
            break
    return name


# per-scene key lights, in light.py's units: a lock scene wants a warm light at
# the mechanism, the wide shots want a cool key from the upper left
SCENE_LIGHTS = {
    "wide":   (L.KEY, L.FILL),
    "wide2":  (L.KEY, L.FILL),
    "column": (L.KEY, L.FILL),
    "hook":   (L.KEY, L.FILL),
    "cut":    (L.KEY, L.FILL, L.LOCK),
    "wedge":  (L.KEY, L.FILL, L.LOCK),
    "lock":   (L.KEY, L.LOCK),
}


def lit(name, t):
    """Draw a scene as material, then run the light pass on it."""
    return P.finish(SCENE_FN[name](t), lights=SCENE_LIGHTS.get(name, (L.KEY, L.FILL)))


def art_at(t):
    name = scene_at(t)
    # a transition centred on the boundary with the previous scene
    idx = [i for i, (t0, nm) in enumerate(SCENES) if nm == name][0]
    if idx > 0:
        b = SCENES[idx][0]
        if abs(t - b) < TRANS / 2:
            prev = SCENES[idx - 1][1]
            w = (t - (b - TRANS / 2)) / TRANS
            return reveal(lit(prev, t - 0.001), lit(name, t), (270, 430), w)
    return lit(name, t)


def caption_at(t):
    for a, b, en, gen, ar, gar in CAPTIONS:
        if a <= t < b:
            return (en, gen, ar, gar)
    return None


def frame(t, lang="en"):
    """One finished frame: draw material, run the light pass, set the type on
    the art canvas, then upscale once. Type is set at 540x960 so it lands on the
    same pixel grid as the drawing."""
    a = art_at(t)
    if t < 5.60:
        if lang == "ar":
            C.draw_question_ar(a, QUESTION_AR)
        else:
            C.draw_question_en(a, QUESTION_EN)
    cap = caption_at(t)
    if cap:
        if lang == "ar":
            C.draw_ar(a, cap[2], gold_word=cap[3])
        else:
            C.draw_en(a, cap[0], gold_word=cap[1])
    return Image.fromarray(P.upscale(a))


if __name__ == "__main__":
    import os
    import sys
    import time
    times = [float(x) for x in sys.argv[1:]] or [0.0]
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test")
    os.makedirs(d, exist_ok=True)
    for tt in times:
        t0 = time.time()
        frame(tt).save(os.path.join(d, "t%05.2f.png" % tt))
        print("%6.2f %.3fs" % (tt, time.time() - t0))

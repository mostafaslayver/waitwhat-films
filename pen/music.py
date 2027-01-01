"""The pen film's music, written to the picture.

21.5 s, one bed. Curious and mechanical, not grand: the pen comes down, writes a
line under the question, the close-up shows the ball carrying the ink out, and
the answer is that the same ball keeps the ink in. The peak sits on that answer
and the tail eases back to the level the film opens on, so the loop does not jump.

Picture, after the two 0.25 s dissolves:
  open        0.00 -  7.00   (pen lands 0.55, writes 0.85-6.30, caption 0.10-6.10)
  dissolve    6.75 -  7.00
  close-up    6.75 - 18.75   (ball rolls the whole shot, caption 8.60-11.60
                              in scene time = 15.35-18.35 in the film)
  dissolve   18.50 - 18.75
  answer     18.50 - 21.50   (the answer lands 18.65, back to the opening 21.50)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio as au

SR = au.SR
DUR = 21.5
au.N = int(SR * DUR)
N = au.N

BEAT = 0.6                      # 100 BPM: a steady hand, not a race
BAR = 4 * BEAT

D2, F2, Bb1, C2, A2 = 73.42, 87.31, 58.27, 65.41, 110.0
D3, F3, A3, Bb3, C4, D4, E4, F4, G4, A4, C5, D5, F5 = (
    146.83, 174.61, 220.0, 233.08, 261.63, 293.66, 329.63, 349.23, 392.0,
    440.0, 523.25, 587.33, 698.46)

DM = (D4, F4, A4)
BB = (Bb3, D4, F4)
FF = (F4, A4, C5)
CC = (C4, E4, G4)

# picture events
T_LAND = 0.55          # the pen touches the paper
T_WRITE0, T_WRITE1 = 0.85, 6.30
T_IN = 6.75            # the dissolve into the close-up
T_ANS = 18.65          # the answer lands
T_TAIL = 19.40


def bt(bar, beat=0.0):
    return bar * BAR + beat * BEAT


def scritch(dur=0.05, amp=0.06, f=3200.0):
    """The nib dragging on the paper."""
    n = int(dur * SR)
    return au.band(au.noise(n), f * 0.5, f * 2.2) * au.env(n, 0.001, dur * 0.35) * amp


def bed(freqs, dur, amp=1.0, att=0.30, rel=0.60):
    """A held chord that does not beat. The shared pad detunes each note three
    ways, which hollows out every couple of seconds; this one is steady, so the
    level comes from the arrangement rather than from a slow wobble."""
    n = int(dur * SR)
    t = au.t_axis(n)
    s = np.zeros(n)
    for f in freqs:
        s += (np.sin(2 * np.pi * f * t)
              + 0.34 * np.sin(2 * np.pi * 2 * f * t + 0.7)
              + 0.16 * np.sin(2 * np.pi * 3 * f * t + 1.3))
    e = np.minimum(1.0, t / max(att, 1e-3)) * np.minimum(1.0, (dur - t) / max(rel, 1e-3))
    return s / (len(freqs) * 1.5) * e * amp


def build():
    mix = np.zeros((2, N))
    sfx = np.zeros((2, N))

    # ---- harmony: Dm Bb F C, twice; the peak turns home to Dm
    prog = [DM, BB, FF, CC, DM, BB, FF, CC]
    roots = [D2, Bb1, F2, C2, D2, Bb1, F2, C2]
    for b, ch in enumerate(prog):
        if b == 0:
            amp, att, rel = 0.30, 0.03, 0.9
        elif b < 3:
            amp, att, rel = 0.26, 0.40, 0.7
        elif b < 7:
            amp, att, rel = 0.28, 0.30, 0.6
        else:
            amp, att, rel = 0.26, 0.40, 0.8
        au.place(mix, bed(list(ch), BAR + 0.5, amp, att=att, rel=rel), bt(b), 1.0, 0.0)

    # ---- the pen lands: a soft contact and a breath of paper
    au.place(mix, au.kick(0.30, 132, 50, 0.34), T_LAND, 1.0, 0.0)
    au.place(sfx, au.tick(0.05, 1900, 0.20), T_LAND + 0.005, 1.0, -0.06)
    au.place(sfx, au.fabric(0.40, 0.10), T_LAND + 0.01, 1.0, 0.0)

    # ---- the line being written: the nib scratches, the hand is steady
    t = T_WRITE0
    k = 0
    while t < T_WRITE1 - 0.05:
        au.place(sfx, scritch(0.05, 0.055 + 0.02 * (k % 2), 2900 + 500 * (k % 3)),
                 t, 1.0, -0.22 + 0.44 * (k % 2))
        t += 0.265
        k += 1

    # ---- the groove, from the first bar under the writing
    for b in range(0, 8):
        r = roots[b]
        ch = prog[b]
        loud = 1.0 if bt(b) < 16.8 else 0.75
        if b == 0:
            # the first bar carries the writing: a shaker and the marimba figure,
            # no kick yet, so the film does not open on a hole
            for i in range(4):
                au.place(mix, au.shaker(0.09, 0.15 if i % 2 == 0 else 0.09),
                         bt(b, i + 0.5), 1.0, 0.26 - 0.13 * (i % 2))
            for j, nt in enumerate(ch):
                au.place(mix, au.marimba(nt * 2, 0.50, 0.065),
                         bt(b, 0.5 + j * 0.85), 1.0, -0.18 + 0.12 * j)
            continue
        au.place(mix, au.kick(0.32, 118, 46, 0.29 * loud), bt(b, 0), 1.0, 0.0)
        au.place(mix, au.kick(0.28, 110, 44, 0.24 * loud), bt(b, 2.5), 1.0, 0.0)
        au.place(mix, au.bass(r, 0.80, 0.34 * loud), bt(b, 0), 1.0, 0.0)
        au.place(mix, au.bass(r * 1.5, 0.40, 0.18 * loud), bt(b, 2), 1.0, 0.0)
        au.place(mix, au.bass(r * 2, 0.36, 0.15 * loud), bt(b, 3), 1.0, 0.0)
        for i in range(4):
            acc = 0.17 if i % 2 == 0 else 0.10
            au.place(mix, au.shaker(0.09, acc * loud), bt(b, i + 0.5), 1.0,
                     0.26 - 0.13 * (i % 2))
        # the marimba figure: the ball turning over, four to the bar
        for j, nt in enumerate(ch):
            au.place(mix, au.marimba(nt * 2, 0.50, 0.075 * loud),
                     bt(b, 0.5 + j * 0.85), 1.0, -0.18 + 0.12 * j)

    # ---- into the close-up: a soft lift, not a hit
    au.place(sfx, au.whoosh(0.75, 0.16, 500, 2600), T_IN - 0.65, 1.0, 0.0)
    au.place(mix, au.ep(D4, 1.6, 0.16), T_IN + 0.15, 1.0, -0.10)

    # ---- the close-up carries strings under the groove
    for b in (4, 5, 6):
        au.place(mix, au.strings(list(prog[b]), BAR + 0.3, 0.26), bt(b), 1.0, 0.0)

    # ---- the build to the answer: the pulse tightens, a riser, then it lands
    t = bt(7)
    while t < T_ANS - 0.05:
        au.place(mix, au.kick(0.30, 114, 44, 0.26), t, 1.0, 0.0)
        au.place(mix, au.bass(D2, 0.55, 0.22), t, 1.0, 0.0)
        au.place(mix, au.tick(0.05, 3300, 0.09), t + BEAT * 0.5, 1.0, -0.24)
        t += BEAT
    au.place(sfx, au.whoosh(0.9, 0.24, 400, 3600), T_ANS - 0.9, 1.0, 0.0)

    # the answer: the ball keeps the ink in
    au.place(mix, au.taiko(0.55, 0.44), T_ANS, 1.0, 0.0)
    au.place(sfx, au.crash(1.5, 0.34), T_ANS, 1.0, 0.0)
    au.place(sfx, au.kick(0.55, 150, 40, 0.55), T_ANS, 1.0, 0.0)
    au.place(mix, au.strings(list(DM), 2.3, 0.26), T_ANS + 0.04, 1.0, 0.0)
    au.place(mix, bed(list(DM), 2.4, 0.28, att=0.20, rel=0.7), T_ANS + 0.05, 1.0, 0.0)
    au.place(mix, au.ep(A4, 2.0, 0.22), T_ANS + 0.08, 1.0, -0.10)

    # ---- the let-go and the settle back to the opening level
    au.place(sfx, au.fabric(0.7, 0.16), T_TAIL, 1.0, 0.0)
    au.place(mix, au.ep(F4, 1.6, 0.15), T_TAIL + 0.12, 1.0, 0.12)
    t = T_TAIL + BEAT * 0.5
    while t < DUR - 0.25:
        g = 0.24 * max(0.0, min(1.0, (DUR - 0.4 - t) / 1.1))
        au.place(mix, au.kick(0.30, 112, 44, g), t, 1.0, 0.0)
        au.place(mix, au.bass(D2, 0.6, g * 0.8), t, 1.0, 0.0)
        au.place(mix, au.shaker(0.09, g * 0.4), t + BEAT * 0.5, 1.0, 0.20)
        t += BEAT
    au.place(mix, au.marimba(D5, 1.0, 0.07), DUR - 1.5, 1.0, -0.14)
    # the tail holds the opening chord at the opening level, so the loop lands on
    # the same bed it started on: same chord, same loudness, no step at the seam
    au.place(mix, bed(list(DM), 2.2, 0.30, att=0.10, rel=0.02), DUR - 1.1, 1.0, 0.0)
    return mix, sfx


if __name__ == "__main__":
    mix, sfx = build()
    out = au.master(mix, sfx)
    path = sys.argv[1] if len(sys.argv) > 1 else "/downloads/pen_music.wav"
    au.write_wav(path, out)
    rms = 20 * np.log10(np.sqrt(np.mean(out ** 2)) + 1e-12)
    pk = 20 * np.log10(np.max(np.abs(out)) + 1e-12)
    print("wrote %s  rms %.1f dBFS  peak %.1f dBFS  %.2f s" % (path, rms, pk, DUR))

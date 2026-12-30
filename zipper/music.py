"""The zipper film's music, written to the picture.

21.5 s, one bed. It carries the three scenes as one piece: the seam snaps shut
under the question, the close-up explains it, and the payoff is the pull that
fails to open it. The peak sits on that pull and the tail eases back to the
level the film opens on, so the loop does not jump.

Picture, after the two 0.25 s dissolves:
  open        0.00 -  7.00   (seam slams shut at 0.46)
  dissolve    6.75 -  7.00
  close-up    6.75 - 18.75   (tape on 7.65-9.35, small pull 12.05-13.55,
                              snap 15.25, drag 15.50-17.65)
  dissolve   18.50 - 18.75
  answer     18.50 - 21.50   (caption 18.70-20.20, back to the opening 21.50)
"""
import os
import sys

import numpy as np

import audio as au

SR = au.SR
DUR = 21.5
au.N = int(SR * DUR)
N = au.N

BEAT = 0.5                      # 120 BPM: forward, not frantic
BAR = 4 * BEAT
A3, C4, E4, F4, A4, C5, E5, G4, B4, D5 = (220.0, 261.63, 329.63, 349.23, 440.0,
                                          523.25, 659.26, 392.0, 493.88, 587.33)
A2, F2, G2, C3, E2, D3 = 110.0, 87.31, 98.0, 130.81, 82.41, 146.83

AM = (A3, C4, E4)
FF = (F4, A4, C5)
GG = (G4, B4, D5)
CC = (C4, E4, G4)

# picture events
T_SNAP = 0.46          # the seam slams shut
T_IN0, T_IN1 = 6.75, 9.35        # the tape goes on in the macro
T_PULL0, T_PULL1 = 12.05, 13.55  # the small pull
T_REL = 15.25                    # the snap that will not open
T_DRAG0, T_DRAG1 = 15.50, 17.65  # the drag
T_BIGPULL0, T_BIGPULL1 = 17.65, 18.65
T_PEAK = 18.65         # the answer lands: the seam is shut and stays shut
T_LETGO = 19.40
T_SETTLE = 19.75


def bt(bar, beat=0.0):
    return bar * BAR + beat * BEAT


def build():
    mix = np.zeros((2, N))
    sfx = np.zeros((2, N))

    # ---- harmony, bar by bar: Am F C G, twice, then the tail
    prog = [AM, FF, CC, GG, AM, FF, CC, GG, AM, FF, GG]
    roots = [A2, F2, C3, G2, A2, F2, C3, G2, A2, F2, G2]
    for b, ch in enumerate(prog):
        if b < 3:
            amp, att, rel = 0.17, 0.55, 0.8
        elif b < 8:
            amp, att, rel = 0.21, 0.35, 0.6
        elif b < 10:
            amp, att, rel = 0.20, 0.5, 0.9
        else:
            amp, att, rel = 0.15, 0.6, 1.2
        au.place(mix, au.pad(list(ch), BAR + 0.6, amp, att=att, rel=rel), bt(b), 1.0, 0.0)

    # ---- the seam slams shut: a hit and a metal catch
    au.place(sfx, au.kick(0.5, 150, 42, 0.85), T_SNAP, 1.0, 0.0)
    au.place(sfx, au.metal_click(0.55, 2600), T_SNAP + 0.01, 1.0, 0.10)
    au.place(sfx, au.fabric(0.7, 0.5), T_SNAP + 0.02, 1.0, 0.0)
    au.place(mix, au.ep(A4, 1.8, 0.26), 0.30, 1.0, -0.12)
    au.place(mix, au.ep(C5, 1.6, 0.20), 1.40, 1.0, 0.10)

    # ---- the groove, from the slam into the macro pull: 120 BPM, kick on the bar
    for b in range(0, 7):
        r = roots[b]
        ch = prog[b]
        if bt(b) < T_SNAP + 0.2:
            continue
        au.place(mix, au.kick(0.34, 116, 44, 0.46), bt(b, 0), 1.0, 0.0)
        au.place(mix, au.kick(0.30, 108, 42, 0.30), bt(b, 2.5), 1.0, 0.0)
        au.place(mix, au.bass(r, 0.85, 0.40), bt(b, 0), 1.0, 0.0)
        au.place(mix, au.bass(r * 1.5, 0.42, 0.22), bt(b, 2), 1.0, 0.0)
        au.place(mix, au.bass(r * 2, 0.38, 0.18), bt(b, 3), 1.0, 0.0)
        for i in range(4):
            acc = 0.20 if i % 2 == 0 else 0.11
            au.place(mix, au.shaker(0.09, acc), bt(b, i + 0.5), 1.0, 0.28 - 0.14 * (i % 2))
        # a marimba figure that answers the drawing
        for j, nt in enumerate(ch):
            au.place(mix, au.marimba(nt * 2, 0.55, 0.085), bt(b, 1 + j * 0.75), 1.0,
                     -0.2 + 0.2 * j)

    # ---- the close-up: the tape, the small pull, the snap
    au.place(sfx, au.fabric(0.9, 0.28), T_IN1, 1.0, 0.0)
    au.place(sfx, au.whoosh(1.1, 0.34, 260, 3200), T_PULL0 - 0.4, 1.0, 0.0)
    au.place(sfx, au.fabric(0.9, 0.34), T_PULL1, 1.0, 0.0)
    au.place(mix, au.taiko(0.5, 0.34), T_PULL1, 1.0, 0.0)
    au.place(sfx, au.crash(1.2, 0.26), T_REL, 1.0, 0.0)
    au.place(mix, au.ep(E5, 1.2, 0.18), T_REL + 0.1, 1.0, 0.14)
    # the drag: a second, higher riser out of the snap
    au.place(sfx, au.whoosh(1.6, 0.36, 320, 4600), T_DRAG0 - 0.3, 1.0, 0.0)

    # ---- the closing: strings come in, the big pull, the peak
    for k, t0 in enumerate([bt(8), bt(9)]):
        ch = (AM, FF)[k]
        au.place(mix, au.strings(list(ch), BAR + 0.4, 0.20), t0, 1.0, 0.0)
    # the floor under the build: the pulse never stops on the way to the peak
    t = bt(7)
    while t < T_BIGPULL0:
        au.place(mix, au.kick(0.30, 112, 42, 0.24), t, 1.0, 0.0)
        au.place(mix, au.bass(A2, 0.6, 0.22), t, 1.0, 0.0)
        au.place(mix, au.shaker(0.09, 0.13), t + BEAT, 1.0, 0.24)
        au.place(mix, au.tick(0.05, 3200, 0.10), t + BEAT * 0.5, 1.0, -0.26)
        t += BEAT
    au.place(sfx, au.whoosh(1.5, 0.42, 220, 4200), T_BIGPULL0 - 0.5, 1.0, 0.0)
    # the peak: the panels come apart and nothing opens
    au.place(mix, au.taiko(0.6, 0.62), T_PEAK, 1.0, 0.0)
    au.place(sfx, au.crash(1.8, 0.50), T_PEAK, 1.0, 0.0)
    au.place(sfx, au.kick(0.6, 150, 40, 0.80), T_PEAK, 1.0, 0.0)
    au.place(mix, au.strings(list(AM), 2.4, 0.30), T_PEAK + 0.05, 1.0, 0.0)
    au.place(mix, au.ep(A4, 2.2, 0.30), T_PEAK + 0.10, 1.0, -0.10)
    # the load, held for a second, with the pulse still under it
    t = T_PEAK + BEAT
    while t < T_LETGO - 0.05:
        au.place(mix, au.kick(0.32, 110, 42, 0.30), t, 1.0, 0.0)
        au.place(mix, au.bass(A2, 0.7, 0.30), t, 1.0, 0.0)
        t += BEAT

    # ---- the let-go and the settle back to the opening level
    au.place(sfx, au.fabric(0.8, 0.30), T_LETGO, 1.0, 0.0)
    au.place(mix, au.ep(C5, 2.0, 0.20), T_LETGO + 0.15, 1.0, 0.12)
    au.place(mix, au.marimba(A4, 1.2, 0.10), T_SETTLE, 1.0, -0.15)
    au.place(mix, au.ep(A4, 1.8, 0.16), DUR - 1.9, 1.0, 0.0)
    # the tail keeps its pulse: the picture is still moving and the loop must not
    # drop into a hole on the way back to the first frame
    au.place(mix, au.pad(list(AM), 2.4, 0.20, att=0.25, rel=0.5), 19.55, 1.0, 0.0)
    t = T_SETTLE
    k = 0
    while t < DUR - 0.12:
        au.place(mix, au.kick(0.32, 112, 42, 0.26), t, 1.0, 0.0)
        au.place(mix, au.bass(A2, 0.7, 0.26), t, 1.0, 0.0)
        au.place(mix, au.shaker(0.09, 0.10), t + BEAT, 1.0, 0.22)
        if k % 2 == 0:
            au.place(mix, au.marimba(C5, 0.9, 0.075), t + BEAT * 0.75, 1.0, -0.18)
        t += BEAT
        k += 1
    return mix, sfx


if __name__ == "__main__":
    mix, sfx = build()
    out = au.master(mix, sfx)
    path = sys.argv[1] if len(sys.argv) > 1 else "/downloads/zipper_music.wav"
    au.write_wav(path, out)
    rms = 20 * np.log10(np.sqrt(np.mean(out ** 2)) + 1e-12)
    pk = 20 * np.log10(np.max(np.abs(out)) + 1e-12)
    print("wrote %s  rms %.1f dBFS  peak %.1f dBFS  %.2f s" % (path, rms, pk, DUR))

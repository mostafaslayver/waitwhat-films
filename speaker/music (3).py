"""The speaker film's music, written to the picture.

21.5 s, one bed. A steady throb under the driver, a mechanical tick for the coil
as the current reverses, and the answer landing at 18.65. The tail comes back to
the level the film opens on, so the loop does not step.

Picture, after the two 0.25 s dissolves:
  wide        0.00 -  7.00   cone pulses every 1.5 s, caption 0.10-6.10
  dissolve    6.75 -  7.00
  macro       6.75 - 18.75   current reverses every 0.75 s, caption 15.35-18.35
  dissolve   18.50 - 18.75
  answer     18.50 - 21.50   the answer lands 18.65, back to the opening 21.50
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

BEAT = 0.6                      # 100 BPM
BAR = 4 * BEAT
PULSE = 1.5                     # the cone's period in the picture

E2, C3, G2, D3 = 82.41, 130.81, 98.0, 146.83
E3, G3, B3, C4, D4, E4, Fs4, G4, A4, B4, C5, D5, E5 = (
    164.81, 196.0, 246.94, 261.63, 293.66, 329.63, 369.99, 392.0, 440.0,
    493.88, 523.25, 587.33, 659.26)

EM = (E4, G4, B4)
CC = (C4, E4, G4)
GG = (G4, B4, D5)
DD = (D4, Fs4, A4)

T_ANS = 18.65
T_TAIL = 19.40


def bt(bar, beat=0.0):
    return bar * BAR + beat * BEAT


def bed(freqs, dur, amp=1.0, att=0.30, rel=0.60):
    """A held chord that does not beat: the level comes from the arrangement,
    not from a slow wobble between detuned voices."""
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

    prog = [EM, CC, GG, DD, EM, CC, GG, DD]
    roots = [E2, C3, G2, D3, E2, C3, G2, D3]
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

    # ---- the cone's throb: a soft low hit on every pulse of the picture
    t = 0.0
    while t < T_ANS - 0.2:
        g = 0.30 if t < 6.75 else 0.34
        au.place(mix, au.kick(0.34, 120, 46, g), t, 1.0, 0.0)
        au.place(mix, au.bass(roots[int(t // BAR) % 8], 0.9, 0.26), t, 1.0, 0.0)
        t += PULSE

    # ---- the groove
    for b in range(0, 8):
        r = roots[b]
        ch = prog[b]
        loud = 1.0 if bt(b) < 16.8 else 0.8
        for i in range(4):
            acc = 0.15 if i % 2 == 0 else 0.09
            au.place(mix, au.shaker(0.09, acc * loud), bt(b, i + 0.5), 1.0,
                     0.24 - 0.12 * (i % 2))
        for j, nt in enumerate(ch):
            au.place(mix, au.marimba(nt * 2, 0.45, 0.070 * loud),
                     bt(b, 0.5 + j * 0.85), 1.0, -0.18 + 0.12 * j)
        au.place(mix, au.bass(r * 1.5, 0.40, 0.16 * loud), bt(b, 2), 1.0, 0.0)
        au.place(mix, au.bass(r * 2, 0.36, 0.13 * loud), bt(b, 3), 1.0, 0.0)

    # ---- the coil: a tick every time the current reverses, in the macro only
    t = 6.75 + 0.375
    k = 0
    while t < 18.45:
        au.place(sfx, au.tick(0.05, 2600 if k % 2 else 3200, 0.075), t, 1.0,
                 -0.22 if k % 2 else 0.22)
        t += 0.75
        k += 1

    # ---- into the macro, and the build to the answer
    au.place(sfx, au.whoosh(0.7, 0.16, 500, 2600), 6.75 - 0.65, 1.0, 0.0)
    au.place(mix, au.ep(E4, 1.5, 0.15), 6.90, 1.0, -0.10)
    for b in (4, 5, 6):
        au.place(mix, au.strings(list(prog[b]), BAR + 0.3, 0.22), bt(b), 1.0, 0.0)
    t = bt(7)
    while t < T_ANS - 0.05:
        au.place(mix, au.kick(0.30, 114, 44, 0.24), t, 1.0, 0.0)
        au.place(mix, au.bass(E2, 0.55, 0.20), t, 1.0, 0.0)
        t += BEAT
    au.place(sfx, au.whoosh(0.9, 0.24, 400, 3600), T_ANS - 0.9, 1.0, 0.0)

    # ---- the answer
    au.place(mix, au.taiko(0.55, 0.40), T_ANS, 1.0, 0.0)
    au.place(sfx, au.crash(1.5, 0.32), T_ANS, 1.0, 0.0)
    au.place(sfx, au.kick(0.55, 150, 40, 0.52), T_ANS, 1.0, 0.0)
    au.place(mix, au.strings(list(EM), 2.3, 0.34), T_ANS + 0.04, 1.0, 0.0)
    au.place(mix, bed(list(EM), 2.4, 0.30, att=0.20, rel=0.7), T_ANS + 0.05, 1.0, 0.0)
    au.place(mix, au.ep(B4, 2.0, 0.22), T_ANS + 0.08, 1.0, -0.10)

    # ---- the let-go and the settle back to the opening level
    au.place(sfx, au.fabric(0.7, 0.14), T_TAIL, 1.0, 0.0)
    au.place(mix, au.ep(G4, 1.6, 0.15), T_TAIL + 0.12, 1.0, 0.12)
    # the throb keeps its own spacing to the last frame, so the half-second the
    # loop lands on carries the same hit the first half-second opens on
    t = T_TAIL + 0.1
    while t < DUR - 0.1:
        g = 0.30
        au.place(mix, au.kick(0.32, 118, 46, g), t, 1.0, 0.0)
        au.place(mix, au.bass(E2, 0.6, g * 0.85), t, 1.0, 0.0)
        t += PULSE
    au.place(mix, au.marimba(E5, 1.0, 0.07), DUR - 1.5, 1.0, -0.14)
    # the tail holds the opening chord at the opening level: same chord, same
    # loudness, no step at the loop seam
    au.place(mix, bed(list(EM), 2.2, 0.30, att=0.10, rel=0.02), DUR - 1.1, 1.0, 0.0)
    return mix, sfx


if __name__ == "__main__":
    mix, sfx = build()
    out = au.master(mix, sfx)
    path = sys.argv[1] if len(sys.argv) > 1 else "/downloads/spk_music.wav"
    au.write_wav(path, out)
    rms = 20 * np.log10(np.sqrt(np.mean(out ** 2)) + 1e-12)
    pk = 20 * np.log10(np.max(np.abs(out)) + 1e-12)
    print("wrote %s  rms %.1f dBFS  peak %.1f dBFS  %.2f s" % (path, rms, pk, DUR))

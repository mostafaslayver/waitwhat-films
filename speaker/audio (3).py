"""Music and sound for the zipper film. 48 kHz stereo, exactly 48.0 s.

Two beds, same harmony and same length, so either can be dropped on the film:
  A "ratchet"  - the beat is the tooth: one tick every two beats, 100 BPM
  B "warm"     - no tick grid, a slower electric-piano pulse and a soft shaker
The tooth in the picture passes every 1.2 s, which is exactly two beats, so in
bed A the music and the drawing tick together.
"""
import os
import wave
import numpy as np

SR = 48000
DUR = 48.0
N = int(SR * DUR)
rng = np.random.RandomState(7)

BEAT = 0.6
BAR = 4 * BEAT          # 2.4 s, 20 bars


# ---------------------------------------------------------------- primitives
def t_axis(n):
    return np.arange(n) / SR


def env(n, a=0.005, d=0.3):
    t = t_axis(n)
    return np.exp(-t / max(d, 1e-4)) * (1 - np.exp(-t / max(a, 1e-4)))


def sine(f, n, phase=0.0):
    return np.sin(2 * np.pi * f * t_axis(n) + phase)


def noise(n):
    return rng.randn(n)


def band(x, lo=None, hi=None, soft=0.25):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.ones_like(f)
    if lo:
        k = np.clip((f - lo * (1 - soft)) / (lo * soft + 1e-6), 0, 1)
        m *= 0.5 - 0.5 * np.cos(np.pi * k)
    if hi:
        k = np.clip((hi * (1 + soft) - f) / (hi * soft + 1e-6), 0, 1)
        m *= 0.5 - 0.5 * np.cos(np.pi * k)
    return np.fft.irfft(X * m, n)


def place(mix, sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    m = min(len(sig), N - i0)
    l = np.sqrt((1 - pan) / 2) * 1.414
    r = np.sqrt((1 + pan) / 2) * 1.414
    mix[0, i0:i0 + m] += sig[:m] * gain * l
    mix[1, i0:i0 + m] += sig[:m] * gain * r


def note(f, dur, amp=1.0, harm=(1.0, 0.5, 0.25, 0.12)):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.zeros(n)
    for i, h in enumerate(harm):
        s += h * np.sin(2 * np.pi * f * (i + 1) * t)
    return s * env(n, 0.006, dur * 0.45) * amp


def ep(f, dur, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    mod = np.sin(2 * np.pi * f * 2.0 * t) * 1.4 * np.exp(-t / (dur * 0.35))
    s = np.sin(2 * np.pi * f * t + mod)
    return s * env(n, 0.008, dur * 0.55) * amp


def marimba(f, dur, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 4.0 * t)
    return s * env(n, 0.002, dur * 0.22) * amp


def bass(f, dur, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t)
    return s * env(n, 0.01, dur * 0.6) * amp


def pad(freqs, dur, amp=1.0, att=0.4, rel=0.6):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.zeros(n)
    for f in freqs:
        for d in (-0.35, 0.0, 0.35):
            s += np.sin(2 * np.pi * (f + d) * t)
    e = np.minimum(1.0, t / max(att, 1e-3)) * np.minimum(1.0, (dur - t) / max(rel, 1e-3))
    return s / (len(freqs) * 3) * e * amp


def strings(freqs, dur, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.zeros(n)
    for f in freqs:
        for h in (1, 2, 3):
            s += np.sin(2 * np.pi * f * h * t + rng.rand() * 6.28) / h
    e = np.minimum(1.0, t / 0.18) * np.minimum(1.0, (dur - t) / 0.4)
    return s / (len(freqs) * 2) * e * amp


def kick(dur=0.35, f0=120, f1=44, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    f = f1 + (f0 - f1) * np.exp(-t * 26)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, dur * 0.3) * amp


def taiko(dur=0.45, amp=1.0):
    n = int(dur * SR)
    s = band(noise(n), 80, 900) * env(n, 0.004, dur * 0.25)
    return (s + 0.6 * kick(dur, 90, 40, 1.0)) * amp


def tick(dur=0.06, f=2400, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = band(noise(n), f * 0.6, f * 1.8) + 0.6 * np.sin(2 * np.pi * f * t)
    return s * env(n, 0.001, dur * 0.25) * amp


def metal_click(amp=1.0, f=3000):
    n = int(0.12 * SR)
    t = t_axis(n)
    s = sum(np.sin(2 * np.pi * f * r * t) / (i + 1) for i, r in enumerate((1.0, 1.63, 2.41, 3.17)))
    return (s * 0.4 + band(noise(n), 2000, 9000) * 0.5) * env(n, 0.001, 0.03) * amp


def shaker(dur=0.09, amp=1.0):
    n = int(dur * SR)
    return band(noise(n), 4000, 12000) * env(n, 0.004, dur * 0.4) * amp


def crash(dur=1.4, amp=1.0):
    n = int(dur * SR)
    return band(noise(n), 3000, 14000) * env(n, 0.002, dur * 0.35) * amp


def whoosh(dur=1.6, amp=1.0, f0=300, f1=5000):
    n = int(dur * SR)
    t = t_axis(n)
    x = noise(n)
    out = np.zeros(n)
    steps = 12
    for i in range(steps):
        a, b = i / steps, (i + 1) / steps
        seg = x[int(a * n):int(b * n)]
        c = f0 + (f1 - f0) * (a ** 1.5)
        out[int(a * n):int(b * n)] = band(seg, c * 0.5, c * 1.5)[:len(seg)]
    return out * np.minimum(1.0, t / (dur * 0.5)) * amp


def fabric(dur, amp=1.0):
    n = int(dur * SR)
    return band(noise(n), 400, 2600) * env(n, 0.25, dur * 0.9) * amp


# ---------------------------------------------------------------- harmony
A3, C4, E4, F4, A4, C5, E5, G4, B4, D5 = 220.0, 261.63, 329.63, 349.23, 440.0, 523.25, 659.26, 392.0, 493.88, 587.33
A2, F2, G2 = 110.0, 87.31, 98.0

PROG = [  # (chord, root) per bar, 20 bars
    ((A3, C4, E4), A2), ((A3, C4, E4), A2), ((A3, C4, E4), A2),
    ((F4, A4, C5), F2), ((F4, A4, C5), F2), ((F4, A4, C5), F2),
    ((G4, B4, D5), G2), ((G4, B4, D5), G2),
    ((A3, C4, E4), A2), ((A3, C4, E4), A2), ((A3, C4, E4), A2),
    ((F4, A4, C5), F2), ((F4, A4, C5), F2),
    ((G4, B4, D5), G2), ((G4, B4, D5), G2),
    ((A3, C4, E4), A2), ((A3, C4, E4), A2), ((F4, A4, C5), F2),
    ((G4, B4, D5), G2), ((A3, C4, E4), A2),
]

# where things happen in the picture
T_GROOVE = 7.2        # the column close-up
T_HOOK = 14.4         # the interlock
T_CUT = 21.6          # the cutaway
T_WEDGE = 28.8        # the catch
T_CATCH = 34.6        # the tooth locks
T_LOCK = 36.0         # the pull
T_PIN = 38.6          # the pin drops
T_OUT = 42.0          # back to the garment


def bt(bar, beat=0.0):
    return bar * BAR + beat * BEAT


def build(bed="A"):
    mix = np.zeros((2, N))
    sfx = np.zeros((2, N))

    # ---- pads and harmony, every bar
    for b, (ch, rt) in enumerate(PROG):
        amp = 0.20 if b < 3 or b >= 17 else 0.24
        place(mix, pad(list(ch), BAR + 0.5, amp, att=0.5, rel=0.7), bt(b), 1.0, 0.0)

    # ---- intro: the garment, no beat yet
    place(mix, ep(A4, 1.6, 0.30), 0.30, 1.0, -0.15)
    place(mix, ep(C5, 1.6, 0.24), 1.50, 1.0, 0.10)
    place(mix, ep(E5, 2.0, 0.20), 3.10, 1.0, 0.0)
    place(mix, ep(A4, 2.0, 0.22), 5.10, 1.0, -0.10)
    place(mix, marimba(E5, 0.8, 0.12), 2.30, 1.0, 0.25)
    place(mix, marimba(A4, 0.8, 0.10), 4.20, 1.0, -0.25)

    # ---- the groove (7.2 - 28.8)
    for b in range(3, 12):
        ch, rt = PROG[b]
        if bed == "A":
            # the beat is the tooth: a tick on every beat, two beats per tooth
            place(mix, kick(0.32, 118, 46, 0.50), bt(b, 0), 1.0, 0.0)
            place(mix, kick(0.30, 110, 44, 0.34), bt(b, 2), 1.0, 0.0)
            place(mix, bass(rt, 0.9, 0.42), bt(b, 0), 1.0, 0.0)
            place(mix, bass(rt * 2, 0.5, 0.26), bt(b, 2), 1.0, 0.0)
            place(mix, bass(rt * 1.5, 0.4, 0.20), bt(b, 3), 1.0, 0.0)
            for i in range(4):
                acc = 0.24 if i % 2 == 0 else 0.13
                place(mix, tick(0.05, 2500 if i % 2 == 0 else 2000, acc), bt(b, i), 1.0,
                      0.30 - 0.15 * (i % 2))
            place(mix, tick(0.04, 3200, 0.10), bt(b, 1.2), 1.0, -0.25)
        else:
            # warmer: no tick grid, the pulse comes from the piano and a shaker
            place(mix, kick(0.40, 100, 40, 0.26), bt(b, 0), 1.0, 0.0)
            place(mix, kick(0.36, 96, 38, 0.17), bt(b, 2.5), 1.0, 0.0)
            place(mix, bass(rt, 1.7, 0.32), bt(b, 0), 1.0, 0.0)
            place(mix, bass(rt * 1.5, 0.9, 0.19), bt(b, 2), 1.0, 0.0)
            place(mix, ep(ch[0] * 2, 1.1, 0.22), bt(b, 1), 1.0, -0.22)
            place(mix, ep(ch[1] * 2, 1.1, 0.17), bt(b, 3), 1.0, 0.22)
            place(mix, ep(ch[2] * 2, 1.4, 0.12), bt(b, 2), 1.0, 0.0)
            for i in range(8):
                place(mix, shaker(0.07, 0.09 if i % 2 == 0 else 0.05), bt(b, i * 0.5), 1.0,
                      0.30 - 0.10 * (i % 3))
        # arpeggio in the detail panels only
        if T_HOOK <= bt(b) < T_OUT:
            notes = [ch[0] * 2, ch[1] * 2, ch[2] * 2, ch[1] * 2]
            for i, f in enumerate(notes):
                place(mix, marimba(f, 0.7, 0.13), bt(b, i), 1.0, -0.30 + 0.20 * i)
        if bt(b) >= T_CUT:
            place(mix, strings([c / 2 for c in ch], BAR, 0.10), bt(b), 1.0, 0.0)

    # ---- build into the catch (28.8 - 34.6): the drums keep going through the
    # wedge panel and a roll climbs, then everything ducks for half a second so
    # the catch lands on silence.
    for b in range(12, 15):
        ch, rt = PROG[b]
        g = 1.0 if bed == "A" else 0.72
        place(mix, kick(0.32, 118, 46, 0.44 * g), bt(b, 0), 1.0, 0.0)
        place(mix, kick(0.30, 110, 44, 0.30 * g), bt(b, 2), 1.0, 0.0)
        place(mix, bass(rt, 0.9, 0.40), bt(b, 0), 1.0, 0.0)
        place(mix, bass(rt * 2, 0.5, 0.24), bt(b, 2), 1.0, 0.0)
        for i in range(4):
            if bed == "A":
                place(mix, tick(0.05, 2400, 0.22), bt(b, i), 1.0, 0.25)
            else:
                place(mix, shaker(0.07, 0.08), bt(b, i), 1.0, 0.25)
    place(mix, whoosh(2.2, 0.30, 260, 4600), 32.4, 1.0, 0.0)
    for i in range(16):
        tt = 31.0 + i * 0.225
        if tt < 34.2:
            place(mix, taiko(0.26, 0.12 + 0.032 * i), tt, 1.0, -0.20 + 0.025 * i)
    for i in range(14):
        if bed == "A":
            place(mix, tick(0.05, 1900 + 90 * i, 0.10 + 0.012 * i), 31.4 + i * 0.235, 1.0, 0.3)
        else:
            place(mix, shaker(0.06, 0.05 + 0.005 * i), 31.4 + i * 0.235, 1.0, 0.3)

    # the duck: half a second of held breath before the claw goes in
    d0, d1 = int(34.15 * SR), int(T_CATCH * SR)
    mix[:, d0:d1] *= np.linspace(1.0, 0.30, d1 - d0)[None, :]

    # ---- the catch (34.6): the claw lands in the throat
    place(mix, metal_click(0.80, 2400), T_CATCH, 1.0, 0.05)
    place(mix, crash(1.3, 0.34), T_CATCH, 1.0, 0.15)
    place(mix, taiko(0.60, 0.78), T_CATCH, 1.0, 0.0)
    place(mix, kick(0.55, 130, 40, 0.60), T_CATCH, 1.0, 0.0)
    place(mix, strings([A3, C4, E4, A4], 1.6, 0.26), T_CATCH, 1.0, 0.0)
    place(mix, bass(A2, 1.2, 0.52), T_CATCH, 1.0, 0.0)
    place(mix, marimba(A4 * 2, 1.0, 0.16), T_CATCH + 0.02, 1.0, -0.2)
    place(mix, marimba(E5, 1.0, 0.14), T_CATCH + 0.28, 1.0, 0.2)

    # ---- the lock (36.0 - 42.0): calmer, then the pin
    for b in range(15, 18):
        ch, rt = PROG[b]
        place(mix, kick(0.30, 110, 44, 0.26), bt(b, 0), 1.0, 0.0)
        place(mix, bass(rt, 0.7, 0.24), bt(b, 0), 1.0, 0.0)
        for i in range(4):
            if bed == "A":
                place(mix, tick(0.05, 2100, 0.09), bt(b, i), 1.0, 0.25)
            else:
                place(mix, shaker(0.07, 0.05), bt(b, i), 1.0, 0.25)
        place(mix, ep(ch[0] * 2, 1.2, 0.14), bt(b, 0), 1.0, -0.15)
        place(mix, ep(ch[2] * 2, 1.2, 0.12), bt(b, 2), 1.0, 0.15)
    place(mix, metal_click(0.70, 1500), T_PIN, 1.0, 0.0)
    place(mix, taiko(0.4, 0.30), T_PIN, 1.0, 0.0)

    # ---- outro (42 - 48): matches the intro so the film loops
    place(mix, ep(A4, 1.8, 0.28), 42.3, 1.0, -0.15)
    place(mix, ep(C5, 1.8, 0.22), 43.6, 1.0, 0.10)
    place(mix, ep(E5, 2.2, 0.18), 45.2, 1.0, 0.0)
    place(mix, marimba(A4, 0.9, 0.11), 46.6, 1.0, 0.25)
    place(mix, kick(0.4, 110, 42, 0.14), 42.0, 1.0, 0.0)

    # ---- sound effects: the strip, the fabric, the mechanism
    place(sfx, fabric(3.0, 0.10), 0.2, 1.0, -0.2)
    place(sfx, fabric(2.0, 0.08), 45.8, 1.0, 0.2)
    # one soft tooth tick per tooth in the picture, for the whole film
    n_tooth = int(round(DUR / 1.2))
    for i in range(n_tooth):
        tt = i * 1.2
        place(sfx, tick(0.045, 1800, 0.055), tt, 1.0, 0.18 * (1 if i % 2 else -1))
    place(sfx, whoosh(0.5, 0.10, 500, 2200), T_CATCH - 0.35, 1.0, 0.0)
    place(sfx, metal_click(0.35, 2600), T_CATCH, 1.0, 0.1)

    return mix, sfx


def master(mix, sfx):
    out = np.stack([band(mix[0] + sfx[0], 32, 16000), band(mix[1] + sfx[1], 32, 16000)])
    # Level against the loud body of the mix, not against the one loudest
    # transient, then a soft ceiling. This keeps the catch at the catch
    # instead of flattening the whole bed to make room for a click.
    ref = np.percentile(np.abs(out), 99.9)
    out = out * (1.30 / max(ref, 1e-6))
    out = np.tanh(out)
    out = out / max(np.max(np.abs(out)), 1e-9) * 0.89
    f = int(0.012 * SR)
    out[:, :f] *= np.linspace(0, 1, f)
    out[:, -f:] *= np.linspace(1, 0, f)
    return out


def write_wav(path, st):
    x = np.clip(st, -1, 1)
    data = (x.T * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


if __name__ == "__main__":
    import sys
    bed = sys.argv[1] if len(sys.argv) > 1 else "A"
    mix, sfx = build(bed)
    out = master(mix, sfx)
    d = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(d, "mix_%s.wav" % bed)
    write_wav(path, out)
    rms = 20 * np.log10(np.sqrt(np.mean(out ** 2)) + 1e-12)
    print(path, "peak", round(float(np.max(np.abs(out))), 3), "rms dB", round(float(rms), 1))

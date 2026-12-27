"""Music and effects for the fireworks film.

A festival score in D (yo pentatonic): taiko, shime-daiko, hand claps, shaker,
koto, marimba, bell, sub bass. It builds to the Happy New Year burst and eases
back into the opening motif so the film loops.
"""
import math

import numpy as np

SR = 48000
DUR = 48.0
N = int(SR * DUR)
RNG = np.random.RandomState(12)

NOTE = {'D2': 73.42, 'A2': 110.0, 'B2': 123.47, 'G2': 98.0, 'C3': 130.81, 'D3': 146.83, 'E3': 164.81,
        'F3': 174.61, 'F#3': 185.0, 'G3': 196.0, 'A3': 220.0, 'B3': 246.94, 'C4': 261.63, 'D4': 293.66,
        'E4': 329.63, 'F#4': 369.99, 'G4': 392.0, 'A4': 440.0, 'B4': 493.88, 'C5': 523.25,
        'C#5': 554.37, 'D5': 587.33, 'E5': 659.25, 'F#5': 739.99, 'G5': 783.99, 'A5': 880.0, 'B5': 987.77, 'C#6': 1108.73, 'D6': 1174.66, 'F#6': 1479.98}


def _t(dur):
    return np.arange(int(SR * dur), dtype=np.float32) / SR


def _env(n, a=0.005, d=0.1, s=0.0, r=0.2, sus=0.6):
    a_n = max(1, int(a * SR))
    d_n = max(1, int(d * SR))
    r_n = max(1, int(r * SR))
    s_n = max(0, n - a_n - d_n - r_n)
    e = np.concatenate([
        np.linspace(0, 1, a_n, dtype=np.float32),
        np.linspace(1, sus, d_n, dtype=np.float32),
        np.full(s_n, sus, dtype=np.float32),
        np.linspace(sus, 0, r_n, dtype=np.float32),
    ])
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def _lp(x, cutoff):
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def _hp(x, cutoff):
    return x - _lp(x, cutoff)


def taiko(f0=92.0, f1=52.0, dur=0.75, amp=1.0, bright=1.0):
    t = _t(dur)
    pitch = f1 + (f0 - f1) * np.exp(-t * 14.0)
    ph = 2 * np.pi * np.cumsum(pitch) / SR
    body = np.sin(ph) * np.exp(-t * 4.2)
    body += 0.35 * np.sin(2.02 * ph) * np.exp(-t * 7.5)
    hit = RNG.normal(0, 1, len(t)).astype(np.float32)
    hit = _lp(hit, 900 * bright) * np.exp(-t * 60.0) * 0.8
    click = _hp(RNG.normal(0, 1, len(t)).astype(np.float32), 2500) * np.exp(-t * 220.0) * 0.5
    return (body + hit + click) * amp


def shime(f0=340.0, dur=0.28, amp=0.7):
    t = _t(dur)
    pitch = f0 * (0.75 + 0.25 * np.exp(-t * 40))
    ph = 2 * np.pi * np.cumsum(pitch) / SR
    body = np.sin(ph) * np.exp(-t * 22)
    skin = _lp(RNG.normal(0, 1, len(t)).astype(np.float32), 3200) * np.exp(-t * 45) * 0.7
    return (body + skin) * amp


def clap(dur=0.30, amp=0.5):
    t = _t(dur)
    out = np.zeros(len(t), np.float32)
    for k, off in enumerate((0.0, 0.012, 0.024)):
        s = int(off * SR)
        seg = _hp(RNG.normal(0, 1, len(t) - s).astype(np.float32), 1200)
        seg *= np.exp(-np.arange(len(seg)) / SR * (90 - k * 15))
        out[s:] += seg * (0.9 - 0.2 * k)
    return out * amp * 0.5


def shaker(dur=0.12, amp=0.18):
    t = _t(dur)
    n = _hp(RNG.normal(0, 1, len(t)).astype(np.float32), 5000)
    return n * np.exp(-t * 45) * amp


def pluck(freq, dur=1.2, amp=0.5, damp=0.996):
    """Karplus-Strong string (koto / shamisen-ish)"""
    n = int(SR * dur)
    period = max(2, int(SR / freq))
    buf = RNG.normal(0, 1, period).astype(np.float32)
    buf = _lp(buf, 4200)
    out = np.zeros(n, np.float32)
    idx = 0
    for i in range(n):
        v = buf[idx]
        nxt = damp * 0.5 * (v + buf[(idx + 1) % period])
        buf[idx] = nxt
        out[i] = v
        idx = (idx + 1) % period
    out *= _env(n, a=0.002, d=0.5, s=0.3, r=0.4, sus=0.25)
    return out * amp


def marimba(freq, dur=0.6, amp=0.4):
    t = _t(dur)
    out = np.sin(2 * np.pi * freq * t) * np.exp(-t * 7.0)
    out += 0.25 * np.sin(2 * np.pi * freq * 3.98 * t) * np.exp(-t * 14.0)
    out += 0.08 * np.sin(2 * np.pi * freq * 9.1 * t) * np.exp(-t * 26.0)
    return out * amp


def bell(freq, dur=2.0, amp=0.3):
    t = _t(dur)
    out = np.zeros(len(t), np.float32)
    for ratio, a, d in ((1.0, 1.0, 3.0), (2.76, 0.5, 5.0), (5.4, 0.25, 7.0), (8.9, 0.12, 10.0)):
        out += a * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t * d)
    return out * amp


def sub(freq, dur, amp=0.35):
    t = _t(dur)
    return np.sin(2 * np.pi * freq * t) * _env(len(t), a=0.01, d=0.15, s=0.5, r=0.35, sus=0.5) * amp


def whistle(dur=1.15, amp=0.14, f0=None, f1=None, air=0.55, crack=0.45, wob=0.0):
    """a shell climbing: a sharp whistle that rises, air rushing past, and a light pop at the top"""
    t = _t(dur)
    u = t / max(0.05, dur)
    if f0 is None:
        f0 = RNG.uniform(300.0, 480.0)
    if f1 is None:
        f1 = RNG.uniform(1150.0, 1950.0)
    f = f0 * (f1 / f0) ** (u ** 1.25)
    if wob:
        f = f * (1.0 + wob * np.sin(2 * np.pi * RNG.uniform(3.5, 6.5) * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) * 0.55 + 0.26 * np.sin(2 * ph) + 0.11 * np.sin(3 * ph)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    hiss = _hp(n, 1600) * (0.45 + 0.55 * u)
    gate = 0.55 + 0.45 * np.sin(2 * np.pi * np.clip(f * 0.35, 0, 4000) * t) ** 2
    env = np.minimum(1.0, t / 0.045) * (0.50 + 0.50 * u)
    out = (tone * (1.0 - 0.30 * air) + hiss * gate * air) * env
    k = int(0.055 * SR)
    if 0 < k < len(out):
        seg = RNG.normal(0, 1, k).astype(np.float32) * np.exp(-np.arange(k) / SR * 130.0)
        out[-k:] += _hp(seg, 2400) * crack
    return out * amp



def brass(freq, dur=0.6, amp=0.30, bright=1.0):
    """a bright horn stab: stacked harmonics with a quick attack and a warm tail"""
    t = _t(dur)
    ph = 2 * np.pi * freq * t
    out = np.zeros(len(t), np.float32)
    for k in range(1, 9):
        out += (1.0 / k) * np.sin(k * ph + 0.3 * k) * (bright ** (k - 1))
    env = np.exp(-t * 2.4) * np.minimum(1.0, t / 0.012)
    out = _lp(out * env, 2600 + 1400 * bright)
    return out * amp * 0.5



def strings(freq, dur=1.8, amp=0.22, bright=2400.0):
    """a small string section: detuned saws, slow bow attack"""
    t = _t(dur)
    out = np.zeros(len(t), np.float32)
    for det in (-0.005, 0.0, 0.006):
        ph = 2 * np.pi * freq * (1.0 + det) * t
        s = np.zeros(len(t), np.float32)
        for k in range(1, 6):
            s += (1.0 / k) * np.sin(k * ph)
        out += s
    env = _env(len(t), a=0.22, d=0.25, s=0.75, r=0.45, sus=0.75)
    return _lp(out / 3.0, bright) * env * amp


def timpani(freq=98.0, dur=1.8, amp=0.55):
    """orchestral kettledrum: a tuned thump with a short pitch fall"""
    t = _t(dur)
    pitch = freq * (0.90 + 0.10 * np.exp(-t * 7.0))
    ph = 2 * np.pi * np.cumsum(pitch) / SR
    body = np.sin(ph) * np.exp(-t * 2.0) + 0.45 * np.sin(2.01 * ph) * np.exp(-t * 3.2)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    hit = _lp(n, 900) * np.exp(-t * 26) * 0.5
    return (body + hit) * amp * 0.75


def cymbal(dur=2.4, amp=0.35, swell=0.0):
    """crash, or a rising cymbal swell when swell > 0"""
    t = _t(dur)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    x = _hp(n, 3800)
    if swell > 0:
        env = np.clip(t / max(0.05, swell), 0, 1) ** 2 * np.exp(-np.maximum(0.0, t - swell) * 2.4)
    else:
        env = np.exp(-t * 2.4) * np.minimum(1.0, t / 0.004)
    return x * env * amp


def kick(dur=0.45, amp=0.65):
    t = _t(dur)
    f = 55 + 95 * np.exp(-t * 20.0)
    ph = 2 * np.pi * np.cumsum(f) / SR
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    return (np.sin(ph) * np.exp(-t * 6.5) + 0.25 * _lp(n, 400) * np.exp(-t * 45)) * amp


def snare(dur=0.28, amp=0.42):
    t = _t(dur)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    tone = np.sin(2 * np.pi * 186.0 * t) * np.exp(-t * 16) * 0.45
    return (_hp(n, 1200) * np.exp(-t * 15) + tone) * amp


def hat(dur=0.09, amp=0.16):
    t = _t(dur)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    return _hp(n, 7000) * np.exp(-t * 55) * amp


def crowd(dur=3.2, amp=0.55):
    """a crowd cheering: band-limited noise with a restless wobble"""
    t = _t(dur)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    x = _hp(_lp(n, 4200), 420)
    mod = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 0.73 * t + 0.4) * np.sin(2 * np.pi * 1.9 * t + 1.1))
    env = np.minimum(1.0, t / 0.30) * np.exp(-np.maximum(0.0, t - 1.1) * 0.85)
    return x * mod * env * amp


def boom(dur=1.5, amp=0.9, low=64.0, crack=1.0):
    t = _t(dur)
    pitch = 40 + (low - 40) * np.exp(-t * 9)
    ph = 2 * np.pi * np.cumsum(pitch) / SR
    body = np.sin(ph) * np.exp(-t * 2.6)
    body += 0.4 * np.sin(1.5 * ph) * np.exp(-t * 4.0)
    n = RNG.normal(0, 1, len(t)).astype(np.float32)
    tail = _lp(n, 700) * np.exp(-t * 2.2) * 0.9
    snap = _hp(n, 2200) * np.exp(-t * 90) * crack * 0.8
    return (body + tail + snap) * amp


def crackle(dur=1.2, amp=0.28, rate=90):
    t = _t(dur)
    out = np.zeros(len(t), np.float32)
    n_pops = int(rate * dur)
    for _ in range(n_pops):
        pos = RNG.uniform(0, 0.95)
        s = int(pos * len(t))
        ln = int(SR * RNG.uniform(0.004, 0.012))
        seg = RNG.normal(0, 1, ln).astype(np.float32) * np.exp(-np.arange(ln) / SR * 400)
        out[s:s + ln] += seg[:len(out) - s]
    out = _hp(out, 1500)
    return out * amp * (1.0 - 0.4 * t / dur)


class Mix:
    def __init__(self):
        self.buf = np.zeros((N, 2), np.float32)

    def add(self, sig, t0, gain=1.0, pan=0.0):
        s = int(t0 * SR)
        if s >= N:
            return
        n = min(len(sig), N - s)
        if n <= 0:
            return
        l = math.cos((pan + 1) * math.pi / 4)
        r = math.sin((pan + 1) * math.pi / 4)
        self.buf[s:s + n, 0] += sig[:n] * gain * l
        self.buf[s:s + n, 1] += sig[:n] * gain * r

    def finish(self, peak=0.89):
        b = self.buf
        # gentle bus compression + soft clip
        b = np.tanh(b * 1.25) / 1.25
        m = np.abs(b).max()
        if m > 0:
            b = b * (peak / m)
        return np.clip(b, -1, 1)


BPM = 100.0
BEAT = 60.0 / BPM          # 0.6 s
BAR = 4 * BEAT             # 2.4 s


def build(bursts, launches, finale_t, willows=(), multibreaks=(), salutes=()):
    """bursts/launches: absolute times in seconds"""
    mix = Mix()      # music
    sfx = Mix()      # effects

    # ---------------- music: a Western celebration (brass, strings, timpani, bells)
    # D major, I - V - vi - IV
    prog = [('D3', ('D4', 'F#4', 'A4')), ('A2', ('C#5', 'E5', 'A4')),
            ('B2', ('D5', 'F#4', 'B4')), ('G2', ('D5', 'G4', 'B4'))]

    def chord_at(bar):
        return prog[bar % 4]

    # string pad under everything
    for bar in range(20):
        t0 = bar * BAR
        if t0 >= 45.5:
            continue
        root, triad = chord_at(bar)
        lvl = 0.13 + 0.05 * min(1.0, bar / 6.0)
        for nm in triad:
            mix.add(strings(NOTE[nm], 2.3, lvl), t0, pan=-0.05)
        mix.add(strings(NOTE[root] * 2, 2.3, lvl * 0.7), t0, pan=0.1)

    # the tune: a plain major-key hook, bells doubling an octave up
    melody = [
        (0.0, 'A4', 0.6), (0.6, 'D5', 0.6), (1.2, 'F#5', 1.2),
        (3.0, 'E5', 0.6), (3.6, 'D5', 0.6), (4.2, 'B4', 1.2),
        (6.0, 'F#5', 0.6), (6.6, 'A5', 0.6), (7.2, 'F#5', 1.2),
        (9.0, 'E5', 0.6), (9.6, 'D5', 0.6), (10.2, 'A4', 1.2),
        (12.0, 'D5', 0.6), (12.6, 'F#5', 0.6), (13.2, 'A5', 1.2),
        (15.0, 'B5', 0.6), (15.6, 'A5', 0.6), (16.2, 'F#5', 1.2),
        (18.0, 'E5', 0.6), (18.6, 'F#5', 0.6), (19.2, 'A5', 1.2),
        (21.0, 'D6', 0.9), (22.2, 'A5', 0.9), (23.4, 'F#5', 1.2),
        (25.2, 'E5', 0.6), (25.8, 'D5', 0.6), (26.4, 'B4', 1.2),
        (28.2, 'D5', 0.6), (28.8, 'F#5', 0.6), (29.4, 'A5', 1.2),
        (31.2, 'B5', 0.6), (31.8, 'A5', 0.6), (32.4, 'G5', 1.2),
        (34.2, 'A5', 1.2), (36.0, 'D6', 2.4),
    ]
    for (t0, nm, ln) in melody:
        f = NOTE[nm]
        lvl = 0.30 if t0 < 18.0 else 0.34
        mix.add(bell(f, 1.1, lvl), t0, pan=0.12)
        mix.add(brass(f * 0.5, min(0.8, ln), 0.20, bright=0.75), t0, pan=-0.1)
        if ln >= 1.2:
            mix.add(bell(f * 2, 0.9, lvl * 0.35), t0 + 0.01, pan=0.3)

    # brass fanfare call at the top of every other bar
    for bar in range(20):
        t0 = bar * BAR
        if t0 >= 45.6 or bar % 2:
            continue
        root, triad = chord_at(bar)
        for k, nm in enumerate((triad[0], triad[1], triad[2])):
            mix.add(brass(NOTE[nm], 0.30, 0.26, bright=1.0), t0 + k * 0.20, pan=0.18)
        mix.add(timpani(NOTE[root] * 2, 1.2, 0.34), t0, pan=0.0)

    # drum kit: a party groove (it stops with the settle, so nothing ticks at the end)
    for bar in range(20):
        t0 = bar * BAR
        if t0 >= 43.0:
            continue
        full = bar >= 4
        for beat in (0.0, 2.0):
            mix.add(kick(0.45, 0.62), t0 + beat * BEAT, pan=0.0)
        if full:
            mix.add(kick(0.35, 0.42), t0 + 2.5 * BEAT, pan=0.0)
        if bar >= 2:
            for beat in (1.0, 3.0):
                mix.add(snare(0.26, 0.40 if full else 0.28), t0 + beat * BEAT, pan=-0.08)
        if full:
            for k in range(8):
                mix.add(hat(0.09, 0.14 if k % 2 == 0 else 0.09), t0 + k * BEAT / 2, pan=0.35)

    # bass line: roots with an octave lift on the last beat
    for bar in range(20):
        t0 = bar * BAR
        if t0 >= 45.6:
            continue
        root, _ = chord_at(bar)
        f = NOTE[root]
        for k in range(4):
            mix.add(sub(f * (2.0 if k == 3 else 1.0), 0.42, 0.24 if bar > 1 else 0.15),
                    t0 + k * BEAT, pan=0.0)

    # build into the big burst: snare roll, cymbal swell, timpani roll
    for k in range(30):
        mix.add(snare(0.14, 0.10 + 0.011 * k), 34.4 + k * 0.078, pan=-0.1)
    mix.add(cymbal(3.0, 0.30, swell=2.6), 34.2, pan=0.2)
    for k in range(14):
        mix.add(timpani(98.0, 0.8, 0.16 + 0.02 * k), 35.0 + k * 0.12, pan=0.0)

    # the big burst: brass chord, timpani, crash, and the crowd
    mix.add(timpani(73.42, 2.4, 0.55), finale_t, pan=0.0)
    mix.add(cymbal(3.2, 0.42), finale_t, pan=0.15)
    for nm in ('D4', 'F#4', 'A4', 'D5'):
        mix.add(brass(NOTE[nm], 2.0, 0.28, bright=1.0), finale_t + 0.01, pan=0.0)
    mix.add(bell(NOTE['D6'], 3.4, 0.34), finale_t + 0.02, pan=0.1)
    mix.add(bell(NOTE['A5'], 3.0, 0.24), finale_t + 0.10, pan=-0.2)
    mix.add(crowd(3.4, 0.50), finale_t + 0.06, pan=0.0)

    # it keeps celebrating, then settles
    for i, (nm, tt) in enumerate((('A5', 42.6), ('F#5', 43.4))):
        mix.add(bell(NOTE[nm], 1.6, 0.22), tt, pan=-0.12)
        mix.add(strings(NOTE[nm], 1.8, 0.13), tt, pan=0.15)
    # the last two chords are soft strings only: nothing sharp fires in the settle
    for nm, tt, du in (('E5', 44.2, 2.0), ('D5', 44.9, 2.7)):
        mix.add(strings(NOTE[nm], du, 0.16), tt, pan=0.12)
        mix.add(strings(NOTE[nm] * 0.5, du, 0.12), tt, pan=-0.05)
    mix.add(timpani(73.42, 2.7, 0.38), 44.9, pan=0.0)

    # ---------------- effects
    for i, item in enumerate(launches):
        t0, dur = item if isinstance(item, (tuple, list)) else (item, 1.15)
        amp = 0.155 if dur < 1.6 else 0.085
        sfx.add(whistle(dur * 0.97, amp, wob=RNG.uniform(0.0, 0.012)),
                t0, pan=RNG.uniform(-0.45, 0.45))
    for i, tb in enumerate(bursts):
        pan = RNG.uniform(-0.35, 0.35)
        if abs(tb - finale_t) < 0.05:
            continue
        big = 1.0 if tb > 30 else 0.8
        sfx.add(boom(1.6, 0.95 * big, 62.0, 1.0), tb, pan=pan)
        sfx.add(crackle(1.1, 0.10 * big, 70), tb + 0.12, pan=pan)
    # extra effects for particular shells
    for tb in willows:
        sfx.add(crackle(2.4, 0.16, 40), tb + 0.2, pan=0.0)
    for tb in multibreaks:
        for k in (0.0, 0.5, 1.0):
            sfx.add(boom(1.2, 0.55, 66.0, 0.8), tb + k, pan=RNG.uniform(-0.4, 0.4))
    for tb in salutes:
        sfx.add(boom(2.0, 1.15, 52.0, 1.6), tb, pan=0.0)

    # nothing fires after the music settles: hard gate the effects bus
    g0, g1 = int(44.30 * SR), int(45.00 * SR)
    if g1 < len(sfx.buf):
        sfx.buf[g1:] = 0.0
        uu = np.linspace(1, 0, g1 - g0, dtype=np.float32)[:, None]
        sfx.buf[g0:g1] *= uu

    # balance: music bed, effects on top
    m = _norm(mix.buf, 0.115)
    s_ = _norm(sfx.buf, 0.075)
    out = m + s_
    # the music settles to silence and the loop point is silent on both sides:
    # no replayed opening hit, no firework sound after the settle
    fi = int(0.30 * SR)
    out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
    fo = int(0.70 * SR)
    out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    return _master(out)


def _norm(b, target):
    rms = np.sqrt((b ** 2).mean())
    if rms < 1e-6:
        return b
    return b * (target / rms)


def _master(b):
    b = np.tanh(b * 1.15) / 1.15
    m = np.abs(b).max()
    if m > 0:
        b = b * (0.89 / m)
    return np.clip(b, -1, 1)


def write_wav(path, audio):
    import wave
    a = (audio * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(a.tobytes())

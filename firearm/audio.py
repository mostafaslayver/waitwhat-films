"""Music + sound design for the gun film. 48 kHz stereo, 50 s."""
import os
import numpy as np

SR = 48000
DUR = 50.0
N = int(SR * DUR)
rng = np.random.RandomState(11)


# ---------------------------------------------------------------- the shot
# The shot is a real recording, not a synthesised one:
# "Meaty Gunshot" by freesound_community, Pixabay Content Licence
# (free for commercial use, no attribution required)
# https://pixabay.com/sound-effects/film-special-effects-meaty-gunshot-101257/
# The file is trimmed of leading silence and peak-normalised to -1 dBFS.
# Nothing else is done to it: no filtering, no compression, no pitch work.
SHOT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "shot_meaty.wav")


def real_shot():
    import wave
    with wave.open(SHOT_PATH, "rb") as w:
        if w.getframerate() != SR:
            raise SystemExit(f"shot file is {w.getframerate()} Hz, the mix is {SR} Hz")
        n = w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
        if w.getnchannels() > 1:
            x = x.reshape(-1, w.getnchannels()).mean(axis=1)
    return x


# ---------------------------------------------------------------- primitives
def t_axis(n):
    return np.arange(n) / SR


def env(n, a=0.005, d=0.3, curve=3.0):
    t = t_axis(n)
    e = np.exp(-t / max(d, 1e-4)) * (1 - np.exp(-t / max(a, 1e-4)))
    return e


def sine(f, n, phase=0.0):
    return np.sin(2 * np.pi * f * t_axis(n) + phase)


def saw(f, n, phase=0.0):
    t = t_axis(n) * f + phase / (2 * np.pi)
    return 2 * (t % 1.0) - 1


def noise(n):
    return rng.randn(n)


def band(x, lo=None, hi=None, soft=0.25):
    """FFT band filter with smooth edges (frequencies in Hz)."""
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


_bus = None


def place(mix, sig, t0, gain=1.0, pan=0.0):
    """Add a mono signal into the stereo mix at t0 with constant-power pan."""
    if _bus is not None:
        mix = _bus
    i0 = int(t0 * SR)
    if i0 >= N:
        return
    n = min(len(sig), N - i0)
    if n <= 0:
        return
    l = np.sqrt((1 - pan) / 2)
    r = np.sqrt((1 + pan) / 2)
    mix[0, i0:i0 + n] += sig[:n] * gain * l * 1.414
    mix[1, i0:i0 + n] += sig[:n] * gain * r * 1.414


# ---------------------------------------------------------------- instruments
def kick(dur=0.42, f0=120, f1=44, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    f = f1 + (f0 - f1) * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.13)
    click = band(noise(n), 900, 6000) * np.exp(-t / 0.006) * 0.35
    return (body + click) * amp


def taiko(dur=0.5, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    f = 84 + 40 * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.16)
    skin = band(noise(n), 200, 1800) * np.exp(-t / 0.03) * 0.5
    return (body + skin) * amp


def tick(dur=0.09, f=2400, amp=1.0, bright=0.6):
    n = int(dur * SR)
    t = t_axis(n)
    ping = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.012) * bright
    cl = band(noise(n), 2500, 9000) * np.exp(-t / 0.004)
    return (ping + cl * 0.7) * amp


def ep(f, dur, amp=1.0, idx=1.6, decay=0.55):
    """FM electric piano."""
    n = int(dur * SR)
    t = t_axis(n)
    mod = np.sin(2 * np.pi * f * 2.0 * t) * idx * np.exp(-t / 0.18)
    car = np.sin(2 * np.pi * f * t + mod)
    car += 0.25 * np.sin(2 * np.pi * f * 3.0 * t) * np.exp(-t / 0.12)
    return car * env(n, 0.004, decay, 2.0) * amp


def marimba(f, dur, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.22)
    s += 0.35 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.05)
    s += 0.12 * np.sin(2 * np.pi * f * 7.0 * t) * np.exp(-t / 0.03)
    return s * env(n, 0.002, 0.5, 2.0) * amp


def bass(f, dur, amp=1.0):
    n = int(dur * SR)
    s = 0.8 * np.sin(2 * np.pi * f * t_axis(n)) + 0.3 * band(saw(f, n), 60, 500)
    return s * env(n, 0.006, dur * 0.5, 1.6) * amp


def pad(freqs, dur, amp=1.0, att=0.5, rel=0.6):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.12):
            s += band(saw(f * (1 + det / 100), n), 80, 2200)
    s /= (len(freqs) * 3)
    e = np.clip(t / att, 0, 1) * np.clip((dur - t) / rel, 0, 1)
    return s * e * amp


def strings(freqs, dur, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = np.zeros(n)
    for f in freqs:
        s += band(saw(f, n), 150, 4000) + 0.5 * band(saw(f * 2, n), 300, 6000)
    s /= len(freqs)
    e = np.clip(t / 0.06, 0, 1) * np.clip((dur - t) / 0.25, 0, 1)
    return s * e * amp


def crash(dur=1.6, amp=1.0):
    n = int(dur * SR)
    t = t_axis(n)
    s = band(noise(n), 2500, 12000) * np.exp(-t / 0.45)
    s += band(noise(n), 700, 3000) * np.exp(-t / 0.22) * 0.6
    return s * amp


# ---------------------------------------------------------------- sound design
def _conv(x, h):
    n = len(x) + len(h) - 1
    nf = 1 << int(np.ceil(np.log2(n)))
    return np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(h, nf), nf)[:len(x)]


def gunshot(deep=False):
    """A shot built the way a blast actually behaves: a single asymmetric
    pressure spike, a broadband crack, a body that drops in pitch as the gas
    expands, a sub thump, saturation for the harmonics that read as loud, and
    a room tail from a short impulse response rather than a noise wash."""
    dur = 2.6
    n = int(dur * SR)
    t = t_axis(n)
    out = np.zeros(n)

    # 1. the pressure spike: one hard positive lobe, a smaller negative one
    m = int(0.006 * SR)
    tt = np.arange(m) / SR
    spike = np.exp(-tt / 0.00028) - 0.62 * np.exp(-np.clip(tt - 0.0007, 0, None) / 0.0009)
    spike[:int(0.0007 * SR)] = np.exp(-tt[:int(0.0007 * SR)] / 0.00028)
    out[:m] += spike

    # 2. crack: full-band noise, gone in a few tens of milliseconds
    out += band(noise(n), 800, 21000) * np.exp(-t / (0.011 if not deep else 0.013)) * 0.90

    # 3. blast body: everything from 150 Hz up, 80-120 ms
    out += band(noise(n), 150, 7000) * np.exp(-t / (0.048 if not deep else 0.062)) * 0.55

    # 4. the boom: a pitch that falls as the gas expands
    f = (52 if not deep else 44) + (96 if not deep else 80) * np.exp(-t / 0.042)
    ph = 2 * np.pi * np.cumsum(f) / SR
    out += np.sin(ph) * np.exp(-t / (0.055 if not deep else 0.075)) * 0.55

    # 5. sub pressure under the boom
    out += band(noise(n), 22, 95) * np.exp(-t / (0.070 if not deep else 0.090)) * 0.22

    # 6. saturation: the harmonics that make it read as loud rather than as noise
    out = np.tanh(out * 1.9) / 1.9

    # 7. room: a short impulse response with early slap off the side walls
    ir_n = int((0.95 if deep else 0.72) * SR)
    irt = np.arange(ir_n) / SR
    ir = rng.randn(ir_n) * np.exp(-irt / (0.26 if deep else 0.20))
    ir = band(ir, 110, 4200 if not deep else 3400)
    for dly, g in ((0.009, 0.60), (0.016, 0.42), (0.027, 0.32), (0.041, 0.22), (0.058, 0.15)):
        ir[int(dly * SR)] += g
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    out += _conv(out, ir) * (0.32 if not deep else 0.40)

    # 8. gentle top-end roll-off so it does not read as white noise
    out = band(out, None, 15000, soft=0.12)
    return out / (np.max(np.abs(out)) + 1e-9) * 0.92


def metal_click(amp=1.0, f=3200):
    return tick(0.10, f, amp, bright=0.8)


def slide_sound(dur=0.26, up=True):
    n = int(dur * SR)
    t = t_axis(n)
    s = band(noise(n), 700, 5000)
    e = np.exp(-t / 0.07) * (1 - np.exp(-t / 0.008))
    # metallic scrape
    s = s * e
    s += 0.4 * np.sin(2 * np.pi * 1500 * t) * np.exp(-t / 0.05)
    if not up:
        s = s[::-1].copy()
    return s


def case_tinkle(amp=1.0):
    out = np.zeros(int(0.9 * SR))
    for i, (f, d, g) in enumerate(((3150, 0.0, 1.0), (2380, 0.14, 0.55), (2890, 0.27, 0.35))):
        s = tick(0.35, f, 0.5 * g * amp, bright=1.0)
        k = int(d * SR)
        out[k:k + len(s)] += s[:len(out) - k]
    return out


def whoosh(dur=1.2, amp=1.0, f0=300, f1=3000):
    n = int(dur * SR)
    t = t_axis(n)
    s = band(noise(n), 200, 8000)
    # sweep by modulating with a chirp-driven envelope: approximate with two bands
    a = band(s, f0 * 0.8, f0 * 2.5) * (1 - t / dur)
    b = band(s, f1 * 0.6, f1 * 1.8) * (t / dur)
    return (a + b) * np.clip(t / 0.15, 0, 1) * np.clip((dur - t) / 0.2, 0, 1) * amp


def chirp(amp=0.5):
    n = int(0.14 * SR)
    t = t_axis(n)
    f = 2600 + 1400 * np.sin(2 * np.pi * 9 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.01, 0.07, 2.0) * amp


def wind(dur, amp=0.5):
    n = int(dur * SR)
    t = t_axis(n)
    s = band(noise(n), 60, 900)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * 0.11 * t + 0.7) * np.sin(2 * np.pi * 0.037 * t)
    return s * mod * amp


# ---------------------------------------------------------------- score
def build():
    global _bus
    mix = np.zeros((2, N))
    sfx = np.zeros((2, N))
    _bus = mix
    A2, F2, G2, E2 = 110.0, 87.31, 98.0, 82.41
    A3, C4, E4, A4, C5, E5, F4, G4, B4, D5 = 220, 261.63, 329.63, 440, 523.25, 659.25, 349.23, 392, 493.88, 587.33
    beat = 0.625
    bar = 2.5

    def bt(b, i=0.0):
        return b * bar + i * beat

    # ---- intro bars 0-1
    place(mix, pad([A3, C4, E4], 5.2, 0.28, att=0.9, rel=0.8), 0.0, 1.0, 0.0)
    place(mix, kick(0.5, 110, 42, 0.7), 0.0, 1.0, 0.0)
    place(mix, kick(0.5, 110, 42, 0.55), 2.5, 1.0, 0.0)
    for i, tt in enumerate((0.35, 1.25, 2.05, 3.05, 4.15)):
        place(mix, ep([A4, C5, E5, A4, C5][i], 1.1, 0.30), tt, 1.0, -0.15 + 0.1 * i)
    for i in range(8):
        place(mix, tick(0.07, 2100, 0.16), i * beat * 2 + 0.2, 1.0, 0.25)

    # ---- groove, bars 2-8 (5.0 - 22.5)
    chords = [(A3, C4, E4), (A3, C4, E4), (F4, A4, C5), (F4, A4, C5),
              (G4, B4, D5), (G4, B4, D5), (A3, C4, E4)]
    roots = [A2, A2, F2, F2, G2, G2, A2]
    for b in range(2, 9):
        ci = b - 2
        place(mix, pad(list(chords[ci]), bar + 0.3, 0.22, att=0.25, rel=0.5), bt(b), 1.0, 0.0)
        place(mix, taiko(0.5, 0.45), bt(b), 1.0, -0.05)
        place(mix, kick(0.4, 120, 46, 0.5), bt(b, 2), 1.0, 0.0)
        place(mix, bass(roots[ci], 0.55, 0.42), bt(b), 1.0, 0.0)
        place(mix, bass(roots[ci] * 2, 0.35, 0.30), bt(b, 2), 1.0, 0.0)
        place(mix, bass(roots[ci] * 1.5, 0.3, 0.24), bt(b, 3.5), 1.0, 0.0)
        for i in range(8):
            acc = 0.20 if i % 2 == 0 else 0.12
            place(mix, tick(0.07, 2300 if i % 2 == 0 else 1800, acc), bt(b, i * 0.5), 1.0, 0.3 - 0.1 * (i % 2))
        # arpeggio
        notes = [chords[ci][0] * 2, chords[ci][1] * 2, chords[ci][2] * 2, chords[ci][1] * 2]
        for i, f in enumerate(notes):
            place(mix, marimba(f, 0.6, 0.16), bt(b, i), 1.0, -0.3 + 0.2 * i)

    # ---- build, bars 9-12 (22.5 - 32.5)
    for b in range(9, 13):
        ci = (b - 9) % 3
        ch = [(F4, A4, C5), (G4, B4, D5), (A3, C4, E4)][ci]
        rt = [F2, G2, A2][ci]
        place(mix, pad(list(ch), bar + 0.3, 0.26, att=0.2, rel=0.4), bt(b), 1.0, 0.0)
        place(mix, strings([c / 2 for c in ch], bar, 0.16), bt(b), 1.0, 0.0)
        place(mix, taiko(0.5, 0.55), bt(b), 1.0, -0.05)
        place(mix, taiko(0.45, 0.35), bt(b, 2.5), 1.0, 0.15)
        place(mix, kick(0.4, 120, 46, 0.6), bt(b, 2), 1.0, 0.0)
        place(mix, bass(rt, 0.5, 0.5), bt(b), 1.0, 0.0)
        place(mix, bass(rt * 2, 0.3, 0.34), bt(b, 1.5), 1.0, 0.0)
        place(mix, bass(rt * 1.5, 0.3, 0.30), bt(b, 3), 1.0, 0.0)
        for i in range(16):
            acc = 0.17 if i % 4 == 0 else 0.10
            place(mix, tick(0.06, 2400 if i % 4 == 0 else 1900, acc), bt(b, i * 0.25), 1.0, 0.35 - 0.12 * (i % 3))
        notes = [ch[0] * 2, ch[1] * 2, ch[2] * 2, ch[0] * 4, ch[2] * 2, ch[1] * 2]
        for i, f in enumerate(notes):
            place(mix, marimba(f, 0.5, 0.15), bt(b, i * 0.66), 1.0, -0.3 + 0.12 * i)
        place(mix, ep(ch[0] * 2, 0.9, 0.18), bt(b, 2), 1.0, 0.1)

    # ---- bar 13: riser into the bang
    place(mix, whoosh(2.1, 0.30, 300, 5000), 32.5, 1.0, 0.0)
    for i in range(8):
        place(mix, taiko(0.35, 0.18 + 0.05 * i), 32.5 + i * 0.26, 1.0, -0.2 + 0.05 * i)
    for i in range(10):
        place(mix, tick(0.06, 2000 + 90 * i, 0.10 + 0.012 * i), 32.6 + i * 0.20, 1.0, 0.3)
    place(mix, ep(A4, 1.4, 0.22), 32.6, 1.0, 0.0)
    place(mix, bass(A2, 2.0, 0.42), 32.5, 1.0, 0.0)

    # ---- the bang (34.60) + stab
    place(mix, crash(1.8, 0.30), 34.60, 1.0, 0.15)
    place(mix, taiko(0.7, 0.6), 34.60, 1.0, 0.0)
    place(mix, strings([A3, C4, E4, A4], 1.4, 0.22), 34.60, 1.0, 0.0)
    place(mix, bass(A2, 1.2, 0.5), 34.60, 1.0, 0.0)

    # ---- ease back, bars 15-17 (37.5 - 45)
    for b in range(15, 18):
        ci = b - 15
        ch = [(A3, C4, E4), (F4, A4, C5), (G4, B4, D5)][ci]
        rt = [A2, F2, G2][ci]
        place(mix, pad(list(ch), bar + 0.4, 0.20, att=0.4, rel=0.6), bt(b), 1.0, 0.0)
        place(mix, bass(rt, 0.7, 0.26), bt(b), 1.0, 0.0)
        place(mix, kick(0.4, 110, 44, 0.32), bt(b), 1.0, 0.0)
        for i in range(4):
            place(mix, tick(0.07, 2100, 0.10), bt(b, i * 2), 1.0, 0.25)
        for i, f in enumerate((ch[0] * 2, ch[2] * 2, ch[1] * 2)):
            place(mix, ep(f, 1.2, 0.16), bt(b, i * 2), 1.0, -0.2 + 0.2 * i)

    # ---- outro bars 18-19 (45 - 50) — matches the intro so it loops
    place(mix, pad([A3, C4, E4], 5.4, 0.26, att=0.7, rel=0.9), 45.0, 1.0, 0.0)
    place(mix, kick(0.5, 110, 42, 0.45), 45.0, 1.0, 0.0)
    place(mix, kick(0.5, 110, 42, 0.35), 47.5, 1.0, 0.0)
    for i, tt in enumerate((45.3, 46.2, 47.1, 48.2)):
        place(mix, ep([A4, C5, E5, A4][i], 1.2, 0.32), tt, 1.0, -0.1 + 0.1 * i)
        place(mix, marimba([A4, C5, E5, C5][i], 0.8, 0.13), tt + 0.3, 1.0, 0.25)
    for i in range(6):
        place(mix, tick(0.07, 2100, 0.10), 45.2 + i * 0.8, 1.0, 0.25)

    # ---- sound effects bus
    _bus = sfx
    place(mix, wind(7.0, 0.10), 0.0, 1.0, -0.3)
    place(mix, wind(5.0, 0.09), 45.2, 1.0, -0.2)
    for tt in (1.1, 2.4, 47.4, 48.9):
        place(mix, chirp(0.10), tt, 1.0, 0.35 if tt < 10 else 0.2)
    SHOT = real_shot()
    place(mix, SHOT, 3.40, 0.95, 0.05)
    _keep_shot_low(SHOT, 3.40, 0.95, 0.05)
    place(mix, case_tinkle(0.20), 4.25, 1.0, 0.45)
    place(mix, SHOT, 34.60, 1.0, 0.0)
    _keep_shot_low(SHOT, 34.60, 1.0, 0.0)
    place(mix, metal_click(0.30, 2800), 8.15, 1.0, 0.1)     # hammer falls
    place(mix, metal_click(0.22, 3600), 8.85, 1.0, 0.1)     # pin hits
    place(mix, metal_click(0.16, 1500), 11.00, 1.0, 0.0)    # primer pops
    place(mix, whoosh(1.6, 0.18, 200, 1400), 15.00, 1.0, 0.0)  # powder ignites
    place(mix, metal_click(0.20, 900), 22.15, 1.0, 0.0)     # bullet breaks free
    place(mix, whoosh(0.9, 0.16, 600, 2600), 25.30, 1.0, 0.1)  # into the rifling
    place(mix, slide_sound(0.26, True), 36.95, 0.55, 0.15)   # slide back
    place(mix, case_tinkle(0.30), 39.05, 1.0, -0.35)         # case lands
    place(mix, slide_sound(0.26, False), 41.05, 0.55, 0.1)   # slide forward
    place(mix, metal_click(0.30, 1200), 42.40, 1.0, 0.0)     # round seats
    place(mix, metal_click(0.14, 2600), 7.30, 1.0, 0.0)      # trigger
    _bus = None
    # ---- music level automation: the groove must sit above the intro
    env_db = [(0.0, 0.0), (3.3, 0.0), (4.6, 1.0), (5.4, 5.5), (22.4, 5.5), (23.0, 6.5),
              (32.4, 6.5), (33.0, 7.5), (34.5, 7.5), (35.2, 4.0), (37.4, 4.0),
              (38.2, 2.5), (44.8, 2.5), (45.6, 0.0), (50.0, 0.0)]
    g = np.ones(N)
    for (t0, d0), (t1, d1) in zip(env_db[:-1], env_db[1:]):
        i0, i1 = int(t0 * SR), int(t1 * SR)
        g[i0:i1] = np.linspace(10 ** (d0 / 20), 10 ** (d1 / 20), max(1, i1 - i0))
    mix = mix * g[None, :]
    return mix, sfx


_SHOT_LOW = []


def _keep_shot_low(sig, t0, gain, pan):
    """The master high-passes everything at 35 Hz. The shot is the one sound
    whose bottom octave has to survive, so its removed band is kept here and
    added back under the shot alone."""
    l = np.sqrt((1 - pan) / 2)
    r = np.sqrt((1 + pan) / 2)
    st = np.zeros((2, N))
    i0 = int(t0 * SR)
    m = min(len(sig), N - i0)
    st[0, i0:i0 + m] = sig[:m] * gain * l * 1.414
    st[1, i0:i0 + m] = sig[:m] * gain * r * 1.414
    low = np.stack([band(st[0], 35, None), band(st[1], 35, None)])
    _SHOT_LOW.append(st - low)


def master(mix, sfx):
    # gentle low shelf cut and high cut
    out = np.stack([band(mix[0] + sfx[0], 35, 15000), band(mix[1] + sfx[1], 35, 15000)])
    for keep in _SHOT_LOW:
        out = out + keep
    # soft-knee limiting so the shot keeps its punch without crushing the music
    peak = np.max(np.abs(out))
    out = out / max(peak, 1e-9)
    k = 1.35
    out = np.tanh(out * k) / np.tanh(k)
    out = out / max(np.max(np.abs(out)), 1e-9) * 0.89
    # tiny fade at the very edges to keep the loop clean
    f = int(0.01 * SR)
    out[:, :f] *= np.linspace(0, 1, f)
    out[:, -f:] *= np.linspace(1, 0, f)
    return out


def write_wav(path, st):
    import wave, struct
    x = np.clip(st, -1, 1)
    data = (x.T * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


if __name__ == "__main__":
    import time
    t0 = time.time()
    mix, sfx = build()
    print("built", time.time() - t0)
    out = master(mix, sfx)
    import os
    write_wav(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mix.wav"), out)
    print("written", time.time() - t0, "peak", np.max(np.abs(out)))

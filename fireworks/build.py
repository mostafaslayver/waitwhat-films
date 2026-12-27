"""Render the whole film locally: audio + frames -> mp4.

usage: python3 build.py out.mp4 [--frames-only] [--audio-only]
"""
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

import audio as A
import film as F
import pal as P


def times():
    f = F.get_film()
    launches = [(b['t0'] - 1.05, b.get('rise', 1.15)) for b in F.BEATS]
    launches += [(F.FIN_LAUNCH + 0.03 * i, F.FIN_BURST - F.FIN_LAUNCH - 0.03 * i) for i in range(11)]
    bursts = f.bursts
    finale_t = F.FIN_BURST
    willows = [b['t0'] + b.get('rise', 1.15) for b in F.BEATS if b.get('kind') == 'willow']
    multibreaks = [b['t0'] + b.get('rise', 1.15) for b in F.BEATS if b.get('kind') == 'multibreak']
    salutes = [b['t0'] + b.get('rise', 1.15) for b in F.BEATS if b.get('kind') == 'salute']
    return launches, bursts, finale_t, willows, multibreaks, salutes


def make_audio(path):
    launches, bursts, finale_t, willows, multibreaks, salutes = times()
    a = A.build(bursts, launches, finale_t, willows, multibreaks, salutes)
    A.write_wav(path, a)
    rms = np.sqrt((a ** 2).mean())
    print('audio rms %.3f peak %.3f' % (rms, np.abs(a).max()))
    return path


def make_video(path, audio_path):
    f = F.get_film()
    n = int(round(F.DUR * F.FPS))
    cmd = [
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (P.VW * P.SCALE, P.VH * P.SCALE),
        '-r', str(F.FPS), '-i', '-',
        '-i', audio_path,
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', path,
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n):
        fr = F.render(i / float(F.FPS))
        big = np.repeat(np.repeat(fr, P.SCALE, axis=0), P.SCALE, axis=1)
        p.stdin.write(big.tobytes())
        if i % 120 == 0:
            print('frame %d/%d  %.1fs' % (i, n, time.time() - t0), flush=True)
    p.stdin.close()
    p.wait()
    print('wrote', path, os.path.getsize(path) / 1e6, 'MB')


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '/downloads/fireworks.mp4'
    wav = '/tmp/fireworks.wav'
    make_audio(wav)
    make_video(out, wav)

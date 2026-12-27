"""Render a slice of frames to a silent mp4 segment.

usage: python3 segment.py START END OUT.mp4
"""
import subprocess
import sys
import time

import numpy as np

import film as F
import pal as P


def main():
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    F.get_film()
    cmd = [
        'ffmpeg', '-y', '-v', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', '%dx%d' % (P.VW * P.SCALE, P.VH * P.SCALE),
        '-r', str(F.FPS), '-i', '-',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18',
        '-pix_fmt', 'yuv420p', out,
    ]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(a, b):
        fr = F.render(i / float(F.FPS))
        big = np.repeat(np.repeat(fr, P.SCALE, axis=0), P.SCALE, axis=1)
        p.stdin.write(big.tobytes())
    p.stdin.close()
    p.wait()
    print('segment %d-%d in %.1fs -> %s' % (a, b, time.time() - t0, out))


if __name__ == '__main__':
    main()

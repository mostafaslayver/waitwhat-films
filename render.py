"""Render a slice of the mosquito film.

usage: python render.py START END OUTDIR
Renders frames [START, END) exactly as film4 draws them (same zoom curve, same
1080x1920 frame, doubled with nearest neighbour for a crisp pixel edge).
"""
import os
import sys

import numpy as np
from PIL import Image

import film4 as M

FPS = 30


def frame_at(i):
    t = i / float(FPS)
    return M.frame(M.zoom_at(t), t)


def main():
    a = int(sys.argv[1])
    b = int(sys.argv[2])
    out = sys.argv[3]
    os.makedirs(out, exist_ok=True)
    last = min(b, int(round(M.DUR * FPS)))
    for i in range(a, last):
        Image.fromarray(frame_at(i)).resize((M.W * 2, M.H * 2), Image.NEAREST).save(
            os.path.join(out, '%05d.png' % i))
    print('done', a, last)


if __name__ == '__main__':
    main()

"""Render pixel-art explainer films, a frame range at a time, as x264 segments.

usage:
  python render.py FILM START END OUT.mp4    render frames [START, END) into an mp4 segment
  python render.py --plan FILM SHARDS        print the shard plan for a workflow matrix (JSON)
  python render.py --audio FILM              build the film's music and print the wav path
  python render.py --list                    list the films in this repo

Every shard renders with the same x264 settings, so the segments concatenate with
-c copy and no seam. Frames are drawn at the film's own canvas and nearest-neighbour
scaled to the 1080x1920 delivery size.
"""
import importlib
import json
import os
import re
import subprocess
import sys
import types

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_W, OUT_H = 1080, 1920
CRF = 18


def _paperclip(M, i):
    return M.frame_at(i / float(M.FPS))


def _mosquito(M, i):
    t = i / float(M.FPS)
    return M.frame(M.zoom_at(t), t)


def _mosquito_v1(M, i):
    return M.frame(1.0, i / float(M.FPS))


def _plain(M, i):
    return M.frame(i / float(M.FPS))


def _plain_lang(M, i):
    """Films whose frame function takes the caption language (zipper)."""
    return M.frame(i / float(M.FPS), lang=os.environ.get("FILM_LANG", "en"))


def _fireworks_frame(M, i):
    return M.render(i / float(M.FPS))


def _fireworks_lang(pkg_dir):
    """strings.py picks the language with a module-level LANG, and film.py reads it at
    import time, so load strings with the language we were asked for before film.py
    imports it."""
    lang = os.environ.get("FILM_LANG", "en").strip().lower()
    path = os.path.join(pkg_dir, "strings.py")
    src = open(path).read()
    src, n = re.subn(r"^LANG\s*=\s*'[^']*'[ \t]*$", "LANG = %r" % lang, src, count=1, flags=re.M)
    if n != 1:
        sys.exit("could not set LANG in %s" % path)
    mod = types.ModuleType("strings")
    mod.__file__ = path
    exec(compile(src, path, "exec"), mod.__dict__)
    sys.modules["strings"] = mod


# name -> where the module lives, its fps, and the adapter that turns a frame index
# into a picture
FILMS = {
    "firearm": dict(pkg="firearm", module="film", fps=60, crf=19, render=_plain,
                    audio=dict(cmd=["python3", "firearm/audio.py"], out="firearm/mix.wav",
                               master=dict(filter="volume=5.2dB,alimiter=limit=0.816:level=disabled",
                                           out="firearm/audio_master.wav"))),
    "fireworks": dict(pkg="fireworks", module="film", fps=30, crf=18, render=_fireworks_frame,
                      setup=_fireworks_lang, prepare=lambda M: M.get_film(),
                      audio=dict(cmd=["python3", "-c",
                                      "import sys; sys.path.insert(0, 'fireworks'); "
                                      "import build; build.make_audio('fireworks/mix.wav')"],
                                 out="fireworks/mix.wav",
                                 master=dict(filter="volume=1.8dB,aresample=192000,"
                                                    "alimiter=limit=0.60:attack=0.1:release=80:level=false,"
                                                    "aresample=48000",
                                             out="fireworks/audio_master.wav"))),
    "zipper": dict(pkg="zipper", module="film", fps=60, crf=19, render=_plain_lang,
                   audio=dict(cmd=["python3", "zipper/audio.py", "A"], out="zipper/mix_A.wav",
                              master=dict(filter="alimiter=limit=0.851:level=disabled",
                                          out="zipper/audio_master.wav"))),
    # the interlock scene redrawn in flat vector (zipper/vec_film.py); its frame
    # function takes only time, and it is 7 s at 30 fps
    "zipper-vec": dict(pkg="zipper", module="vec_film", fps=30, crf=18,
                       render=_plain),
    "mosquito": dict(module="film5", fps=30, render=_mosquito),
    "mosquito-v1": dict(module="film4", fps=30, render=_mosquito_v1),
    "paperclip": dict(module="film2", fps=30, render=_paperclip),
}


def _load(name):
    if name not in FILMS:
        sys.exit("unknown film %r, known: %s" % (name, ", ".join(sorted(FILMS))))
    spec = FILMS[name]
    if spec.get("pkg"):
        p = os.path.join(ROOT, spec["pkg"])
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
        # film packages use plain module names (film, pal, ...), so drop any module of
        # the same name left behind by another film before importing this one
        for f in sorted(os.listdir(p)):
            if f.endswith(".py"):
                sys.modules.pop(f[:-3], None)
        if spec.get("setup"):
            spec["setup"](p)
    M = importlib.import_module(spec["module"])
    if spec.get("prepare"):
        spec["prepare"](M)
    return M, spec


def frame_count(M, spec):
    return int(round(M.DUR * spec["fps"]))


def _rgb(pic):
    im = pic if isinstance(pic, Image.Image) else Image.fromarray(np.asarray(pic, np.uint8))
    if im.mode != "RGB":
        im = im.convert("RGB")
    if im.size != (OUT_W, OUT_H):
        im = im.resize((OUT_W, OUT_H), Image.NEAREST)
    return im


def plan(name, shards):
    M, spec = _load(name)
    total = frame_count(M, spec)
    shards = max(1, min(int(shards), total))
    size = -(-total // shards)
    include = [{"start": s, "end": min(s + size, total)} for s in range(0, total, size)]
    return {"film": name, "fps": spec["fps"], "frames": total, "crf": spec.get("crf", CRF),
            "audio": bool(spec.get("audio")), "matrix": {"include": include}}


def render(name, a, b, out):
    M, spec = _load(name)
    fps = spec["fps"]
    total = frame_count(M, spec)
    a, b = max(0, a), min(b, total)
    cmd = ["ffmpeg", "-hide_banner", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (OUT_W, OUT_H),
           "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(spec.get("crf", CRF)),
           "-pix_fmt", "yuv420p",
           "-profile:v", "high",
           "-x264-params", "keyint=%d:min-keyint=%d" % (fps, fps), out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(_rgb(spec["render"](M, i)).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg failed writing %s" % out)
    print("rendered %s frames %d-%d of %d into %s" % (name, a, b, total, out))


def build_audio(name):
    M, spec = _load(name)
    a = spec.get("audio")
    if not a:
        return
    subprocess.run(a["cmd"], cwd=ROOT, check=True)
    out = a["out"]
    m = a.get("master")
    if m:
        # the film's mix is peak-normalised, not loudness-normalised: master it to the
        # delivery loudness before the mux
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", out,
                        "-af", m["filter"], "-c:a", "pcm_s16le", m["out"]],
                       cwd=ROOT, check=True)
        out = m["out"]
    print(out)


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--list":
        for name in sorted(FILMS):
            M, spec = _load(name)
            print("%-13s %5.1f s  %3d fps  %5d frames  audio=%s" % (
                name, M.DUR, spec["fps"], frame_count(M, spec),
                "yes" if spec.get("audio") else "no"))
        return
    if args[0] == "--plan":
        print(json.dumps(plan(args[1], args[2])))
        return
    if args[0] == "--audio":
        build_audio(args[1])
        return
    if len(args) != 4:
        sys.exit(__doc__)
    render(args[0], int(args[1]), int(args[2]), args[3])


if __name__ == "__main__":
    main()

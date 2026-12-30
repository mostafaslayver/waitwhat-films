"""Build the zipper film in both languages, end to end.

usage:
  python3 zipper/film.py OUTDIR [--only en|ar]

Renders the three scenes in each language, dissolves them together with the same
two 0.25 s transitions the cut uses, muxes the track, and writes
OUTDIR/zipper_film_en.mp4 and OUTDIR/zipper_film_ar.mp4 (1080x1920, 30 fps,
21.5 s each). It also writes OUTDIR/zipper_music.wav once.

The scene modules each print their own progress and nothing else; the timings
below are the ones the film was cut to:
  opening   7.00 s   210 frames   OPEN_LANG
  close-up 12.00 s   360 frames   GRIP_LANG
  ending    3.00 s    90 frames   CLOSE_LANG
  two 0.25 s dissolves at 6.75 and 18.5 -> 21.5 s total
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

OPEN_N, GRIP_N, CLOSE_N = 210, 360, 90
DISSOLVE = 0.25
OFF1 = 7.0 - DISSOLVE          # 6.75
OFF2 = 7.0 + 12.0 - 2 * DISSOLVE   # 18.5


def run(cmd, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, env=e)


def scene(name, out, lang_var, lang, n):
    run([PY, os.path.join(HERE, name), "render", out, "0", str(n)],
        {lang_var: lang})


def build(outdir, lang):
    tag = lang
    op = os.path.join(outdir, "open_%s.mp4" % tag)
    gp = os.path.join(outdir, "grip_%s.mp4" % tag)
    cl = os.path.join(outdir, "close_%s.mp4" % tag)
    scene("vec_open.py", op, "OPEN_LANG", lang, OPEN_N)
    scene("vec_grip.py", gp, "GRIP_LANG", lang, GRIP_N)
    scene("vec_close.py", cl, "CLOSE_LANG", lang, CLOSE_N)

    silent = os.path.join(outdir, "film_%s.mp4" % tag)
    graph = ("[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];"
             "[2:v]setpts=PTS-STARTPTS[c];"
             "[a][b]xfade=transition=fade:duration=%.2f:offset=%.2f[v1];"
             "[v1][c]xfade=transition=fade:duration=%.2f:offset=%.2f[v]"
             % (DISSOLVE, OFF1, DISSOLVE, OFF2))
    run(["ffmpeg", "-y", "-v", "error", "-i", op, "-i", gp, "-i", cl,
         "-filter_complex", graph, "-map", "[v]", "-an",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", "30", silent])

    final = os.path.join(outdir, "zipper_film_%s.mp4" % tag)
    run(["ffmpeg", "-y", "-v", "error", "-i", silent,
         "-i", os.path.join(outdir, "zipper_music.wav"),
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final])
    probe(final)
    for f in (op, gp, cl, silent):
        try:
            os.remove(f)
        except OSError:
            pass
    return final


def probe(path):
    subprocess.run(["ffprobe", "-v", "error",
                    "-show_entries", "format=duration,size",
                    "-show_entries", "stream=codec_type,width,height,nb_frames",
                    "-of", "default=nw=1", path], check=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    outdir = args[0] if args else "out"
    only = None
    for a in sys.argv[1:]:
        if a.startswith("--only"):
            only = a.split("=", 1)[1] if "=" in a else sys.argv[sys.argv.index(a) + 1]
    os.makedirs(outdir, exist_ok=True)

    run([PY, os.path.join(HERE, "music.py"), os.path.join(outdir, "zipper_music.wav")])
    langs = [only] if only else ["en", "ar"]
    for lang in langs:
        final = build(outdir, lang)
        print("built %s" % final, flush=True)


if __name__ == "__main__":
    main()

"""Build the pen film in both languages, end to end.

usage:
  python pen_film.py OUTDIR [--only en|ar] [--silent]

Renders the three scenes in each language, dissolves them together with the two
0.25 s transitions the cut uses, muxes the track if it is there, and writes
OUTDIR/pen_film_en.mp4 and OUTDIR/pen_film_ar.mp4.

  opening   7.00 s   210 frames   OPEN_LANG
  close-up 12.00 s   360 frames   GRIP_LANG
  ending    3.00 s    90 frames   RET_LANG
  two 0.25 s dissolves at 6.75 and 18.5 -> 21.5 s total
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

OPEN_N, GRIP_N, RET_N = 210, 360, 90
DISSOLVE = 0.25
OFF1 = 7.0 - DISSOLVE
OFF2 = 7.0 + 12.0 - 2 * DISSOLVE


def run(cmd, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True, env=e)


def scene(name, out, lang_var, lang, n):
    run([PY, os.path.join(HERE, name), "render", out, "0", str(n)], {lang_var: lang})


def build(outdir, lang, silent=False):
    op = os.path.join(outdir, "open_%s.mp4" % lang)
    gp = os.path.join(outdir, "grip_%s.mp4" % lang)
    rt = os.path.join(outdir, "ret_%s.mp4" % lang)
    scene("pen_open.py", op, "OPEN_LANG", lang, OPEN_N)
    scene("pen_grip.py", gp, "GRIP_LANG", lang, GRIP_N)
    scene("pen_return.py", rt, "RET_LANG", lang, RET_N)

    graph = ("[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];"
             "[2:v]setpts=PTS-STARTPTS[c];"
             "[a][b]xfade=transition=fade:duration=%.2f:offset=%.2f[v1];"
             "[v1][c]xfade=transition=fade:duration=%.2f:offset=%.2f[v]"
             % (DISSOLVE, OFF1, DISSOLVE, OFF2))
    final = os.path.join(outdir, "pen_film_%s.mp4" % lang)
    music = os.path.join(outdir, "pen_music.wav")
    if silent or not os.path.exists(music):
        run(["ffmpeg", "-y", "-v", "error", "-i", op, "-i", gp, "-i", rt,
             "-filter_complex", graph, "-map", "[v]", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-pix_fmt", "yuv420p", "-r", "30", final])
    else:
        silent_out = os.path.join(outdir, "pen_silent_%s.mp4" % lang)
        run(["ffmpeg", "-y", "-v", "error", "-i", op, "-i", gp, "-i", rt,
             "-filter_complex", graph, "-map", "[v]", "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-pix_fmt", "yuv420p", "-r", "30", silent_out])
        run(["ffmpeg", "-y", "-v", "error", "-i", silent_out, "-i", music,
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final])
        os.remove(silent_out)
    probe(final)
    for f in (op, gp, rt):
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
    args = sys.argv[1:]
    silent = "--silent" in args
    only = None
    for a in args:
        if a.startswith("--only"):
            only = a.split("=", 1)[1] if "=" in a else None
    pos = [a for a in args if not a.startswith("--")]
    outdir = pos[0] if pos else "out"
    os.makedirs(outdir, exist_ok=True)
    for lang in ([only] if only else ["en", "ar"]):
        print("built %s" % build(outdir, lang, silent), flush=True)


if __name__ == "__main__":
    main()

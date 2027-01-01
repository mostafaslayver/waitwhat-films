"""Build the speaker film in both languages, end to end.

usage:
  python film.py OUTDIR [--only=en|ar] [--silent]

Renders the three scenes in each language, dissolves them together with the two
0.25 s transitions the cut uses, muxes the track if it is there, and writes
OUTDIR/speaker_film_en.mp4 and OUTDIR/speaker_film_ar.mp4.

  wide      7.00 s   210 frames   WIDE_LANG
  macro    12.00 s   360 frames   COIL_LANG
  answer    3.00 s    90 frames   AIR_LANG
  two 0.25 s dissolves at 6.75 and 18.5 -> 21.5 s total
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

WIDE_N, COIL_N, AIR_N = 210, 360, 90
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
    op = os.path.join(outdir, "wide_%s.mp4" % lang)
    gp = os.path.join(outdir, "macro_%s.mp4" % lang)
    ap = os.path.join(outdir, "answer_%s.mp4" % lang)
    scene("s_wide.py", op, "WIDE_LANG", lang, WIDE_N)
    scene("s_coil.py", gp, "COIL_LANG", lang, COIL_N)
    scene("s_air.py", ap, "AIR_LANG", lang, AIR_N)

    graph = ("[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];"
             "[2:v]setpts=PTS-STARTPTS[c];"
             "[a][b]xfade=transition=fade:duration=%.2f:offset=%.2f[v1];"
             "[v1][c]xfade=transition=fade:duration=%.2f:offset=%.2f[v]"
             % (DISSOLVE, OFF1, DISSOLVE, OFF2))
    final = os.path.join(outdir, "speaker_film_%s.mp4" % lang)
    music = os.path.join(outdir, "speaker_music.wav")
    # crf 14: the thin air marks are sensitive to the encoder, and the loop's
    # last frame has to come back to the first frame cleanly
    enc = ["-c:v", "libx264", "-preset", "slow", "-crf", "14",
           "-pix_fmt", "yuv420p", "-r", "30"]
    if silent or not os.path.exists(music):
        run(["ffmpeg", "-y", "-v", "error", "-i", op, "-i", gp, "-i", ap,
             "-filter_complex", graph, "-map", "[v]", "-an"] + enc + [final])
    else:
        silent_out = os.path.join(outdir, "speaker_silent_%s.mp4" % lang)
        run(["ffmpeg", "-y", "-v", "error", "-i", op, "-i", gp, "-i", ap,
             "-filter_complex", graph, "-map", "[v]", "-an"] + enc + [silent_out])
        run(["ffmpeg", "-y", "-v", "error", "-i", silent_out, "-i", music,
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final])
        os.remove(silent_out)
    probe(final)
    for f in (op, gp, ap):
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

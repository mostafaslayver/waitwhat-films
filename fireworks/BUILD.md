# New Year fireworks film - build notes

Same code builds the English and the Arabic film; only `strings.py` changes.

## Requirements
- python3, numpy, Pillow (needs a Pillow built with libraqm for the Arabic shaping),
  ffmpeg with libx264 and aac.
- The Arabic film needs an Arabic font: `NotoSansArabic-Bold.ttf` (bundled here).
  `pal.py` reads it from `/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf`,
  so on a clean runner copy the bundled file there (or symlink it) before rendering.
  The English film does not touch the font.

## Which film
`strings.py`: `LANG = 'ar'` -> Arabic captions and the Arabic debris word.
`LANG = 'en'` -> film.py's own English captions; nothing else differs.

## Render a frame range
    python3 segment.py START END out.mp4
Frame indices at 30 fps, END exclusive: `python3 segment.py 0 120 seg0.mp4` renders
0.0-4.0 s as a silent 1080x1920 h264 segment. Twelve segments of 120 frames cover
the 48 s film (0 120 240 ... 1320).

## Assemble
    ffmpeg -y -f concat -safe 0 -i list.txt -c copy video_only.mp4
(list.txt has one `file '/abs/path/segN.mp4'` line per segment, in order)

## Audio (synthesised in code, no audio assets)
    python3 -c "import build; build.make_audio('/tmp/fw.wav')"

## Master + mux (this is the chain that produced the delivered masters)
    ffmpeg -y -i /tmp/fw.wav -af "volume=1.8dB,aresample=192000,alimiter=limit=0.60:attack=0.1:release=80:level=false,aresample=48000" /tmp/m.wav
    ffmpeg -y -i video_only.mp4 -i /tmp/m.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart out.mp4

Measured on the result with `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`:
-14.2 LUFS integrated, -2.5 dBTP true peak.

## Whole film in one go (single process, no segments)
    python3 build.py out.mp4

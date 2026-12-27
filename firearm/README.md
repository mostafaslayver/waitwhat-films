# Gun mechanism film — source

Pixel-art explainer Short: what happens inside a pistol between the trigger and
the bullet leaving the barrel. 1080x1920, 60 fps, 3000 frames, 50.0 s.

## Files

| file | role |
| --- | --- |
| `px.py` | pixel primitives and palette. Canvas is 540x960 art pixels, `SCALE = 2`, so the output is 1080x1920. |
| `range.py` | the shooting-range scene (opening and closing). |
| `gun.py` | the pistol cutaway and the three detail panels: primer, cartridge/gas, rifling. |
| `caption.py` | caption blocks and the opening question card. |
| `film.py` | timeline, stage routing, transitions, captions, `frame(t)`. |
| `audio.py` | builds the soundtrack (music + foley), writes `audio_master.wav`. |
| `render.py` | renders a frame range to an mp4 segment. |
| `STATE.md` | running notes on what is done and what is open. |

## Requirements

Python 3, numpy, Pillow. ffmpeg for the encode and the audio mux.

## Render

```
python3 render.py OUT.mp4 [CRF] [F0] [F1]
```

Renders frames `F0` to `F1` (exclusive) of the 3000-frame timeline into a
video-only mp4. Defaults: CRF 20, the whole film.

The film is 50 s, so a full render is 3000 frames. Shard it and concatenate:

```
python3 render.py seg0.mp4 20    0  500
python3 render.py seg1.mp4 20  500 1000
python3 render.py seg2.mp4 20 1000 1500
python3 render.py seg3.mp4 20 1500 2000
python3 render.py seg4.mp4 20 2000 2500
python3 render.py seg5.mp4 20 2500 3000
printf "file 'seg0.mp4'\nfile 'seg1.mp4'\nfile 'seg2.mp4'\nfile 'seg3.mp4'\nfile 'seg4.mp4'\nfile 'seg5.mp4'\n" > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy video_silent.mp4
```

Six shards of 500 frames. Use `-g 60` (keyint 60) on the encode so the shards
join cleanly and the loop point is a keyframe.

## Audio

`audio.py` writes `audio_master.wav` (48 kHz stereo, exactly 50.0 s). Mux after
the video is concatenated:

```
ffmpeg -i video_silent.mp4 -i audio_master.wav -c:v copy -c:a aac -b:a 192k \
       -shortest gun_EN.mp4
```

The film loops: the last frame and the first frame are the same composition, so
the mux must not add silence at either end.

## Where it renders

The delivery render runs on GitHub Actions, not on a workstation. The job
checks out the commit, runs the six shards, concatenates, muxes the audio and
uploads the mp4 as an artifact. Everything here is portable: no absolute paths,
no local assets outside this directory.

## The shot

The gunshot is a real recording, not synthesised: `assets/shot_meaty.wav`,
"Meaty Gunshot" by freesound_community, used under the Pixabay Content
Licence (free for commercial use, no attribution required),
https://pixabay.com/sound-effects/film-special-effects-meaty-gunshot-101257/
The file is trimmed of leading silence and peak-normalised to -1 dBFS and is
otherwise untouched: no filtering, no compression, no pitch work. It is placed
at both shot moments (3.40 s in the range scene, 34.60 s at the muzzle) with
gain and pan only.

## The two languages

One source, two cuts. `FILM_LANG=ar` switches the on-screen type to the Arabic
(fusha) set; everything else is identical: same frames, same music, same shot,
same loop, same 50.000 s.

```
python3 render.py seg0.mp4 19 0 500          # English (default)
FILM_LANG=ar python3 render.py seg0.mp4 19 0 500   # Arabic
```

`film.py` holds `CAPTIONS_EN` and `CAPTIONS_AR` with the same 18 timings, and
`QUESTION_EN` / `QUESTION_AR` for the opening card. `caption.py` draws Arabic
right-to-left with `direction="rtl"`, `language="ar"`, using
`/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf` (Debian/Ubuntu package
`fonts-noto-core`). If the runner does not have that font, either install the
package in the job or commit the ttf and point `FONT_AR` at it; the font is
under the SIL Open Font Licence, so committing it is fine.

The audio does not change between the cuts, so `audio.py` and
`audio_master.wav` are built once and reused.

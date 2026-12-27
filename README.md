# waitwhat films

Pixel-art explainer films. Every film's final render runs on GitHub Actions; nothing is
rendered for delivery on a local machine.

## Films in the repo

```
python render.py --list
```

| film | source | length |
|---|---|---|
| `firearm` | `firearm/` (px, range, gun, caption, film, audio) | 50 s, 60 fps, 3000 frames |
| `fireworks` | `fireworks/` (film, strings, pal, fx, scene, props, crowd, audio, build, segment) | 48 s, 30 fps, 1440 frames |
| `mosquito` | `film5.py` (with `film2.py`, `clip_hi.py`) | 30 s, 30 fps, 900 frames |
| `mosquito-v1` | `film4.py` | 30 s, 30 fps, 900 frames |
| `paperclip` | `film2.py`, `clip_hi.py` | 31 s, 30 fps, 930 frames |

`render.py` holds the registry: name -> where the module lives, its fps, and the adapter
that turns a frame index into a picture.

## Render a film

Actions -> render -> Run workflow, pick the film and how many parallel frame jobs.

- `plan` reads the film module and works out fps, frame count and the frame shards
- `segments` renders each shard on its own runner as an x264 segment, 6 jobs by default
- `film` concatenates the segments with `-c copy`, checks the frame count, builds the
  music (`python render.py --audio <film>`), muxes it, and publishes a release tagged
  `latest-<film>`

Every shard uses the same encoder settings (CRF 18, keyint = fps), so the segments
concatenate with no seam. A frame is a pure function of its index, so any shard can be
re-rendered on its own.

The film is always at the same URL:

```
https://github.com/mostafaslayver/waitwhat-films/releases/download/latest-<film>/<film>.mp4
```

## Language cuts

`lang` is `en` or `ar`. The English cut publishes as `latest-<film>`, any other cut as
`latest-<film>-<lang>`, with the file named `<film>_<LANG>.mp4`.

Arabic captions need Noto Sans Arabic Bold at
`/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf`. `fireworks/` ships its own copy and
the workflow installs it in the plan, segment and film jobs: the plan step builds the film
object and measures the Arabic caption lines before a single frame is drawn, so it needs the
font too.

## Adding a film

1. Drop the film's modules in a folder named after the film, or at the repo root.
2. Register it in `render.py`: module, fps, the frame adapter, and an `audio` command if
   the film builds its own music.
3. Add the name to the film list in `.github/workflows/render.yml`.
4. Do not commit wavs or mp4s. Music is generated, or committed as a compressed file in
   `audio/<film>.m4a` and the mux step picks it up.

Frames are drawn at the film's own canvas and nearest-neighbour scaled to 1080x1920 on
the way out, so the pixel grid stays crisp.

## Films not in this repo yet

Published before this repo existed, sources not kept. Not being rebuilt; each goes in only
if its package comes back:

brain-myth pilot, glow stick, candle, onion, straw, mirror, lightning, ice, volcano,
Mpemba (EN + AR), zipper.

Every new film from here on is added here first and rendered on Actions in both language
cuts before it goes anywhere else.

# Zipper film - repo drop-in

An explainer film on how a zip holds: the teeth, the hook, the wedge, the slider
and the pull. Pixel art, 540x960 art pixels doubled to 1080x1920, nearest
neighbour, no anti-aliasing, 60 fps, 48.0 s, 2880 frames, no voice-over, music
bed, seamless loop.

Drop the tree in at the repo root, next to `firearm/`, and it registers itself
in `render.py` and the render workflow the same way the other films do.

## What is here

```
render.py                     film registry (zipper entry added), shard plan, audio, render
requirements.txt              numpy, pillow
.github/workflows/render.yml  workflow (zipper in the film list, lang input, -ar artifact)
zipper/px.py                  the painter: masks, fills, gradients, sprites, Canvas
zipper/light.py               the light pass: point lights, normals, rim, AO, bloom, dither
zipper/zipper.py              every drawing in the film (teeth, tapes, slider, pull, panels)
zipper/caption.py             on-screen type, English and Arabic
zipper/film.py                the timeline: 7 scenes, dissolves, 12 captions, question card
zipper/audio.py               the music bed generator (bed A and bed B)
zipper/CAPTIONS.md            the caption sheet, both languages, generated from film.py
audio/zipper-mix-A.mp3        bed A, the one that was picked
audio/zipper-mix-B.mp3        bed B, the alternative
audio/zipper-mix-A.wav        bed A as a 48.0 s 44.1 kHz wav, for muxing by hand
```

## Render

```
python render.py --list                       # zipper shows as 48.0 s / 60 fps / 2880 frames
python render.py --plan zipper 6              # shard plan for the matrix
python render.py zipper 0 480 seg_00000.mp4   # one shard, frames [0, 480)
python render.py --audio zipper               # build the bed, master it, print the wav path
```

On Actions: workflow_dispatch, film `zipper`, `shards` 6 to 10, `lang` en or ar.
English first. Arabic is the same cut and the same timings with the Arabic
captions; the artifact and the release tag take an `-ar` suffix.

A frame is a pure function of its index: no shared state, no randomness that
is not seeded by the frame, so the shards stay independent.

## The scenes: what actually exists

Seven scenes, 48.0 s, with 0.7 s dissolves centred on each boundary. All seven
draw in both languages and were run end to end after the last edit.

| # | scene | in | out | code | state |
|---|---|---|---|---|---|
| 1 | wide | 0.00 | 7.20 | `scene_wide` -> `Z.jacket` at 1.7x | draws; look rejected |
| 2 | column | 7.20 | 14.40 | `scene_column` -> `Z.jacket` at 3.4x | draws; look rejected |
| 3 | hook | 14.40 | 21.60 | `scene_hook` -> `Z.panel_hook` | draws; contact face and warm seam added, never reviewed |
| 4 | cut | 21.60 | 28.80 | `scene_cut` -> `Z.cut` / `Z.slider_cut` | draws; look rejected |
| 5 | wedge | 28.80 | 36.00 | `scene_wedge` -> `Z.panel_wedge` | draws; look rejected |
| 6 | lock | 36.00 | 42.00 | `scene_lock` -> `Z.panel_lock` | draws; was accepted as a still, then rejected with the rest |
| 7 | wide2 | 42.00 | 48.00 | `scene_wide` again | draws; closes the loop, frame 0 == last frame |

Straight about that column: "draws" means the code runs and produces the frame
it is supposed to produce. It does not mean the drawing is any good. The owner
of this film rejected the look of every scene above, so treat the geometry and
the timing as the reusable part and the rendering as something that has to be
redone on the new light pass.

Not built, and deliberately not in the timeline:

- `Z.panel_y` - the plan view from above, copied from the Wikimedia Commons
  "Zipper animated" explainer: fixed camera looking down, two tapes diverging,
  translucent body whose outline is the Y, V wedge between the arms, teeth
  turning square at the throat and leaving as one interlocked column. It draws,
  it is the clearest read of the Y we have, and it is not wired into `film.py`
  because the method changed underneath it. Candidate for scene 2 or 3.
- `Z.panel_channel` - a channel close-up, draws, unused.
- No scene shows what drives what at the scale the owner asked for: the pull
  and the body being driven down are described, not shown moving together.

## The light pass

Scenes no longer paint final colours. `px.canvas()` returns a `Canvas`: RGB
albedo plus a float height field. Every `paint`/`blend` stamps the height, so a
shape drawn later sits above what was drawn before it. `px.finish()` hands the
albedo and the height to `light.py`, which does the rest:

- `normals(height, strength)` - the normal from the height field
- `light_dir(h, w, pos)` - per-pixel direction to a point light
- `point_light(...)` - additive, exponential falloff
- `shade(albedo, height, lights, ambient, rim, ao)` - N.L diffuse from each
  light, a rim where the height steps, ambient occlusion from the height field
- `bloom(rgb, radii=(2, 6, 14))` - additive multi-radius bloom above a threshold
- `quantise(rgb, levels=18)` - ordered-dither snap so gradients read as pixel
  art instead of banding

`film.py` gives each scene its own key lights in `SCENE_LIGHTS`, so the lock
scene can carry a warm light at the mechanism while the wide shots stay cool.

What this is not yet: tuned. The defaults (ambient 0.55, key 0.95, rim 0.35,
ao 0.45, bloom 0.60, 18 levels) are a starting point chosen to keep the mid
tones; they have not been looked at frame by frame, because this package was
built under an order not to render locally.

## What to port from the fireworks film rather than have me write

1. `box_blur` - mine is a separable box blur, correct but plain. Take theirs.
2. `bloom` - mine is three box blurs at fixed radii. Theirs is tuned; take it
   and keep the signature `bloom(rgb, radii, weights, threshold, amount)`.
3. `point_light` - I wrote an exponential falloff light. Port theirs if it
   supports coloured falloff and more than a couple of lights at once; the lock
   scene wants a tight warm light plus a broad cool one.
4. **Alpha-composited sprites** - I did not write this. Our sprites blit through
   a boolean mask, so edges are hard and a tooth cannot be shaded by what is
   behind it. At 3-4x the teeth are the whole picture and this is the port that
   matters most.
5. **The 5x5 pixel font for Latin** - I did not write this either. Our captions
   are TTF (DejaVu Bold) rasterised at 1080, which is smooth type sitting on
   pixel art. Their 5x5 font is the right answer for the Latin captions.
6. **Real Arabic rasterised to pixel dots** - same problem on the Arabic side.
   Our Arabic is shaped TTF with RaQM; theirs is rasterised into the pixel
   grid. Port it, and keep the gold-word rule: exactly one gold word per line.

What I would keep from here rather than replace: the height-field relief and
the `shade` model, because it is what lets a flat 2D painter get per-object
lighting without a 3D pass, and the `Canvas` / `paint` seam itself.

## Music

`zipper/audio.py A` or `B` builds a 48.0 s bed as `zipper/mix_<bed>.wav`;
`render.py --audio zipper` masters it to `zipper/audio_master.wav` and prints
the path, which the workflow muxes. Bed A is the one that was picked. Both are
included as mp3s so they can be listened to without building.

## Cost

About 3.8 s per frame for the detailed panels on this machine, roughly 1.5-2 s
on a GitHub runner, so 2880 frames is around 30 minutes on 6 shards and 18-20
minutes on 10. The firearm film, 3000 frames, took 14 minutes on 6 shards, so
expect the zipper to be the slower of the two: the light pass adds a full-frame
bloom on every frame.

## Open problems, in the order they matter

1. The look. Nothing here has been approved and the light pass has never been
   looked at. First job in the repo is a tuning round on one scene.
2. Teeth at 3-4x still read as bars, not hooks. Needs the alpha sprite path and
   a real nub shape, not a rectangle with a highlight.
3. The plan-view Y (`panel_y`) should be in the timeline; it is the only view
   that makes the Y legible.
4. Nothing yet shows the pull driving the body. That is the beat the film is
   about.

# New Year fireworks film (English) - state

Rendered: `/downloads/fireworks_EN_v1.mp4` - 48.0 s, 1080x1920, 30 fps, with audio (15.7 MB).
Frames sheet: `/downloads/fireworks_frames_sheet.png`, loop seam: `/downloads/sheet_loop.png`,
camera tilt: `/downloads/sheet_tilt.png`.

## Files
- `pal.py` - palette, 5x5 pixel font, text plates, blur/glow, additive light helpers.
- `scene.py` - static background (sky, stars, ridges, pagoda, far shore, lake, bank, railing).
- `crowd.py` - night-crowd silhouettes with warm rim light; 7 staggered rows; arms up on each burst.
- `props.py` - yatai stalls, paper lantern sprite, lantern strings.
- `fx.py` - shells, bursts, star physics, smoke, shock ring, HAPPY NEW YEAR pattern shell.
- `film.py` - timeline (11 beats + finale), camera tilt, captions/countdown plate, compositor.
- `audio.py` - synthesized festival score (taiko, koto, marimba, bell, sub) + firework SFX.
- `segment.py START END OUT.mp4` - render a frame slice to a silent mp4 (used because a full
  render exceeds one bash call; 120 frames ~ 21 s).
- `sheet.py` / `check_loop.py` - frames sheet and loop-seam check.
- `build.py` - one-shot audio + whole-film render (needs a long-running process; not usable in
  a 120 s bash call).

## Rebuild
```
for s in 0 120 240 ... 1320; do python3 segment.py $s $((s+120)) seg/s$s.mp4; done
# concat IN NUMERIC ORDER (alphabetical order scrambles the film - cost me one bad render)
ffmpeg -f concat -safe 0 -i list.txt -c copy /tmp/video_only.mp4
python3 -c "import build; build.make_audio('/tmp/fw.wav')"
ffmpeg -i /tmp/video_only.mp4 -i /tmp/fw.wav -c:v copy -c:a aac -b:a 192k -shortest out.mp4
```

## Still to do
1. Push this code to github.com/mostafaslayver/waitwhat-films and run the Actions workflow
   (render.yml matrix + encode + release). Instinct's GitHub integration is read-only; the
   previous route was signing into GitHub in the cloud browser.
2. Arabic version (Modern Standard Arabic, per Mostafa's new rule) - same picture and sound,
   Arabic captions only; build after he approves the English.
3. Optional polish: more varied crowd poses, more mountain detail, a longer final hold.

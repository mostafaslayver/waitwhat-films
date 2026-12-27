# Gun film (why a firearm fires) — state

Delivered to main: English cut v1 (gun_EN_v1.mp4, 50.000 s, 1080x1920, 30 fps,
-14.3 LUFS / -1.1 dBFS, loop diff 0.18) + frames sheet + music stem. Nothing uploaded.
Waiting on Mostafa's review before the Arabic MSA version (his rule: one version at a time).

Build: all Python + numpy + PIL + ffmpeg, no external assets.
  px.py      drawing primitives (270x480 logical canvas, 4x nearest upscale)
  range.py   the shooting-range scene (dusk, shooter, target, bird, smoke)
  gun.py     the cutaway pistol + the three zoom panels (primer / gas / rifling)
  caption.py on-screen type at 1080x1920 (DejaVu Sans Bold, dark plate, one gold word)
  film.py    timeline, transitions, caption schedule, frame(t) -> PIL image
  audio.py   music + SFX synth (48 kHz), writes mix.wav
  render.py  segments to x264: python3 render.py out.mp4 19 0 375   (4 segments of 375)

Re-render: four segments, concat, then mux audio_master.wav.
  ffmpeg -y -i mix.wav -af "volume=5.2dB,alimiter=limit=0.85:level=disabled" audio_master.wav

To change: caption text/timings are CAPTIONS in film.py; scene state is cutaway_state /
range_state / panel*_state in film.py; art is in gun.py / range.py.

Arabic: PIL here has RaQM, so Arabic shaping works with direction="rtl" and
NotoSansArabic-Bold; check the shaped text on screen before rendering the whole film.

Arabic test done (not sent): PIL has RaQM, so
  ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf', 58)
  d.text(..., direction='rtl', language='ar')
shapes and orders correctly; sample at /downloads/ar_test.png. For a gold word inside an
Arabic line, lay the words out right-to-left with textlength(direction='rtl') and colour
the target word. Plate padding needs a little more on the left for the final glyph.

## v2 progress log (Dec 27)

Canvas: 540x960 logical, SCALE=2 -> 1080x1920.
Rewritten at 2x: range.py (sky/sun/clouds/hills/field/target/bird/bench/shooter/shadows),
gun.py (cutaway + 3 zoom panels + hand), px.py primitives.

Done this session:
- Sun moved to (470,505) with a real disc + glow; chunky pixel cumulus via _cloud()/_shift();
  three birds crossing the sky; bench fully in frame (x18..168); long low-sun shadows (_shadow()).
- Shooter recoil now travels through the body: shoulders -5r, head -2r lag, elbow drops,
  bent-arm crease + cuff, shaped boots with soles, support hand shaded darker.
- Hand: fingers are now ONE scalloped silhouette with crease lines (was four separate pills).
  Still the weakest element in the cutaway: the palm reads as a slab.

Open before render:
1. Cutaway hand palm still reads as a wooden slab; grip is hidden behind it. Needs one more pass
   (narrow the palm, show the grip's checkering at the edges, add a shadow where the grip presses).
2. Panel 2 (gas seals the case) reads abstract: the case wall / chamber needs clearer structure.
3. film.py motion: slide bounce added; still to add per parent's list - hammer arc, primer flash
   flicker, powder burn spreading inward, engraving sparks, feed motion, case ejection arc.
4. Then: render 4 segments (0-375/375-750/750-1125/1125-1500) with `python3 render.py segN.mp4 19 f0 f1`,
   concat, mux audio_master.wav, verify 50.000 s, loop diff, -14 LUFS, frames sheet.
5. v2 to parent with frames sheet + honest weakest-element note. No upload.

## 27 Dec 14:47 — Arabic cut

- `FILM_LANG=ar` selects the Arabic (fusha) caption set and question card. Approved line for line by Mostafa before any render.
- `film.py`: `CAPTIONS_EN` / `CAPTIONS_AR` (same 18 timings), `QUESTION_EN` / `QUESTION_AR`, `LANG`, `RTL`.
- `caption.py`: RTL path for `draw_text_block` and `draw_question` — words laid out right to left, each drawn with `direction="rtl"`, `language="ar"`, Noto Sans Arabic Bold; plate and gold word measured with RTL metrics.
- Picture, music, shot, loop and length are untouched: the two cuts differ only in type.
- Verified on rendered frames at 1.0, 8.0, 20.0, 27.0, 34.7, 47.5 s: shaping, word order, gold word and plate all correct.

## Builds (git, no remote)

- `209e8af` — v2 render-ready. Frozen: the build the parent approved the level of.
  Range, cutaway, panels, hand pass, tightened framing. Render this if the user says yes.
- `8c52594` — next build on top: gas panels rewritten as a vertical cartridge cross-section,
  rifling panel with a shaped projectile + lands + sheared grooves, solid trigger guard.
  Full 34-frame sweep re-run after these changes; nothing else moved.

Restore either with `git checkout <sha> -- '*.py'`.

## Render recipe (unchanged, verified 0.49 s/frame)
python3 render.py segN.mp4 19 f0 f1  x4 (0-375, 375-750, 750-1125, 1125-1500)
ffmpeg concat + mux audio_master.wav -> 50.000 s, 1080x1920, 30 fps.
Loop diff first vs last frame: 0.04/255.
Audio master: -14.3 LUFS, peak -1.1 dBFS.

## Open
- Waiting on the user's level verdict. Do not render for delivery until main says yes.
- Arabic build + 2 Jan slot only after English approval.

## 27 Dec 09:46 — hand dropped, 1.10 exit beat sent
- His call: no hand in the explanation. hand_alpha defaults to 0.0 in cutaway_state; the hand is gone from the cutaway and panels. Range scene keeps its shooter figure.
- Muzzle flash re-cut so the star is whole inside the frame (r=20, tighter points, smaller glow). Outer glow still bleeds past the right edge as light spill.
- Caption on gun stages at 0.33H.
- Sent Main: gun_exit_beat_110d.mp4 + strip (2 s, 120 frames, 60 fps, frames 2058-2178) plus portability notes for the repo agent.
- STANDING RULE: the final render happens on GitHub Actions, never in the workspace. Local renders are preview clips and single frames only.
- Next: more detail on pistol + cartridge, and smoother motion (easing / sub-frame interpolation on slide, bullet, hammer), then re-cut the beat for review.

## 27 Dec 09:47 — repo package handed off
- Portability done: /workspace/gun paths in audio.py and film.py made relative; README.md written with layout, entry point, deps, audio mux step and the sharding plan.
- gun_film_src.zip (37 KB, 10 files, no wavs, no stale renders) tested as a clean copy: renders + muxes standalone, 0.68 s/frame.
- Audio decision for the repo: generate mix.wav from audio.py (seeded, 2 s). Wavs stay out of git; commit an AAC encode if an artifact is wanted.
- I cannot message other agents; Main forwards the zip to agent-01MAV7BGX01S6GAV66CD6PKN57.
- NEXT PASS (not started): more detail on the pistol and cartridge, and smoother motion — easing on trigger/hammer/slide, sub-frame interpolation on the slide return and the travelling bullet, softer flash ramp.

## 27 Dec 09:49 — bullet travel bug fixed
- Bug he caught: bullet_x ramp ended at t=34.60 and held, so the bullet froze 114 px short of the muzzle for the rest of the gun stage.
- Fix: travel to bx=302 (nose at the muzzle) at t=34.60, then bx = 302 + 260*(t-34.60) so it flies off frame; case_mode goes "empty" at t>34.58. Bullet drawing moved out of the case block into its own section in gun.py, drawn for 0 < bx < 700 at absolute x (CHAMBER_X0 + CASE_L + bx), so it no longer rides with the slide.
- Verified with a per-frame nose-x table (453 at f2058 rising to 974 at f2178, every step advances) and by pixel-measuring the drawn highlight.
- Case still ejects at t=38.85 (rides back with the slide from 36.95). Offered Main an earlier ejector point if he wants it.
- NEXT: drawing detail on pistol + cartridge, smoother motion (easing, sub-frame interpolation).

## 27 Dec 09:50 — motion audit
- Audited every frame of the film for per-frame jumps in slide_x, bullet_x, trigger, hammer.
- Fixed: the heavier slide settle now ramps in from zero (was a 1.64 px pop at t=42.30, now 1.05 px max at 42.38, which is the intended fast snap); trigger press eased (was linear); bullet_x no longer resets to 0 at the stage boundary (was a 869 px discontinuity, invisible but wrong).
- Remaining max per-frame steps: slide 1.05 px (the settle), bullet 1.08 px median while travelling, hammer 0.04.
- NEXT (owed, not started): drawing detail on pistol + cartridge, then sub-frame interpolation check on the slide's fast phase, then send Main one pistol frame, one cartridge frame and a recoil/return clip.

## 27 Dec 12:01 — serrations fixed + detail pass 1
- Serrations were full-height bars painted over the window, crossing the barrel, spring and frame. Now: raked grooves on the slide's top wall only, clipped to the slide mask, dark inside + worn bright lip. Rear 7 @ 9px, front 4.
- Cartridge panel: chamber walls now run the full height so the bullet is seated inside them (it used to float above the wall tops). Bullet shading rebuilt as an interpolated per-column gradient (no banding) + crimp line + shadow.
- Grip: magazine body with form gradient and lit far wall, base plate with worn lip, front/back straps with stipple.
- Sent Main: gun_pistol_v3.png, gun_cart_v3.png, gun_recoil_v3.mp4 (5.3 s, 60 fps, frames 2232-2552), gun_recoil_strip.png.
- Still weak (told Main): trigger guard is a flat chunky U; grip sits partly off the LEFT edge at 1.10 so half its detail is off screen; ejected case reads as a stick; primer reads like a valve.
- Next: ejected case (tumbling, proper 3D-ish brass), primer seat, trigger guard.

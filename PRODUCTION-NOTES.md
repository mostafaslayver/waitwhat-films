# Production notes

## Why the firearm recoil scene reads (37.0 - 44.7 s)

The clearest mechanism-in-motion in this repo. It is the standard the next film
has to hit, so here is what it actually does.

**One cause and effect chain.** Recoil throws the slide back, the spring
compresses, the empty case leaves through the ejection port, a fresh round rises
and the slide runs home. Four beats, each one the direct result of the one
before. A viewer who knows nothing about pistols can still predict the next
beat, which is what "reads" means.

**Every moving part is a different value.** Slide, barrel, case, spring, frame
and hand are separate tones. Nothing shares a value with the thing behind it, so
no part has to be found by its outline.

**Motion is monotonic and short.** Each beat moves one way only and finishes in
about two seconds (37.0-39.2 recoil, 39.2-41.0 case out, 41.0-42.6 round in,
42.6-44.7 ready). No easing back and forth, no simultaneous unrelated motion.

**Fixed cutaway.** The camera never moves and the section never changes. The
audience is not re-learning the layout every beat.

**Nothing is hidden behind anything.** Every part that matters sits in the cut
plane or in front of it. The 3/4 cutaway is chosen so the path of the round, the
case and the slide are all visible at once.

**One caption per beat, at the beat.** The caption list carries the explanation
so the drawing only has to carry the motion.

### Checks to run before animating a mechanism

1. Silhouette: freeze the mid-beat frame, black out the fills. Can you still tell
   which part is moving?
2. Value: put the moving part against what is behind it. If the two are within
   one step, change one of them.
3. Occlusion: does the moving part pass behind anything at the moment that
   matters? If yes, change the camera, not the motion.
4. Chain: write the beats as sentences. If any sentence is not the result of the
   previous one, the sequence is wrong.
5. Length: one beat, one direction, about two seconds at 60 fps.

### What this means for a new series

Code-drawn faces and character acting come out crude; machined parts, cutaways,
architecture, maps, objects, silhouettes and light come out well. Build the
explanation into the geometry and the motion, and let the drawing carry the
explanation rather than a performance.

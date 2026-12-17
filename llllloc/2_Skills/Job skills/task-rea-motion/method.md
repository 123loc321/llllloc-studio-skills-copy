# REA motion: method and gotchas

Every line here was learned on the mhdlabss reel (6-7 Dec 2026). Numbers are from that job.

## Contents
- CLOCK
- TRACK
- FIT
- PLATES AND LIFTED ASSETS
- GRAIN AND TEXTURE
- FONTS
- HYPERFRAMES
- CHECK
- HELPERS

## CLOCK

- Social video often animates on twos: 15 fps samples inside a 29.97 file. New content appears on a fixed set of offsets in a 10-frame cycle (seen: 9,0,2,4,6 in shots 1-2, and 0,2,3,6,8 in shots 3-5). Inferred cause: After Effects Posterize Time or a 15 fps comp. Not proven.
- The display gaps (1, 2, 3 frames) are rounding. The proof: per-sample steps are exactly even on the grid (shot 5 zoom +0.000933 per sample whether the gap was 1, 2 or 3 frames; shot 2 card width +2.00 px per sample).
- The rule per shot: the odd offset shows the neighbour grid sample. Shots 1-2: offset 9 shows the sample of offset 8 (`f-1`). Shots 3-5: offset 3 shows the sample of offset 4 (`f+1`, and 213-215 showed 214). Shot 6 sampled on odd frames and was fitted on display frames.
- Test, never assume: fit one clean move on display frames and on the grid (`clock = first + 2.002*k` or the offset rule). The lower residual wins.
- A sample list comes from the element's own track: a change above its noise floor (a scale step 1.5e-4 was noise; real steps were 2e-4 and more). Whole-frame diff thresholds both miss and invent samples.

## TRACK

| Element | Tool | Note |
|---|---|---|
| Flat panel, card, tile | colour mask, `edge_x` on a blurred row | sub-pixel edges; symmetric edges reveal a zoom about the centre |
| Photo, footage plate | `photo_motion.ecc` (affine, coarse to fine) | mask text and UI out of the template; chain outward from a reference frame in both directions |
| Small icon, cursor | `tmatch.track` | multi-scale when it grows; tip, not box centre |
| Pixel shape, chevrons | trace a polygon per sample | rotation by angle per sample when it spins |
| Text typing | right edge of each line per sample, in the group's own coordinates (inverse-warp the frame) | reveals by clip width per sample |
| Opacity | mean of a region against the plate | stepped values per sample |

- Group test: if two elements share a transform (photo + UI, photo + title), track them separately and compare. The caption in shot 3 shared only the linear push, not the photo's extra ease.
- ECC bias: text that changes near the reference frame pulls the result about 1 px. Re-check with a second reference frame. A miss that moves with the reference is the tracker, not the build.
- Scene starts: frames 1-2 of a shot can carry the previous shot's transition (shot 3 f136-137: white card margin 16/13/15/13 px). Look before tracking.

## FIT

- `fit(t, v, v0=None, v1=None)` solves start, frames and both handles together. Pin v0/v1 only when a hold shows the true value. Never threshold the last moving frame: it shortens an ease-out tail.
- Two moves stacked (a slow linear push plus an ease-in pop) fit as linear + residual bezier, not one curve.
- Fewer than 4 samples inside a move: the curve is not identified. Key the samples, mark tier B, say so.
- Pivot of a zoom: from translation, `c = t / (1 - s)`, least squares over samples with |1-s| > 0.02.
- Report the curve's closest named ease (`closest`), but build the fitted numbers.

## PLATES AND LIFTED ASSETS

- Static ground: temporal median over frames where it is uncovered.
- Moving photo: inverse-warp each sample into one wide canvas (margins for the zoom-out and pan), mask text pixels per frame, median. Pixels never uncovered: inpaint, and count them in the spec.
- A median plate of a grainy photo scored better than one sharp frame (shot 5: 0.953 against 0.942), because the reel's grain moves.
- Text over a photo found with a provisional low-percentile plate, then deviations, then a median.

## GRAIN AND TEXTURE

Run `grain.py g1 g2` (two far-apart frame groups of one shot):
- A, screen-fixed (split-group corr > 0.3; shot 3: 0.56): extract it. Median of (reference - render), high-passed, written as an overlay PNG with `mix-blend-mode: overlay`, gray 128 = no change. Shot 3 rose from SSIM 0.820 to 0.925.
- B, re-randomised per sample (neighbour corr < 0.2; shot 5: 0.12): cannot be copied. Leave it out, name it as the SSIM limit.

## FONTS

- His rule (8 Dec 2026): real text in an installed or open-source font, never a matte.
- `font_match.py "<text>" crop.png [--italic] [fonts...]` ranks fonts by shape overlap (IoU) after fitting size and letter-spacing. The crop must be clean text (colour-key it off a photo first). Add open-source candidates from fonts.google.com into `assets/fonts/` and pass them.
- In the scene: `@font-face` to the file in `assets/fonts/` (HyperFrames lint needs it). Inter Variable is in the HyperFrames app folders.
- Check the pick: overlay the rendered line on the crop; whole-word box within 1 px, then letter edges. Report the font and the IoU.

## HYPERFRAMES

- Rational fps only: `--fps 30000/1001` (29.97 is refused). Frame n renders at (n-1)/fps. PNG sequence is RGBA: composite over black.
- `scene.py` drives a content timeline in source-clock time through a proxy tween; the hold table maps display frame to clock frame. `<html data-smooth="1">` gives the smooth master.
- A `tl.set` at time 0 does not render on a seek to 0: `scene()` runs `tl.progress(1,true).progress(0,true)` after the keys.
- A pose computed in `onUpdate` does not fire on a seek to 0: pass it as `ondisplay` too.
- Animate `x`, `y`, `scale`, never `top` or `left`: lint fails (integer snapping).
- One root `index.html` only: helper roots go to `tests/`.
- Keys from fits: `tl.fromTo(sel, {prop: v0}, {prop: v1, duration: fr(frames), ease: cb(x1,y1,x2,y2), immediateRender: false}, fr(start-first))`.

## CHECK

- Re-track the render with the same tool and the same mask as the reference. Report the worst px per element and the frame.
- SSIM per frame (`compare.score`), full and with text masked. Noise floor: a reference frame against its own repeat (0.995-0.999).
- Timing: compare the new-frame lists of render and reference per shot. Differences only on low-change noise frames are fine; a real 1-frame offset is a miss.
- Lifted assets make SSIM partly self-comparison: say so.

## HELPERS

- Split by shot, and a busy shot by layer (photo, text, UI and cursor), never by time slices; all helpers start together after the lead's cut list and clock rules (8 Dec 2026). Layer helpers of one shot share its plate and clock: the photo helper writes the plate, the others read it. Each layer is its own file, `compositions/sN_<layer>.html`, mounted by `scene.index` in back-to-front order over the same frame range.
- `helper-brief.md` as the brief, each writes only `measure_sN.py`, `build_sN.py`, `check_sN.py`, `tracks/*_sN*`, `compositions/sN.html`, `tests/index_sN.html`.
- Their scenes often come back without a hold table: add `hold=` (clock rule per shot) before merging, and re-score frame n against n.
- A helper's report is a report, not proof: re-run its check on the merged render.

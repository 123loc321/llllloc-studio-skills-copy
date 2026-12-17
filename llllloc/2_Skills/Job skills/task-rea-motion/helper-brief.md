# Helper brief template (REA motion): copy one shot, frame by frame
Fill every <...> before sending. One helper per shot; paste the shot notes (what the lead saw, with frame numbers) under the brief.

Goal: copy the motion 100%, frame by frame: track every element, fit its easing, name every effect. His words for this job: <quote>.

## Paths (all under `<job>/_CLAUDE/`)
- Reference: `2_References/Files/<file>`, <W>x<H>, <fps>, <N> frames.
- Every reel frame as PNG: `2_References/_batches/<source>/Claude screenshots/all/f_0001.png` .. `f_<N>.png`. Put any sheet or crop you make in `2_References/_batches/<source>/Claude screenshots/` (kept, never deleted).
- Tools: `5_Tests/rea_motion/`. Python venv: `5_Tests/rea_motion/.venv/bin/python` (opencv, numpy, scipy, scikit-image, pillow). Run scripts from that folder.
  - `common.py`: `frame(n)`, `unique_frames()` (approximate: whole-frame diff misses small elements), `edge_x()` sub-pixel edges.
  - `fit.py`: `fit(t, v, v0=None, v1=None)` fits value = v0 + (v1-v0)*cubic-bezier((t-start)/frames). Returns start, frames, bezier [x1,y1,x2,y2], max_err, closest named curve. y1/y2 may leave 0..1 (overshoot). Self-test passes.
  - `tmatch.py`: `track(ref_frame, (x0,y0,x1,y1), frames, pad)` sub-pixel template tracking.
  - `photo_motion.py`: `ecc(ref_img, img, mask, init)` + `params(W)` for photo layers (scale/translation).
  - `compare.py`: `rframe(n, run)` reads a render frame, `holdmap(new_frames, first, last)`, `score(a, b, mask)` SSIM.
  - `sheet.py framesdir start end step cols out [x0 y0 x1 y1]`: labelled contact sheet.
  - Worked example of the full loop: the lead's proven shot: `measure_s<k>.py`, `build_s<k>.py`, `check_s<k>.py`. Read these three first and copy their pattern.
- HyperFrames project: `8_Samples/<name>/` (HyperFrames <version>). CLI: `node "$HOME/Library/Application Support/HyperFrames/runtimes/<cli-folder>/node_modules/hyperframes/bin/hyperframes.mjs" <cmd>`, run inside the project folder. Official skill text: `.../node_modules/hyperframes/dist/skills/hyperframes/SKILL.md` and `references/format.md`. Do not send telemetry (`events`, `feedback`).
- GSAP is vendored at `assets/gsap.min.js`. Inter variable font at `assets/fonts/InterVariable.woff2` (needs `@font-face` in your scene). Plates and mattes go in `assets/plates/sN_*.png` / `assets/sN_*.png`.

## Timing facts
- Render frame n = reference frame n = time (n-1)/fps. Render with `render --fps 30000/1001 --format png-sequence -o renders/<run> --quality delivery -c index_sN.html .`. PNGs are RGBA; `compare.rframe` composites over black.
- The shot's clock rule from the lead: <rule, e.g. new samples on offsets 0,2,3,6,8; offset 3 shows the sample of offset 4>. Fit every move on that clock (the source grid), not on display frames. Check it on your own clean move first and report if it does not hold.
- Each element's own sample list comes from its own track (change above its noise floor), never from the whole-frame diff.
- Your scene carries the hold table `[[display frame, clock frame], ...]`, so the render shows the reference's sample on every frame. Compare reel n with render n.
- Things that step (typing, scramble, pixel morph, colour swap) are keyed per sample.

## Your files (write only these, so sessions never collide)
- `5_Tests/rea_motion/measure_sN.py` -> `tracks/tracks_sN.json` (every raw sample per element + every fit).
- `5_Tests/rea_motion/build_sN.py` -> `8_Samples/<name>/compositions/sN.html` and `8_Samples/<name>/index_sN.html` (a root that mounts only your scene at data-start=(first-1)/fps, root duration N frames; the lead moves it to `tests/` before merging). Use `scene.py` (`scene(..., hold=...)`, with the shot's hold table); do NOT edit `scene.py`, `index.html` or another shot's files.
- `5_Tests/rea_motion/check_sN.py` -> `tracks/check_sN_<run>.csv` (per frame: each element's reel vs render position, error px, SSIM full and with text masked).
- Notes for the spec: `tracks/spec_sN.md` with rows `element | property | from | to | start frame | frames | bezier | fit error` and an EFFECTS list (effect, frames that prove it, how rebuilt), and a TIER per element: A continuous move fitted and checked to 1 px; B stepped thing keyed per sample; C not rebuilt (say why).

## Rules
- Do not call After Effects or any ae-mcp tool. Do not touch ~/Downloads.
- Never delete a file: move it into `_CLAUDE/_DELETE/<date>_<what>/`.
- Measure before you judge; every number from a tool. Fit start and duration jointly with the bezier; do not threshold the last moving frame.
- Flat graphics: colour-mask edges for sub-pixel boxes, not CSRT. Photo cards: ECC or template matching.
- Photos and textures you cannot recreate: extract plates from the reel itself (temporal median, or inverse-warp composite from frames where the area is uncovered) and name them as extracted. Text: real text in the closest font (Inter fitted size and letter-spacing) unless the font is clearly something else; name it.
- Pass mark: position within 1 px and timing within 0 frames on every move; then SSIM per frame. Report honestly what misses and why. Keep your contact sheets small: you have a context limit.
- Final report to the lead (under 600 words): files written, per element tier and result (max px error, timing), SSIM mean/min/worst frames for your shot, what is not done.

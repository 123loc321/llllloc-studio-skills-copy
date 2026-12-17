---
name: task-rea-motion
description: "REA motion: recreates a reference video 100% from scratch in HyperFrames, frame by frame. Tracks every element on every frame, finds the source frame rate, fits a cubic-bezier easing to each move, names every effect, rebuilds each shot from the numbers, then re-tracks the render and scores it against the reference (position within 1 px, timing within 0 frames, SSIM per frame). Delivers the HyperFrames project, a held MP4 that matches the reference frame for frame, a smooth master, a side-by-side MP4 and a motion spec of every curve. Use when he types its name or says REA motion, or when /llllloc:router picks it for: copy, recreate, clone or match this video or reel 100%, frame by frame, or measure the easing of every element. Not for reading a style to reuse (llllloc:references-motion), and not for a website (llllloc:references-code). Never calls After Effects, and never uses a cut-out image for text: text is a real font."
---

# llllloc:task-rea-motion (REA motion, 8 Dec 2026)

Copy a video exactly by measuring it, never by eye. Proved on the mhdlabss reel (7 Dec 2026): 480 frames, 6 shots, moves within 1 px, SSIM 0.960. The job folder of that proof: `~/Desktop/PERSONAL PROJECT/CODE/Apps/MOTION LIBRARY/_CLAUDE/` (spec `3_Design/MOTION-SPEC_reel.md`, tools `5_Tests/track_ease/`).

## TOP RULES

1. Numbers, not eyes. Every position, size, time and curve comes from a track or a fit, with its error. A guessed ease is wrong on frame one.
2. Find the source frame rate before any fit (method.md, CLOCK). The reference often animates at 15 fps inside 29.97, so samples land on uneven 1, 2 or 3 frame gaps. Fitting on display frames left 0.8 to 2.6 px errors; on the even source grid, 0.04 to 0.15 px.
3. Each element has its own sample list, from its own track. A whole-frame difference misses small elements and catches grain noise.
4. Text is real text (8 Dec 2026, his words: "pick any font on my computer or any opens source font and replace in"). Run `tools/font_match.py` on a clean crop of each line, pick the best installed or open-source font (Google Fonts), fit size and letter-spacing, and name the font in the spec. Never a cut-out matte of the text.
5. What cannot be redrawn is lifted from the reference and named: photos, footage, textures, logos. Say so in the reply, because SSIM then partly compares the reference with itself.
6. Split by shot and by layer, never by time slices, and start every helper at once (8 Dec 2026, his yes). The lead first does the shared part (cut list, clock rule per shot, folders); then one helper per shot, and a long or busy shot is split by layer (photo, text, UI and cursor), at most about 8 helpers. Why: a move cut by a time slice fits a wrong curve, each helper costs a full setup (about 330k tokens, 35-53 min on the reel), and the reel lost most time waiting for one proved shot before the helpers started.
7. Honest result. Every miss is named with its frames and its cause. "Not run" and "not proven" are finished answers.
8. Never call After Effects or ae-mcp (another session may own it). Never delete: move into `_CLAUDE/_DELETE/<date>_<what>/`. Every output stays in the job folder, never in `llllloc/`.

## THE FILES

| File | Read when |
|---|---|
| [method.md](method.md) | Before the first measure: clock, tracking by element type, fits, plates, grain, fonts, HyperFrames gotchas, the check |
| [helper-brief.md](helper-brief.md) | Before handing shots to helpers |
| [TESTS.md](TESTS.md) | When this skill changes: the trigger tests and pass marks |
| `tools/` | Copy into the job, then run. `python tools/<name>.py` with the job's venv. Each file says its use in its first lines |

Tools: `common.py` (frames, `edge_x`, `cadence`), `cuts.py` (frame differences -> `diffs.txt`), `sheet.py` (labelled contact sheet), `fit.py` (bezier fit, self-test), `tmatch.py` (sub-pixel template track), `photo_motion.py` (ECC scale and slide of a photo), `grain.py` (grain tests), `compare.py` (render frames, SSIM), `scene.py` (HyperFrames scene writer with hold table), `font_match.py` (font picker).

## SETUP (once per job)

1. Job folder: a code job, `llllloc:project-code` section 1 and 7. Reference file into `_CLAUDE/2_References/Files/`.
2. `ffprobe` the file: size, fps, frame count, codec. Extract every frame: `ffmpeg -i <file> -fps_mode passthrough <job>/_CLAUDE/2_References/_batches/<source>/Claude screenshots/all/f_%04d.png` (`-vsync 0` fails on ffmpeg 8).
3. Copy `tools/` to `<job>/_CLAUDE/5_Tests/rea_motion/`. Write `job.json` there: `{"frames": "<abs frames folder>", "renders": "<abs project>/renders", "project": "<abs HyperFrames project>", "width": W, "height": H, "fps_num": 30000, "fps_den": 1001, "n_frames": N}`.
4. Python: in that folder `python3 -I lockvenv.py .` builds `~/.venvs/task-rea-motion` once per Mac (exact versions with hashes in `requirements-lock.txt`: opencv-python-headless, numpy, scipy, scikit-image, pillow; later jobs skip it) and prints its python: run every tool with it. Never `pip install` into it by hand: a bump goes through the weekly tool check. `python3 -I selftest.py <scratch>` must print SELFTEST PASS.
5. HyperFrames: the CLI inside the desktop app, `node "$HOME/Library/Application Support/HyperFrames/runtimes/<cli-folder>/node_modules/hyperframes/bin/hyperframes.mjs"` (`ls` the runtimes folder for the current one). Vendor GSAP from its `dist/vendor/npm/gsap@*/` into `assets/`. Smoke test a blank comp at the reference size: `render --fps 30000/1001 --format png-sequence` must give N frames.

## THE RUN

Copy this checklist into the status list and tick it:

```
- [ ] 1 Cut list: every shot, every moving element, first and last moving frame
- [ ] 2 Clock found per shot (cadence + which offset shows which sample)
- [ ] 3 Split planned: one helper per shot, busy shots by layer, all started together
- [ ] 4 Every shot measured, fitted, built, rendered, re-tracked, scored
- [ ] 5 Merged render: every frame scored, timing lists compared
- [ ] 6 Spec written, files delivered, misses named
```

1. Cut list. `python cuts.py`, then `sheet.py` sheets of each shot (keep sheets small: context runs out). A big jump is a cut, but a jump can also be a zoom-through: look before calling it a cut.
2. Clock. Track one clean move per shot on every frame. `cadence()` on its sample frames. Fit it twice: on display frames and on an even grid. The lower error wins and becomes the shot's rule (method.md, CLOCK). Go back here if a later fit leaves more than 1 px on samples next to each other.
3. Split (TOP RULE 6). One helper per shot; a shot over about 60 frames or with more than 5 moving elements gets one helper per layer. Each gets `helper-brief.md` with the shot's clock rule and its own files (one owner per file). Start them all in one tool block. A one-shot video: do it yourself.
4. Each part runs the loop: measure per element type (method.md, TRACK), fit (method.md, FIT), build with `scene.py` and a hold table, render PNG frames, re-track and score (method.md, CHECK). A move over 1 px: find why (measurement bias, wrong clock, wrong pivot). If the check fails, return to step 2 or refit, then check again. While helpers run, the lead builds the merge and the scoring.
5. Merge. `scene.index(table)` writes `index.html`. Move helper test roots (`index_sN.html`) into `tests/` or lint fails with two roots. Lint: 0 errors. Render, then score every frame and compare the new-frame lists of render and reference per shot (position: this check; the verdict: `llllloc:judge-motion` `--ref`).
6. Deliver (OUTPUT).

## TIERS (every element gets one in the spec)

- A: continuous move, fitted, checked within 1 px on every frame.
- B: stepped thing (typing, scramble, pixel morph, colour swap), keyed per sample at its exact frame.
- C: not rebuilt, with the reason (random grain, a frame never readable).

## OUTPUT

In the job folder, never in `llllloc/`:
- HyperFrames project `8_Samples/<name>/` with `index.html`, `compositions/sN.html`, `assets/`.
- `renders/<Name>_V<n>.mp4` (held: matches the reference frame for frame), `<Name>_V<n>_smooth.mp4` (`<html data-smooth="1">`, moves every frame, the library master), `<Name>_V<n>_vs_ref.mp4` (side by side, encoded from the two PNG sequences so the frame count stays N). Older runs into `renders/Old/`; say their size.
- `_CLAUDE/3_Design/MOTION-SPEC_<name>.md`: spec, method, clock rule, cut list, effects (effect, frames that prove it, how rebuilt), per-shot table `element | property | from | to | start frame | frames | bezier | fit error`, tier, check result, fonts used, lifted assets.
- `_CLAUDE/STATE-<name>.md` progress lines; tracks and checks in `5_Tests/rea_motion/tracks/`.

Reply (core rule 7): bold first line with the result, then per shot SSIM and worst px, the misses, what was lifted, the font picks, the file cards (`llllloc:task-sending-files`).

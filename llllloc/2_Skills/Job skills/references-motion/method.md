# references-motion: the read method

How each part of a motion reference is measured, with the reason and the trap. Built 10 Dec 2026 from the REA motion proof (mhdlabss reel, 7 Dec 2026), four research rounds of the same day (sources at the end) and the tool self-test.

## Contents
- THE READ ORDER
- CLOCK
- DISCOVER AND TEXT
- TRACK
- CHANNELS
- CURVES
- COLOUR AND LIGHT
- STAGGER AND CHOREOGRAPHY
- TEXTURE AND EFFECTS
- THE SYSTEM
- MIND AND REFIT
- CHECK
- SOURCE GRADE
- ESCAPE HATCHES
- SOURCES

## THE READ ORDER

The fields a motion-system read fills, in this order (merged from Material 3, IBM Carbon, Atlassian, Fluent and the UX in Motion principles):
1. Source facts: fps, length, size, codec, grade (SKIM or FULL).
2. Clock: on ones, twos, threes or mixed; holds in frames and ms.
3. Inventory: each element, its type, its role (lead, support, ambient), the properties that change.
4. Per move: start and end frame, duration in frames and ms (the FITTED duration: slow tails move under a pixel per frame and read short by eye).
5. Spacing and easing: the curve, its family (decelerate = enter, accelerate = exit, standard = stays on screen), the nearest system curve.
6. Overshoot and settle: peak past the target in percent, bounce count, frames to settle, spring damping ratio.
7. Enter against exit: the exit to enter duration ratio (systems keep exits shorter).
8. Stagger: unit (letter, word, line, item), gap in ms, order (index, reading, centre out, random), whether the gaps tighten.
9. Choreography: who leads, follow delays, overlap ratio, together or in sequence.
10. Principles seen: anticipation, follow-through, overlap, arcs, secondary action, masking, parenting, parallax, value change.
11. Colour, light, texture and effects: what changes, when, through which space, with which curve.
12. Rhythm: hits on a beat grid (frames per beat = fps x 60 / BPM), holds.
13. Character: productive (subtle, task) or expressive (big moments), mapped to a duration scale.
14. Spec out: per property from, to, duration, delay, curve, tier.

## CLOCK

- `clock.py` reads the whole frame, then `--box` per element. The whole-frame read is fooled by grain and misses small elements.
- A gap pattern of 1, 2 and 3 frames with a mean near 2 in a 29.97 file is 15 fps samples with rounding (REA). Fit with `curves.py --grid`: it tries 11 phases and 3 rules (floor, round, ceil) and keeps the lowest error. The REA reel showed both rules: offset 9 showed the sample of offset 8, offset 3 the sample of offset 4.
- A real scene mixes holds, ones, twos and threes. Read the clock per element, not once per film.
- A screen recording (QuickTime, iOS) can be variable rate: duplicated or dropped frames are the recorder, not the design.
- A 30 fps source in a 60 fps file shows pairs of identical frames. Name the source rate, not the file rate.

## DISCOVER AND TEXT

- `discover.py`: change masks, cleaned, split into blobs, chained across frames. It finds candidates, the eye names them from the crop sheet.
- Two same-colour shapes that move together merge into one blob (the same limit as the Zhang 2023 motion vectorization method). Split them by eye or by `--box`.
- `text.py`: Apple Vision OCR per frame, words matched by their text. A typed word shows a growing box width: that width per frame is the reveal curve. Word boxes are split from the line box by letter count: approximate, mark `~`.
- Per-letter stagger: `text.py` on a crop with `--box`, or `measure.py template` on each letter.

## TRACK

| Element | Tool | Note |
|---|---|---|
| Flat shape, card, bar, panel | `measure.py edges` / `cols` | sub-pixel colour edges; symmetric edges show a zoom about the centre |
| Photo, footage, textured card | `measure.py ecc` | scale, rotation, translation; `--ignore` the text or UI over it; chains outward from the reference frame |
| Icon, cursor, logo, one letter | `measure.py template` | sub-pixel peak; a tip, not a box centre, for a cursor |
| The same, growing or shrinking | `measure.py scaled` | size per frame too; `--seed` a second pose across a big jump |
| Fade, colour swap, light | `measure.py mean` or `element.py` | luma and RGB of the area; colour through `colour.py` |
| Word or line of text | `text.py` | per word box per frame |

- An element that grows or shrinks while it moves (a cursor that scales 4x, a logo zoom): `measure.py scaled`. It matches at many sizes near a motion guess. A jump bigger than any guess (most of an expo-out move in one sample) needs a second known pose: `--seed F X Y S`. Reel test 12 Dec 2026: the cursor tip within 2.2 px of the proven spec at half size, within 0.7 px once full size. `x, y` is the box corner: add the tip's offset times the scale.
- A track score under 0.8 on a frame means the tracker lost the element there: fix the track before any fit.
- Two elements that look like one group: track them apart and compare. They may share only part of a transform.
- ECC bias: text changing near the reference frame pulls the result about 1 px. A miss that moves with the reference frame is the tracker.
- The first 1 or 2 frames of a shot can carry the last shot's transition. Look before tracking.

## CHANNELS

`element.py` reads, per frame, on the element's own pixels (and a ring around it for effects):
- Colour: L, a, b, chroma, hue, the dominant hex. Light: the brightest 5 percent of L, contrast (L spread).
- Texture: high-pass energy. Sharpness: Laplacian variance.
- Opacity: coverage against a plate frame (`--plate`, a frame without the element).
- Effects: glow (light spill in the ring), blur_px (10 to 90 percent width of the strongest edge, 1 = sharp), smear and smear_deg (motion blur strength and its angle from the gradient structure tensor), ca_px (red against blue shift).
- Each channel has its own noise floor. A change over the floor for 2 or more samples is an event: start, frames, ms, from, to, curve.
- A light change moves mostly L with a steady hue. A colour change turns the hue. A uniform gain in linear light is exposure.

## CURVES

- `curves.py` fits three models on the element's own samples and keeps the best by AIC: linear, cubic-bezier (the REA `fit.py`: start, frames and both handles solved together) and a damped spring (omega, damping ratio). A spring wins only when it is clearly better.
- Never threshold the last moving frame: it cuts the ease-out tail.
- Two stacked moves (a slow push plus a pop) fit as two moves. A fit error over 8 percent of the travel means more than one phase.
- Fewer than 4 samples in a move: the curve is not identified. Key the samples, tier B, say so.
- Pivot of a zoom: `c = t / (1 - s)` over samples with |1 - s| > 0.02 (REA).
- Midpoint test for a quick read: share of the travel done at half the duration. About 97 percent = expo out, about 50 percent = ease in-out.
- Report the closest named curve and the nearest system curve (`system.py`), but keep the fitted numbers.

## COLOUR AND LIGHT

- `colour.py`: the space first, then the easing. It predicts the middle frames in sRGB, linear sRGB, OKLab, HSL short and HSL long hue and keeps the lowest Delta E. CSS mixes in OKLab by default; After Effects mixes in sRGB. A wrong space bends the curve.
- Then the progress (OKLab distance from the start over the total) is fitted like a move.
- Light ramps and flicker: `texture.py light` writes the luma curve; fit a ramp with `curves.py tracks/light.json --key luma`.
- Glow radius: the ring readout per frame in `element.py`. Its growth over time is the glow animation.

## STAGGER AND CHOREOGRAPHY

- `stagger.py` on the element files of one group: order, delay per step (frames, ms), pattern (even, accelerating, decelerating, random), overlap ratio, spatial order (left to right, top to bottom, centre out) and, with `--bpm`, the offset from the beat.
- Write the rule the way a designer types it: GSAP `each` or `amount`, `from` (start, center, edges, random, a grid point), an ease on the start times; After Effects text animator Based On (characters, words, lines), Offset, Shape, Randomize Order.
- A per-letter stagger with a short hold at the top of each letter is usually one keyed move read with a time offset per index (After Effects Expression Selector, `valueAtTime(time + offset * textIndex)`).
- Norms to judge against: 30 to 80 ms per item on a 300 ms base; over 150 ms per item reads sluggish (old skill, 17 Oct 2026).
- Enter and exit are not mirror images. Read them apart.

## TEXTURE AND EFFECTS

| Read | Command | Rule |
|---|---|---|
| Grain amount, size, static or fresh | `texture.py grain --frames ...` | neighbour residual corr near 1 = static texture (extract as an overlay), under 0.2 = fresh every frame (match size and amount only) |
| Exposure ramp, flicker | `texture.py light` | high-frequency luma std is flicker |
| Frame blending, ghosting | `texture.py ghost --frames ...` | a frame that is a mix of its neighbours = frame blending or pixel motion |
| Overlay blend mode | `texture.py overlay --before --after --box` | normal, add, screen or multiply by the lowest residual in linear light (own method) |
| Halftone, dither, scanlines, posterize | `texture.py screen --frame` | FFT peak over 50x the mean = a real screen; under 32 levels = posterized |
| Vignette | `texture.py vignette --frames ...` | corner over centre under 0.85 on even content |
| Shutter angle | `texture.py shutter --track --row` | blur length over move per frame; 180 = film look. On twos, divide by the source clock step |

Compression removes fine grain and adds blocks on a pin: a SKIM source reports "no measurable grain" honestly.

## THE SYSTEM

`system.py` gathers every fitted move:
- Duration scale: durations grouped into steps, each in ms with its count. Compare with Material 3 (50 to 1000 ms in 16 tokens) and IBM Carbon (70, 110, 150, 240, 400, 700 ms).
- Families: decelerate, accelerate, standard, linear, overshoot, anticipation, spring.
- Nearest system curve for each bezier: Material standard (0.2, 0, 0, 1), emphasized decelerate (0.05, 0.7, 0.1, 1), Carbon productive (0.2, 0, 0.38, 0.9), expressive (0.4, 0.14, 0.3, 1), and the named curves of `fit.py`. A max difference under 0.03 is the same curve.
- Exit to enter ratio.
Then write the system in plain rules: "every entrance 400 ms expo-out, exits 60 percent of that, word stagger 50 ms left to right, all on twos, fresh grain at 3 levels".

## MIND AND REFIT

The motion designer's rules (`mind.py`) and their use on a new target (`refit.py`). Built 14 Dec 2026 on the edit skill's model (`profile.py` + `fit.py`); named `mind` and `refit` because `fit.py` is the REA curve fitter every tool imports.
- Inputs merge: a work folder (`tracks/curves.json`, `tracks/element_*.json`, `job.json`), the skill's own spec tables (`--spec`, rows with start, frames and a bezier or linear), or a moves list. `roles.json` sets role, group, kind or box per element when the guess is wrong.
- Role: stated, else the name (entry, exit), else the values (opacity up, scale or offset settling to rest = enter), else the place (within 6 f of the element's first move = enter, ends within 3 f of the cut = exit). Never the curve: that makes "entrances decelerate" circular.
- Family: from the sampled curve on 101 points (overshoot over 1.01, anticipation under -0.01, linear within 0.06, else progress at half time: 0.7 or more decelerate, 0.3 or less accelerate, between standard). Handles alone mislead: `[0.61, 1.213, 0.167, 0.897]` sits near material-std.
- Tests: family against role, Fisher exact, plus a majority (5 random curves gave one false p 0.035 at 2 of 5); exits shorter, Mann-Whitney; travel against duration, Spearman on travel as a share of the frame (research: IBM ms = a + b px, about travel^0.3; fit on the reference, never assumed); stagger evenness, Monte Carlo against random starts (4 elements or more); spatial order, permutation test pooled across groups (3 elements alone cannot pass: best p 1/6); channel lead, sign test; exits on the cut, binomial against each move's own chance, leaving out the exits that were labelled by the cut (a label cannot prove itself). Every `rule` also needs a majority of its cases (`status()`): 5 of 14 at p 0.036 is not a rule. A group is one shot, one role, one property, starts chained within 1.5 move lengths; a gap under 0.5 f is "together", not a stagger.
- Policy (research 14 Dec 2026: After Effects Responsive Design Time protected regions, PAG stretch modes): `hold` keeps move speed and stretches holds, the default; `scale` stretches all. Exits on the cut keep their tail. A cascade over 2x its reference span is compressed to 2x (norms: 30 to 80 ms per item, gap 0.17 to 0.30 of the move; over 150 ms per item reads slow).
- Self-checks: copy error at the same target (0 f, rounding 0.001 f), and RULES ONLY: how many reference moves the house curve and median duration of their role explain. The reel: 22 percent of curves within 0.1, 31 percent of durations within 3 f: its designer tunes each move, so copy beats rules there; a designed system scores 88 and 81 percent.
- Known limit: no correction for running many tests on one clip: about 1 random clip in 8 shows one false rule (outside check, 40 random seeds). A lone rule with p near 0.05 is a lean, not a law.
- Known limit: `curves.py` on a whole track with a long hold before the move can land on a wrong anticipation curve (drawn test, 14 Dec 2026, 0.93 px error looks fine). Fit each move in its window (`--from`, `--to` a few frames around it).
- `mindtest.py`: a designed system (rules found, noise left as material, n=2 not testable, refits at same, 2x hold, 2x scale and a 9-card portrait column), a shuffled copy that must find no easing rule, and a drawn clip read through setup, measure and curves (gap 4.00 f, left to right, house move 0.13 px off the truth).

## CHECK

- Every lead move: `proof.py` (fit line on every reference frame, plus the samples chart). The residual per frame is printed.
- Every lead move: a second measure (another reference frame, the other edge, another tracker). Agreement within the fit error.
- The clock: per-sample steps even on the chosen grid (REA: +2.00 px per sample whether the gap was 1, 2 or 3 frames).
- The tools: `selftest.py` (known answers: a bezier on twos, a spring, an OKLab colour swap, a 180 degree shutter, a 2 px chromatic aberration, fresh grain; clean and Pinterest quality).
- Real ground truth: the MOTION LIBRARY job's `_CLAUDE/3_Design/MOTION-SPEC_reel.md` (`~/Desktop/PERSONAL PROJECT/CODE/Apps/MOTION LIBRARY/`). Shot 1 panels: start 12.000, 10.018 frames, cubic-bezier(0.05, 1.091, 0.336, 0.994), on twos. A tool change is good when a fresh read lands on these numbers.

## SOURCE GRADE

- FULL: his files, Atlas originals, a client file, a 1080p or larger download. Sub-pixel fits hold.
- SKIM: Pinterest (736 px wide at most, re-encoded), a social re-upload, a screen recording. Timing and families hold, sub-pixel numbers do not. Report each fit's error.
- A pin stream that fails the decode check (frame count against duration) is dropped.

## ESCAPE HATCHES (not installed by default)

- Masks through a video when edges and templates fail (soft shapes, overlapping layers): SAM 2.1 video predictor, Apache-2.0, tiny or small model. Its Mac (MPS) support is an unmerged PR in Dec 2026: run with `PYTORCH_ENABLE_MPS_FALLBACK=1` and float32, test on one shot first. EfficientTAM and EdgeTAM are lighter Apache-2.0 options.
- Point tracks on organic motion: tapnet (TAPIR, BootsTAPIR, TAPNext), Apache-2.0. CoTracker3 is non-commercial (CC BY-NC 4.0): allowed (`llllloc:task-research` TOOL HUNT).
- Text-prompted discovery ("the card", "the logo"): Florence-2 (MIT) through transformers. SAM 3 has a custom licence and needs CUDA: only through a Mac port; its licence is allowed (`llllloc:task-research` TOOL HUNT, 14 Dec 2026).
- No open tool turns a rendered motion video into keyframes and easing (Dec 2026). OmniLottie (CVPR 2026) generates a look-alike Lottie, not measured keys: an idea source only.

## SOURCES

- REA motion proof: `llllloc:task-rea-motion` method.md, MOTION LIBRARY job spec (7 Dec 2026).
- Material 3 motion tokens: github.com/material-components/material-components-android docs/theming/Motion.md
- IBM Carbon motion: carbondesignsystem.com/elements/motion/overview
- Atlassian motion: atlassian.design/foundations/motion · Fluent 2 motion: fluent2.microsoft.design/motion
- GSAP staggers and SplitText: gsap.com/resources/getting-started/Staggers, gsap.com/docs/v3/Plugins/SplitText
- Motion vectorization, Zhang et al. 2023: arxiv.org/abs/2309.14642
- Shutter angle from flow and blur, Korcak and Matas 2023: arxiv.org/abs/2303.10247
- AV1 film grain model: norkin.org/research/film_grain · CSS colour interpolation: developer.mozilla.org/en-US/docs/Web/CSS/color-interpolation-method
- SAM 2: github.com/facebookresearch/sam2 (MPS PR 792) · tapnet: github.com/google-deepmind/tapnet · CoTracker3 licence: huggingface.co/facebook/cotracker3
- Community: r/AfterEffects 1ruwld0 (per-letter Expression Selector), i0s2xe (graph editor reading), 11secondclub forum d/34300 (frame-rate traps), lostmarble.net t=34859 (ones, twos and holds mixed)

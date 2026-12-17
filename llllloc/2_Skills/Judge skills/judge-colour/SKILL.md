---
name: judge-colour
description: "The colour judge of llllloc: checks a grade, a look, a colour match or a LUT result before he sees it, the way a senior colourist and a retoucher would. Measured checks (crushed blacks, clipped whites, broadcast range, the colourist judge of references-color-grading with its 13 checks and open look), his checklist, then an eye pass side by side with the source and the reference. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on a grade, colour correct, colour match, look or LUT job, before he sees the result."
---

# llllloc:judge-colour (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the graded output, its source (before), the reference, and the delivery (web or broadcast).

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-colour/tools/colour_check.py" check <graded> --before <source> --ref <reference> [--spec range=legal neutral=keep grain=yes] --json <work folder>/Judge/R<n>_colour.json
```
- CL-01 crushed blacks, CL-02 clipped whites (against the source when given), CL-03 broadcast range on a legal delivery (EBU R103, `--spec range=legal`).
- CL-04 neutral cast, on a still with `--before` and `neutral=keep` (set it unless the brief asks for a tinted look): the source's whites and greys must stay neutral. CL-05 skin noise, on a still with `--before`: fine noise on smooth skin against the source, the brightness change taken out; `grain=yes` turns it off for a grain look he asked for. The source must be the same timeline with the grade off and the same sharpening, or detail reads wrong.
- CL-10 on a still with source and reference: the colourist judge `references-color-grading/tools/judge.py` (skin dull, oversaturated, hue, clipped, flattened, harsh, blotchy; background fake, halo, crush, clip, contrast, cast) plus its OPEN LOOK (own regions, outliers, new hard edges). Its method and bars: `references-color-grading/method.md` JUDGE and OPEN LOOK. It stays in that skill because `grade_only.py` grades, judges and backs off in one loop.
- A video grade: export one frame per shot (the hero shots at least) with its source frame, and run CL-10 per frame. The shot table and drift come from `references-color-grading` `shots.py`; a shot that drifts off the scene look is an OPEN LOOK finding.

- Pixel checks (CL-04, CL-05, CL-10) run in the colour venv `~/.venvs/references-color-grading`, built by references-color-grading `setup_read.py` (numpy, opencv-python; on a Mac without it: `pip install numpy opencv-python` into that venv). Missing: UNKNOWN.

## 2. OPEN LOOK (colour)
CL-10 runs it on stills. On video, do the same by hand per shot: the parts are the shots, and inside each the skin, the subject, the background. Name any shot or part that moved apart from the rest of the grade, colour drained or pushed, a new cast, detail lost to black or white, new edges (mask lines, halos, banding).

## 3. EYE PASS
Open source and result side by side at full size. With no checklist, write every mistake a top colourist would name: skin first, then the light, then the whole. Matching the reference is the maker's check (`llllloc:references-color-grading`), not this pass.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| skin dull, oversaturated, hue, flattened | skin pass in `grade_only.py` (saturation, hue, contrast on skin) or the `llllloc:task-colorist` skin step |
| background fake, halo, pulled down on its own | shorter ambient pull, wider feather |
| crushed, clipped | black point lift, white roll-off |
| shot drift | shot match in `llllloc:task-colorist` |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/colour.md`: his approved white-backdrop portrait passes, the neon, purple and old bridge versions he rejected fail (14 Dec 2026). Mined 14 Dec: a studio fashion grade, his white-balance and skin-noise rejections fail CL-04 and CL-05, the final grade passes on three of four frames (the full-body wide fails CL-10, an open miss in the colourist judge). Run `golden.py colour` after any change here or to `judge.py`.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

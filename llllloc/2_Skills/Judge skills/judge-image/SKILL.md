---
name: judge-image
description: "The image judge of llllloc: checks an AI picture or clip (Magnific, ComfyUI, RunningHub), an upscale, a cutout, a keyed clip or a 3D render before he sees it, the way a senior retoucher and a VFX supervisor would. Measured checks with image_check.py against the input (frame size, alpha and halo on a cutout, redrawn share, blur, blocks, drift of the whole picture and of each face or logo box, face count, picture quality, frame count and frozen holds on a clip, a retopology report), then his checklist, an open look per region and an eye pass on a crop sheet beside the input. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on an image, AI clip, upscale, bg remove, video key or 3D render job, before he sees the result."
---

# llllloc:judge-image (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the output, the input it was made from (source picture, clip, packshot, character sheet), the prompt and the lock list, his last approved take.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-image/tools/image_check.py" check <output or folder> --ref <input or folder> [--spec mode=upscale|cutout|key|same size=WxH long=3840] [--box x,y,w,h,name ...] [--sheet crops.jpg] [--report report.json] --json <work folder>/Judge/R<n>_image.json
```
`--ref` is the same picture before the step (upscale, cutout, key, same). A new generation has no `--ref`: its sheet and packshot go to the eye pass. A folder is judged file by file, matched to the input whose name starts its name. Each check runs only when its input is given.
- IM-01 frame size: an upscale hits the long side (3840) with the same aspect, a cutout or a key keeps the input's exact frame.
- IM-02 alpha present and not fully opaque. IM-03 halo: a light or dark rim at the cut edge, at native size. IM-08 redrawn share of the solid part: over 0.05 the model drew it, so it is UNKNOWN and the eye says where and if it is right.
- IM-05 blur and IM-06 blocks (ffmpeg blurdetect and blockdetect), against the input or alone.
- IM-07 drift: the output shrunk to 512 px against the input. Under 30 dB the picture itself changed (eyes, teeth, emblem, colour).
- IM-09 drift per `--box` (each face, logo, label, in input pixels), and `--sheet` writes the input and output crops side by side.
- IM-10 face count against the input (Apple Vision). IM-11 quality, pyiqa topiq_nr in `~/.venvs/judge` (licence PolyForm Noncommercial, allowed by his word on 14 Dec 2026). The venv is the hub's: `~/.venvs/judge/bin/pip install pyiqa torch torchvision pillow`, locked by `judge/tools/requirements-lock.txt`. Missing tool: UNKNOWN.
- IM-12 a clip keeps the input's frame count, rate and size. IM-13 frozen holds of 0.8 s or more (`hold=`).
- IM-14 a retopology `report.json`: quads 100 percent, 0 open edges, surface distance under 1.5 percent.

## 2. OPEN LOOK (image)
No fixed list. Cut the picture into its own regions: each face, each hand, each logo or text, each product, the subject's edge, the ground, the light. In a clip, the parts are the start, the middle, the end and every move. For each region, compare it with the same region of the input, the sheet or the packshot, and with the rest of the frame: shape, size, count, colour, texture, sharpness, light direction. Name whatever stands out in plain words, with where and how much: a head too big for the body, a box too big for the kart, a light from the wrong side, a strap that melts, a sixth finger, a texture that smears, a part the brief did not ask for.

## 3. EYE PASS
Open the output at full size beside the input and the sheet, then the crop sheet of every face, hand, tooth, logo and text. With no checklist, write every fault a top retoucher would name. Text gibberish, hands, teeth and logos are eye checks: read every letter against the prompt or the packshot. A clip: the first, middle and last frame, every frame around a move, and a keyed clip's 12 frames on green (a jump at an LTX part join means a part failed, a `soft_share` near 0 means a hard cut edge). Against his last approved take: nothing he liked is lost. Delivered raw: a fault is reported with its frame, never trimmed or blurred away (his rule).

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| face, outfit, logo drift from the sheet or packshot | `llllloc:task-prompt` plates: sheet, face crop and packshots wired again |
| wrong text or logo after an upscale | `llllloc:task-upscale` step 4b, `fix_area.py` |
| repaint changed the picture (IM-07) | `llllloc:task-upscale` WHEN THIS METHOD IS WRONG, the faithful 2x |
| cutout size, halo, redrawn part | `llllloc:task-bg-remove` step 2 words, or a rerun |
| key holes, background left, frames lost | `llllloc:task-video-key` step 3, the other mode |
| anatomy, scale, light side, extra things | `llllloc:task-prompt`, a fresh prompt (reject and re-prompt, never patch) |
| mesh holes, triangles, melted thin parts | `llllloc:task-retopology` step 3, a higher target |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/image.md`: his 15 percent upscale passes and the 33 percent run fails IM-07, the half-size cutout fails IM-01, the full-size cutouts and his chosen clips pass (14 Dec 2026). The broken label, the frozen face and the slow scooter pass the measure and stay with the eye pass. Run `golden.py image` after any change here or to `image_check.py`.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

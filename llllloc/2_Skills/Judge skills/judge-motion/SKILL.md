---
name: judge-motion
description: "The motion judge of llllloc: checks motion graphics, animation, titles and kinetic type before he sees them, the way a senior motion designer and a finishing editor would, from any tool (After Effects, Cavalry, MOTION, Blender, HyperFrames, REA motion). Measured checks on the render (frame rate, stutter and judder, flashing, black or empty and frozen stretches, length, size, read holds, and against a reference SSIM and frame timing), his checklist, an open look shot by shot, then an eye pass beside the design frames or the reference. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on an animation, a title, a motion round, a REA motion copy or a motion render, before he sees the result."
---

# llllloc:judge-motion (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the render (MP4 or MOV, never a project file), the design frames (Figma or stills), his last approved render (an REA motion copy: its reference), the VO, the job spec (fps, size, length), and the maker's `sync.py` and full-frame sweep output.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-motion/tools/motion_check.py" check <render> [--ref <reference or last approved render>] --spec fps=<fps> size=<WxH> dur=<s> [text=yes] [living=yes] --json <work folder>/Judge/R<n>_motion.json
```
- MO-01 frame rate: constant, and the job's fps.
- MO-02 stutter: one repeated frame inside a smooth move at the same speed on both sides, the mark of a dropped frame or a rate conform (judder). Animation on twos or threes passes; so does a repeat inside a slow soft move (edges changing under 60 levels a frame, his delivered photo push) and a move that stops, holds a frame, then hands over to a new element. With `--ref` MO-11 judges timing instead.
- MO-03 flashing: more than 3 flashes in any second over a quarter of the screen (WCAG 2.3.1, ITU-R BT.1702). The ffmpeg photosensitivity count is printed beside it.
- MO-04 black or empty dark frame: over 2 s inside or at the end (`black=` changes it). He passed a 1.4 s empty beat and called 3.4 s "too long".
- MO-05 frozen picture: over 12 s inside or 5 s at the end (his approved act held a still logo 10.6 s). On his own films with `living=yes` (task-motion LIVING GRADIENTS): over 2 s inside.
- MO-06 length within 1 frame of `dur=`. MO-07 frame size.
- MO-08 read holds, with `text=yes` on any piece with words, cards or numbers: lists every shot whose longest still hold is under 1.2 s (task-motion PACING). A map for the eye pass, not a verdict: his approved style keeps a slow dolly and texture moving under every card. A FAIL only when the brief sets `hold=`. "Too fast to read", his most repeated motion note, has no measured catch yet: on his films the background never stops, so MO-08 often sees one long shot. The eye pass times every scene and card at speed (tested 14 Dec on his rushed round and its approved fix: mean-change and max-change holds both failed to separate them without failing a delivered act).
- MO-10 with `--ref`: luma SSIM per frame (ffmpeg), mean 0.93 or more (his approved REA reel copy reads 0.940). The frames under 0.90 go to the eye pass. MO-11: same frame count, no clear new-frame mismatch (REA motion: 0 frames).
- REA motion's `compare.py` needs its job's `job.json`, so it cannot run here. The judge measures again with ffmpeg: an independent number beside the maker's.

## 2. OPEN LOOK (motion)
No fixed list. The parts are the shots (cut at every hard cut and transition), and inside each shot its elements: text, cards, shapes, footage, background, light. For each shot write: how long it holds still, how it enters and leaves, the transition into it, the speed of its biggest move. Then name what stands out against the other shots: one transition type on most cuts, a shot much faster or shorter than its neighbours, text that overlaps the next text, an element that pops, clips at the frame edge or sits off its design place, a gradient that stops moving, a move that eases unlike the rest. Grab frames at every cut, 3 before to 19 after (the After Effects sweep window), as one contact sheet with times on top, and look at it.

## 3. EYE PASS
1. Design: the render beside the Figma frame or design still at 100% and 400%, at every cut, card, line join and line end. Glow, stroke and colour within 15 levels. Every element box within 2 px of Figma `get_metadata`. Edges crisp, no banding, no glow ending in a hard edge.
2. Motion: play it at speed as a top motion designer. Easing, spacing, overlap, choreography, read time, transitions, the hero moment.
3. Against his last approved version: nothing he liked is lost. There, look first at the frames MO-10 lists and at each of his notes' frames.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| fps, size, length, stutter | render settings in the tool skill (`llllloc:tool-after-effects`, `llllloc:tool-cavalry` new fps, `llllloc:tool-motion-app`) |
| black or empty stretch, frozen end | layer out points and comp length, the full-frame sweep (`llllloc:tool-after-effects` CHECKING THE PICTURE) |
| flashing | the transition or strobe: under 3 per second or under a quarter of the frame |
| too fast to read, rushed | `llllloc:task-motion` PACING, and VO gaps (`pace.py`) |
| text off the voice | `llllloc:task-motion` SYNC, `sync.py` |
| off the design | `llllloc:task-motion` FIGMA SIDE BY SIDE, sizes from `get_metadata` |
| off the reference | `llllloc:task-rea-motion` step 2 clock or step 4 refit |
| one transition everywhere | `llllloc:task-motion` CRAFT: vary the transitions by shot |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/motion.md`: his approved act passes, its first round with a 3.4 s empty frame fails MO-04, his approved REA reel copy passes against its reference. Mined 14 Dec: a client explainer and an achievement film, rushed, slow-slide and long-hold rounds he rejected (eye rows) beside the rounds he sent. Run `golden.py motion` after any change here.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

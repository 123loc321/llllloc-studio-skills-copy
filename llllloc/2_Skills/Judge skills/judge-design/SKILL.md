---
name: judge-design
description: "The design judge of llllloc: checks a layout, slides, a deck, a poster, a key visual, a UI screen or a Figma or FigJam board before he sees it, the way a senior art director and a design QA lead would. Measured checks call the design tools where they live (design_lint, impeccable detect) plus design_check.py for an exported frame (size, safe margins, text contrast in given boxes, the squint test, accent spread, saturation against the reference), then his checklist, an open look per element and an eye pass that hunts mistakes. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on any design round, deck, board or UI job, before he sees the result."
---

# llllloc:judge-design (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: every frame exported at final size, the layer tree when the app gives one, the job's `DesignSystem_<Name>_V<N>.md`, his words for this round, his last approved version.

## 1. MEASURED
`T` = `$HOME/Desktop/Claude/llllloc/2_Skills`.
```
python3 -I "$T/Judge skills/judge-design/tools/design_check.py" check <frame or folder> [--layout tree.json|file.figcraft] [--html page.html] [--ref <reference>] [--box x,y,w,h[,large]] --spec size=1920x1080 margin=5% accent=#RRGGBB --json <work folder>/Judge/R<n>_design.json
```
- DS-01 frame size or ratio. DS-02 safe margin (`bleed=left` for a planned bleed). DS-03 text contrast read from the pixels in each text box, so text over a picture counts (4.5:1, 3:1 large); on a long line the weakest stretch decides, so give one box per line. DS-04 squint: the frame blurred to 64 px keeps light and dark masses, and the line names where the eye lands. DS-05 accent spread (his rule, CHECKLIST DJ-03). DS-06 saturation against the reference.
- DS-10 runs `task-design/scripts/design_lint.py` on the layer tree: DRIFT, OUT_OF_FRAME, TEXT_SMALL, CONTRAST, TEXT_OVERLAP. Each ERROR is a FAIL, WARNs stay out. Readers per app: `task-design/references/design-lint.md`.
- DS-12 runs `impeccable detect` on HTML. Any finding is a FAIL, unless the maker names it as decided (deslop rule). Its `critique` command belongs to the eye pass.

## 2. OPEN LOOK (design)
No fixed list. Cut each frame into its own parts: the title, each text block, each picture, each card or component, the ground, the margins. Across frames, the parts that share a role (every slide title, every card). For each part, measure against its siblings and the reference: size, weight, gap, edge, colour, contrast. Name whatever stands apart in plain words, with the frame and the part: one title 4 px lower, one card with a different radius, one colour that appears once, a gap that breaks the rhythm, a part that copies the reference too closely or drifts far from it. The squint line of DS-04 says where the eye lands. Say if that is the primary of RULE 0 point 3.

## 3. EYE PASS
Open every frame at full size, then all of them as one contact sheet, then once at phone width. With no checklist, write every fault a top art director would name: hierarchy first, then type, spacing, colour, finish, then whether it is the default look of its kind. Then:
- Against his last approved version: nothing he liked is lost. Matching the reference is the maker's check (`llllloc:references-design`).
- A FAULT named by 2 of the 4 helpers is a FAIL. A STYLE note goes to him as one line, never fixed on its own.
- A piece with words: the fresh reader ([references/fresh-eyes.md](references/fresh-eyes.md)) is part of this pass.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| DRIFT, a fix on one frame only | `llllloc:task-design` RULE 16, fix the system, all frames |
| cut, small or low-contrast text, margin | the component or style, then DS-02, DS-03, DS-10 again |
| weak hierarchy, flat at squint | RULE 0 points 3 and 5, the type contrast |
| accent spread, too saturated | the colour roles of the DesignSystem file, RULE 0 point 6 |
| an AI tell | `task-design/references/deslop-and-trim.md` |
| board not in rows, versions lost | `llllloc:tool-figma` or `llllloc:tool-figjam` board rules |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/design.md`: round 1 of his app redesign with green in too many places fails DS-05, round 2 with green on the selection only passes, the flower frames he liked pass, the old set fails DS-10 (14 Dec 2026). Two rejections are taste only and stay with the eye pass. Run `golden.py design` after any change here, to `design_check.py` or to `design_lint.py`.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

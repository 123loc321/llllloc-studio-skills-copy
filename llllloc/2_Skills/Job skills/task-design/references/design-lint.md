# THE MEASURE: scripts/design_lint.py (9 Dec 2026, his ok)

Part of RULE 1. Why: 11 of his fix rounds were layout, spacing and size, and screenshot checks took as long as the build and still missed them. Numbers catch what a glance misses.

## What it reports
| Check | Level | Means |
|---|---|---|
| DRIFT | ERROR | the same layer (same name path) differs across frames of one family (same size, same layer names, names that differ only by a number: SB_01, SB_02): position, size, font, colour. This is "fixed one frame, not the others". Versions (`_v1`, `_v2`, ` R2`) and different directions are not compared |
| OUT_OF_FRAME | ERROR or WARN | ERROR: small text (under 24 px) cut off, words cut at the left or right edge, or a layer three quarters outside. WARN: a picture or a word's empty line box cut at the top or bottom, a planned bleed. `bleed` in a layer name allows it. Layers inside a clipping frame are judged by that frame |
| TEXT_SMALL | ERROR | text under the floor, 11 px by default (`--min-text`) |
| CONTRAST | ERROR | text against the fill below it under 4.5:1, or 3:1 at 24 px and up. A word inside a clipping frame (a white knockout word in a black disc) is read against that frame |
| TEXT_OVERLAP | ERROR or WARN | ERROR: two reading texts (under 48 px) overlap. WARN: a display word layered with other text: check the ink in the render. A knockout copy (same words) is skipped |
| NEAR_ALIGN | WARN | two edges 1 to 4 px apart: align them or make the gap clear |
| EMPTY | WARN | layers cover under half the frame: check it is on purpose |

Exit code 1 on any ERROR. Every ERROR is fixed before he sees the work, or the reply says why it stays (a full-bleed picture meant to bleed, a decided size).

## Run it
- FigCraft: `python3 -I scripts/design_lint.py "<file>.figcraft" [--frames A,B]`. Reads the layers itself, frames inside sections too. Tested 9 Dec 2026 on a 3-frame test file: 6 planted faults, 6 found, 0.7 s. Fixed the same day after the flower A/B test, where it read 0 frames inside a section and called it clean: both flower files now give 0 false errors, and it caught the old "Lily" cut at the right edge that the judges named.
- After any change to the script: `python3 scripts/design_lint_selftest.py` must print SELF-TEST PASS.
- Any other app: write the frames as one tree JSON (keys below), then `python3 -I scripts/design_lint.py tree.json`. Tested with a hand-made tree.

## The tree JSON (one frame or a list)
`name`, `type` (FRAME, TEXT, RECTANGLE ...), `absoluteBoundingBox` or `absoluteBounds` {x, y, width, height} in page pixels, `fills` [{type: "solid", color: "#RRGGBB"}], `children`. Text adds `characters`, `fontSize`, `fontFamily`. Paint order: first child at the bottom.

## Readers per app
- Figma (use_figma, NOT TESTED YET, test on a duplicate first):
  ```js
  const hex = c => '#' + [c.r, c.g, c.b].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join('').toUpperCase();
  const walk = n => ({ name: n.name, type: n.type, absoluteBoundingBox: n.absoluteBoundingBox, visible: n.visible,
    fills: Array.isArray(n.fills) ? n.fills.filter(p => p.type === 'SOLID' && p.visible !== false).map(p => ({ type: 'solid', color: hex(p.color) })) : [],
    ...(n.type === 'TEXT' ? { characters: n.characters, fontSize: typeof n.fontSize === 'number' ? n.fontSize : null, fontFamily: n.fontName && n.fontName.family } : {}),
    children: 'children' in n ? n.children.map(walk) : [] });
  return JSON.stringify(<frames>.map(walk));
  ```
  Save the returned text to the job's `*_CLAUDE/5_Checks/tree.json` and run the script on it.
- Illustrator, After Effects, a website: the same keys from that app's connector (artboard items, comp layers, the page's boxes and computed colours). NOT TESTED YET: build each reader the first time a job needs it, test it, and write it here.
- A picture only (no layers): not covered. Say "no layer check" in the reply.

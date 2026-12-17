# references-design: method (merged from llllloc:task-design-refs, 12 Dec 2026, his pick option B)

`S` = `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-design/scripts`. Every script says its use in its first lines. `PY` = `$HOME/.venvs/references-design/bin/python`: `python3 -I "$S/lockvenv.py" "$S"` builds it once per Mac from `scripts/requirements-lock.txt` (ocrmac, opencv-python-headless, numpy, pillow, pdfplumber, exact versions with hashes; later runs skip it). Never `pip install` into it by hand: a bump goes through the weekly tool check. Self-test: `python3 -I "$S/selftest.py" <scratch>`. Pinterest needs `brew install gallery-dl`. Plan and test of the pipeline: `llllloc_workflow/3_Plans/2026-12-10_Reference pipeline/`.

## Contents
- PULL: his locked order, the Pinterest and Atlas_Rust runs, fails
- VIDEO REFS: a video as style frames
- MIX: the trigger and the trait map
- MEASURE: the ratio sheet, then MEASURE BY FORMAT (PDF, screenshot, grid, palette, contrast, Figma, live site)
- COMPONENTS: the parts sheet of a UI or layout ref, with the colour logic
- MATCH: our frame against the sheet
- REFS ON THE BOARD, MORE SCREENS
- ART DIRECTOR MIND AND ADAPT: design_profile.py, design_adapt.py, the three lists
- KNOWN LIMITS, WHERE FILES GO, RESEARCH

## PULL (every round except a tiny edit)
His locked order (10 Dec 2026 15:34, "Yes, lock it"):
1. He dropped refs in this ask or thread: they are the whole set. No Pinterest, no Atlas, and Stageshow stays off. Adding refs to his is MIX, and MIX runs only on his word.
2. He dropped none: run both in ONE tool block, each takes under 5 s:
   - `python3 "$S/web_refs.py" --query "<3-6 designer keywords>" --out "<job>/*_CLAUDE/2_References/web" --n 12`
   - `python3 "$S/atlas_refs.py" --query "<short words>" --out "<job>/*_CLAUDE/2_References/atlas"` (2 or 3 queries: subject, layout, mood)
3. Pinterest leads: its 12 refs are the main set, because his library may not be big enough (his words). Atlas still runs every round, because it holds his taste (9 Dec 2026, his words: "always reach to atlas understand my taste"). An Atlas hit joins only when it is a close match by eye at full size, never by score (the useful hits of 9 Dec scored 0.14 to 0.17).
4. Pick 4 to 8. Skip AI pictures (`cdn.midjourney.com`, anything that looks generated) and template-shop mockups. For systems (grids, reports), search the way a designer types: "editorial spread", a studio name.

Fails:
- `web_refs.py` gives one line on empty, 403 or 429, with no retry. Go on with Atlas and say so.
- Atlas is Atlas_Rust since 12 Dec 2026 (his words: "replace altas by atlas _ rust fully"). It has no text-to-picture search yet: `atlas_refs.py` lets the local Qwen pick tags from his fixed tag list for the words, then ranks by tags. Not reachable: open it with `open -g -a Atlas_Rust`, never drive his window.
- gallery-dl broken: `brew upgrade gallery-dl`. The card is `llllloc/1_Connectors/2_Browsers and web/gallery-dl/`.

## VIDEO REFS (10 Dec 2026, his words: "if i drop a video reference ... i will screen shot many frame of the video to understand the design style")
A video he drops, or one from Atlas (it holds mp4s) or Pinterest, becomes style frames, then the normal path:
1. `"$PY" -I "$S/video_frames.py" <video> --out "<job>/*_CLAUDE/2_References/video/<name>" --name <name>`. It takes about 5 s for a 30 s clip.
   - It finds shots with PySceneDetect detect-adaptive, the same tool as `llllloc:references-edit`.
   - It keeps the sharpest frame per shot and per 2 s window, drops near duplicates, and keeps at most 16 (`--max`).
   - It writes `NN_<mm-ss.ff>.png`, the sheet `VID_<name>.jpg` and `frames.json`.
2. Open the sheet, then every frame you use at full size (THE REFERENCE GATE). Drop fade and blur frames by eye: the picker can keep a fading end card twice.
3. MEASURE the 2 to 4 frames that carry the look.
4. Write a short style read across all the frames: what repeats is the system (ground, type, grid, texture, colour, layout moves).
5. Motion and timing are not read here: `llllloc:references-motion`, and `llllloc:references-edit` for the cut.

## MIX (on his word only)
The trigger: his message STARTS with `mix` or `remix` (alone, `mix: <notes>`, `mix - <notes>`, `mix close`, `mix refs`), or says `mix refs` anywhere. It never fires when the message holds a sound word (VO, music, SFX, audio, track, down, level, loud, LUFS ...). On a thread that is not a design job, ask one line first. Test: `python3 -I "$S/trigger_test.py"` (14 of 14 fire, 0 of 35 sound look-alikes, 10 Dec 2026).
1. Take the ref he likes now, or the one the current design follows. Run its ratio sheet (MEASURE) and name 3 to 5 traits by group: type, body, image, space, balance, texture.
2. Pull 6 to 10 new refs (PULL step 2). `mix` (default): refs that COMBINE with those traits. `mix close`: refs in the SAME style. With refs he dropped, `mix close` on a UI gives one direction per ref, and each direction takes ALL of its ref's COMPONENTS (fonts, colours, sizes, layout), never traits spread across refs (10 Dec 2026, TALAVERA R2: the spread R1 was "not following the ref enough").
3. Give each trait one owner ref. Show the small map before the build, for example: type from A, photo value and paper from B, balance from C.
4. Build, then run MATCH with `--traits` per owner ref.

## MEASURE: the ratio sheet
`"$PY" -I "$S/ref_measure.py" <picture> --out "<job>/*_CLAUDE/2_References/sheets" --name REF_<name>`
- It reads text with Apple Vision (script titles too), each box snapped to its ink. It also reads photos (fitting a circle when round), hairline circles, and the paper, photo and ink shares. It adds 3x3 visual weight, the weight centre, paper grain and the palette. Every picture is read at 1080 px height, and sizes are a share of the frame height.
- Look at `<name>_overlay.png` before trusting a number: green photos, blue titles, orange body lines, magenta hairlines, the cross on the weight centre.
- The ground is wrong when the paper is not the lightest big colour: add `--paper "#RRGGBB"` (not tested yet).
- Once per ref, the noise floor: `"$S/ref_match.py" <ref picture> --selfcheck --out <same folder>`. It writes `REF_<name>_tolerance.json`.

## MEASURE BY FORMAT (run first, raw output to `_batches/`)

- **A PDF or a deck:** no OCR. `"$PY" -c "import pdfplumber;p=pdfplumber.open('<file>').pages[0];print(sorted({(c['fontname'],round(c['size'],1)) for c in p.chars}))"` gives exact font names and sizes; `p.chars` also carries positions and colors. in the locked venv.
- **A screenshot or an export:** MEASURE: the ratio sheet above (`ref_measure.py`): Apple Vision reads every line, script titles too, snapped to the ink, and writes the ratio sheet (type scale, stroke weight, gaps, values, empty space, weight centre). Tesseract is not installed on his Mac (10 Dec 2026). Cap height is about 0.7 em: an inference, mark it.
- **Grid and spacing:** a vertical projection profile (ink per column; the valleys are gutters), left edges of all text and image boxes clustered within 3 px (the columns and margins), vertical gaps between blocks clustered (the spacing unit, usually 4 or 8 px, and its multiples). `cv2.HoughLinesP` after Canny for rules and dividers.
- **Palette with share:** `Image.quantize(colors=6, method=Image.Quantize.MEDIANCUT).getcolors()` over the pixel count. Report the 60/30/10 as measured, and the deviation from it.
- **Contrast:** WCAG G17 relative luminance, ratio (L1 + 0.05) / (L2 + 0.05). Under 4.5:1 on body text is a finding.
- **A Figma file:** `Figma:get_metadata` for the outline, `Figma:get_variable_defs` for variables and styles on the selection, `Figma:get_screenshot` for the picture. Read only; never edit the file (core rule 3).
- **A live site:** `llllloc:references-code` owns the tokens (`dembrandt`), this skill reads its screenshots.

## COMPONENTS: copy the parts (UI and layout refs, 10 Dec 2026, his list: "color choice for each component, pallete, components, size of things, hierarchy of things, font choice, layout, text size ratio compared to the button of the text, text padding inside a button, corner size radius, height width of button, icon text button size ratio compare to each other, icon text button padding compare to each other, padding between each component, elements, sections")
The ratio sheet reads the page, not its parts: in the TALAVERA test it passed a round he rejected. Before the first element moves, on every UI ref:
1. Enlarge each part area (panel, toolbar, list, pills): `python3 -I "$S/ref_zoom.py" <ref> --box x0,y0,x1,y1:<name> --zoom 4 --out "<job>/*_CLAUDE/2_References/_batches/<ref>/zoom"`. Open every crop.
2. Read the exact numbers: `python3 -I "$S/ref_pick.py" <ref> --at x,y:<fill> --ink <box>:<text> --row y,x0,x1:<part> --col x,y0,y1:<part>`: fills, text colours, widths, heights, padding, gaps, line positions. Run it with `"$PY"`.
2b. The colour logic (11 Dec 2026, his words: "measure the contrast ratio between each element light, color of the refs to understand the color choice of each elements"): `"$PY" -I "$S/ref_contrast.py" <ref> --el x,y:ground --el x,y:<part>@<what it sits on> ... --ink x0,y0,x1,y1:<text>@<part> --md "<job>/*_CLAUDE/2_References/sheets/CONTRAST_<ref>.md"`. Every fill and every text of the ref gets a row: OKLCH lightness, chroma, hue, the WCAG contrast to what it sits on, and the lightness step. Write `@`, never `>` (the shell reads it as a redirect). Read it as roles: which layers are quiet (under 1.5:1), which part is set apart by chroma rather than lightness, what ratio the text keeps. A new palette keeps those ratios and roles, not the ref's hexes; a ratio that falls under 3:1 for a part or 4.5:1 for text in our colours is fixed by lightness in the same hue. On his ref_12 (11 Dec 2026): cards 1.7 to 1.9:1 on the ground, the lime dot 1.5:1 but 2.4 times the card's chroma, text 5.2 to 15.7:1.
3. Scale: the ref's body text sets it. The scale that brings its body text to 12 to 14 px on our screen multiplies EVERY number (1.4, 1.7 and 1.2 in the TALAVERA test). Write the scale on the board.
4. Write one parts sheet per ref, one line per part, each trait of his list: colour and the palette with each part's contrast row from 2b, fonts (by class, closest installed face), size, hierarchy, layout, text size against its button, padding, radius, height and width, icon against text against button, gaps between parts and sections. File: `<job>/*_CLAUDE/3_Design/<round>/COMPONENT-SPECS_<round>.md`. Build only from the sheet.
5. A ref colour under 4.5:1 for text: darken it in the same hue just enough to pass, and name the old and new hex on the board (his pick b, 10 Dec 2026). He says keep: use the ref's own colour.

## MATCH: our frame against the sheet (part of THE MEASURE in llllloc:task-design RULE 1)
`"$PY" -I "$S/ref_match.py" "<sheets>/REF_<name>.json" <our export.png> [more] --out "<sheets>" [--traits type,image]`
- A direction that follows one ref's layout: the full check. Any other direction, and every MIX: `--traits` with the groups that ref owns. The full check never runs on a frame that moved away on purpose: on 9 Dec it failed the judges' 4:0 pick on 10 ratios.
- Each ratio passes under the larger of 2x its noise and a floor. Rows in `space` and `balance` are skipped when the two frame shapes differ more than 1.5x (a portrait ref against a 16:9 frame): they measure the shape, not the taste.
- ONE PASS, NEVER CHASED (10 Dec 2026, his ok after the armor test: 12 of 24 min went to ratio re-checks, one froze 8 min). Run it once, in the background, under `timeout 90`, while the fresh reader works. A CORE OFF gets one fix only when the eye agrees; otherwise the reply says why it stays. No second match round.
- Read `_MATCH.png`: the ref and ours side by side, with the off list in plain words.
- After it: `llllloc:judge-design` (the fresh reader, the taste judge). A ratio cannot see what a photo shows or how good it is.

## REFS ON THE BOARD (10 Dec 2026, his words: "put the reference used on the figcraft board as well")
Every design round puts its refs on the board it builds on (FigCraft, Figma), in the same script as the frames:
1. Every ref pulled this round goes into one purple section left of the work, `REFERENCES - every ref pulled for this job`, grouped by source (his, Pinterest, Atlas), each picture named by its file.
2. The refs a design used sit in a group `<frame> USED REFS` right under that frame, each with its owner line (`Pinterest: giant condensed type`). A MIX shows its trait map this way.
3. Under each frame, its parts sheet in short (scale, colours, sizes, radii, fonts) and the zoom crops it was measured from (10 Dec 2026), so he checks a number against its ref on the board.
Why: he checks a design against its refs on the board, not in the chat. Done on the armor test: `Scripts/gen_07_R3_board.py` in its plan folder.

## MORE SCREENS (app and website jobs, 10 Dec 2026, his words: "can you design more of the other tab, panel of the app so i can check")
Once a direction round is close to the refs, draw 3 more screens per direction without being asked: the other views or tabs, an open menu or popover, an open settings panel. Every label, value and option comes from the live app (read its page), never made up. Same parts sheet, same style.

## ART DIRECTOR MIND AND ADAPT (14 Dec 2026, the hub rule CREATOR MIND, THEN COPY OR ADAPT)
An art director designs a programme, not one layout (Gerstner, "Designing Programmes"; Vignelli, "identity and diversity"): some things stay fixed on every format, the rest moves. This step finds which is which in the reference, then carries the fixed part to a new format.

1. PROFILE, after the ratio sheet: `~/.venvs/references-design/bin/python "$S/design_profile.py" "<sheets>/REF_<name>.json" --out "<job>/*_CLAUDE/2_References/<ref name>/timeline" --name <name>`. It writes `design_profile_<name>.json` and prints the rules:
   - MARGINS as shares of the short side S and of their own side, bleeds named. "Equal" when 3 of 4 sides agree within 15 %, "mirror" when left and right (or top and bottom) agree within 10 %.
   - ALIGNMENT axes (left, centre, right). A rule only when it beats chance: binomial test (a random block lands within 1 % of the width with p 0.02), Bonferroni-corrected for the 3 edges times n anchors tried, rule at p under 0.05 with 3 or more blocks.
   - TYPE levels (x-heights clustered within 12 %), their count and steps, the nearest standard ratio (1.2, 1.25, 1.333, 1.5, 1.618, 2). "Modular scale" only with 4 or more levels whose steps agree within 8 % AND better than 400 random size sets between the same smallest and largest size (p under 0.05). Fewer levels: the steps are a measured fact, never a scale.
   - HIERARCHY: first, second, third read by visual weight, with the jump between them; a rule only at a 2x jump or more. Roles: the largest level is display, the level with the most characters is body, sub between, caption below.
   - SPACE (paper share, gaps), COLOUR roles and shares (dominant, secondary, accent by OKLCH chroma; an accent needs its own hue, over 30 degrees from the secondary, else it is a tint), TEXT AND IMAGE (on it or clear, the gap), PREMIUM (the strongest move against common norms: a candidate, confirm by eye).
   - A coloured blob mostly covered by read text is type, not a picture.
   Check each printed rule against the picture at full size, then write a MIND section in the sheet: the rules, what follows the material, the premium move.
2. ADAPT to a new target: `... "$S/design_adapt.py" <design_profile.json> --size 1080x1920 --out "<job>/*_CLAUDE/3_Design/<round>/adapt" [--content content.json] [--images 2]`. `content.json` holds the new text by role (`{"display": "...", "body": "..."}`). It writes `adapt_<name>.json` (boxes in px), `adapt_<name>.md` (the spec and the three lists) and a box preview PNG.
   - Copied exactly: margins, type x-heights and gaps tied to S, type levels and steps, hierarchy order, colour roles and shares, the axes that are rules, text and image relation, the block order.
   - Same aspect: every block's place as a share of the frame (COPY 100%).
   - Another aspect where the whole composition still fits at its S size: it keeps its shape, and the extra room goes into its own white space: inner gaps in proportion to their size, the two outer margins equally.
   - It does not fit (a 16:9 to 9:16): blocks stack column by column along the long side, on the same axes, text rewraps at the same size, the extra room goes where the reference breathed most. The side by side layout is dropped and said so.
   - Longer text grows its block and moves what sits below (a badge inside the block keeps its relative place). An extra picture takes the last picture's treatment. Too tall: pictures shrink first (to 50 % at most), type never.
   - The stack still runs past the frame: the whole composition scales down to fit instead, and DROPPED says by how much the type shrank. New text for a role the reference lacks is listed as dropped.
   - PROBLEMS (exit code 2): a block past the frame, or an x-height under 6 px (too small to read). Fix those by hand before the build.
   - Margins that held go to COPIED, margins that moved to ADAPTED, measured after the layout.
3. The spec is the build brief for `llllloc:task-design`: build from its boxes, then MATCH the build with `--traits` (never the full check on an adapt: the layout moved on purpose). Report the three lists in the reply.

Proof: `design_adapt.py --selftest` (in `selftest.py`), 12 known answers: margins, axis with its p value, a 1.5 scale over 4 levels and accent found on a built sheet; same format gives the reference boxes back within 1 px; 9:16 keeps margins (left and top within 0.002 S, no block past a margin) and type levels in S, stacks the picture under the text and drops the side by side layout; a second picture and longer text are listed as adapted; scattered blocks give no axis rule and no scale (the case that must fail); on 200 random 12-block layouts false rules stay under 5 % for axes and 10 % for scales (measured 1.5 % and 1.0 %).
Limits (14 Dec 2026): growth uses the bottom margin before it borrows from inner gaps; roles come from size and character count, so a strap row (three words spread across the width) or a filled badge behind text (read as type) needs naming by eye; two typefaces in one size level merge into one block, and the pairing is read by eye (TOP RULE 6); a pale picture close to the paper colour can get a box smaller than the picture (ref_measure); a full-bleed photo ground has no paper, so its margins and white space read wrong; a wide frame keeps the composition and widens its side margins rather than re-gridding into columns; platform safe zones (TikTok, Reels) are not applied yet: add them as margins by hand.

## KNOWN LIMITS (10 Dec 2026)
- A title that changes colour across a shape (half black, half white) reads its stem weight too low. Do not trust that number.
- Hairline circles are unstable (missed on one frame, 2 false circles on another). They are non-core and never gate.
- There is no column or grid finder yet, and a photo that is not round gets a box only.
- Title numbers are noisy (stem 19%, height 10%). Ink density is the steadier weight number.

## WHERE FILES GO
- Refs and sheets: the job's `*_CLAUDE/2_References/` (`web/`, `atlas/`, `sheets/`).
- With no job (a test): the plan folder of that test.
- Nothing goes under `llllloc/`.

## RESEARCH (with `llllloc:task-research`)

The studio or designer and their stated method, the type families once identified (foundry, licence), the pattern name (editorial grid, Swiss, brutalist, bento, glassmorphism), whether it is durable or a trend, what breaks when people copy it (contrast, readability at size, the system without the craft). Cache: `llllloc/5_Research cache/jobs/design/_TOPICS.md`, then the one topic file.

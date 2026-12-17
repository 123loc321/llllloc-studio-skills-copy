---
name: references-design
description: 'Reads and uses design references (poster, deck page, layout, UI, Figma file, PDF, video as style frames) like a senior art director, and makes references the engine of every design round. Pulls refs by itself (his drops, else Pinterest and his Atlas_Rust library at once), runs MIX and MIX CLOSE on his word `mix`, saves his drops to disk, measures a ref as a RATIO SHEET and a parts sheet (type scale, gaps, colour with contrast, padding, radius), checks our frame against it, and writes the system as DESIGN.md and DTCG tokens for llllloc:task-design. Loads with llllloc:references. Use when he types its name, when /llllloc:router picks it with llllloc:task-design on any design round but a tiny edit, for a dropped design to analyze or learn from, a look to follow in a layout, slides or UI, ''is this good'' on a design, or a message that starts with `mix` or `remix` on a design job. Never for a photo with no layout (llllloc:references-photo) or a live site''s code (llllloc:references-code). Never saves into Atlas.'
---

# llllloc:references-design (split from llllloc:references 17 Oct 2026; llllloc:task-design-refs merged in 12 Dec 2026, his pick option B)

References lead every design round, and a design is read as a system: a grid, a type scale, a colour budget, a spacing unit and a hierarchy that tells the eye where to go. This skill pulls the refs, measures them with tools, and writes the system so a new piece for a new client can be built on it. Shared rules, modes, the dossier and the reply: `llllloc:references`. Scripts: `S` = `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-design/scripts`.

## TOP RULES

1. Refs come before the first element moves, on every design round. The one skip is a tiny edit: "move this up", "remove the stroke", a text edit, a recolour, a nudge. Why: in the flower test, refs read late cost 7 of his fix rounds.
2. Nothing goes into Atlas by itself. Only a picture he picks for a final design goes in, and only on his word (10 Dec 2026, his words: "my atlas library will grow too big").
3. Never a clone. The match check compares roles and traits, never one element's x/y. He already rejected a frame as "too similar to the ref".
4. Every picture he drops goes on disk at full size first, with no ask (11 Dec 2026, his words: "auto put things on the disk yourself, do whatever you can so you can read exact values"): `python3 -I "$S/chat_images.py" --out "<job>/*_CLAUDE/2_References/Files/<date>_<what>" --since <HH:MM>`. It reads the session record, so a picture sent while a turn runs is saved too (that one never reaches the session's images folder). Rename the file to its role (`ref_14_SELECTION-GREEN.jpg`). Colours and sizes come from that file by script, never by eye. Then every ref is opened at full size before it is used (THE REFERENCE GATE). The reply names what was opened and each ref's source: his, Pinterest or Atlas. He points at a ref you did not open: stop, open it, start the step again.
5. The system first. Scale, grid, ratios and mechanisms transfer from any reference. Headlines, images, logos, illustrations and copy transfer from his and the client's files as given; from an outside reference, when he says so.
6. Never guess a font name. Report the class (grotesque, geometric, humanist, serif, slab, mono), the traits (x-height, stroke contrast, single or double storey a and g, terminal shape) and a closest match with a confidence. A guessed name sends `llllloc:task-design` to the wrong file.
7. Never guess a hex. Hexes come from the quantize step or `ref_pick.py`, with their share. A hex by eye does not exist.
8. A critique is anchored. Each point names the region (top left, the CTA, the second column), the standard it misses, the gap and the fix. "Clean" and "modern" are not findings.
9. CREATOR MIND, THEN COPY OR ADAPT (14 Dec 2026, his words: "dont just copy and paste 100% blindly, think about the mindset ... while preserving the original style, spirit"). Read the art director's rules first (`design_profile.py`): only rules that beat chance are called rules. Copy 100% on the same format and content. On another format, text length or picture count, carry the rules, never the x/y (`design_adapt.py`), and report three lists: copied exactly, adapted (rule kept, why), dropped (why). The hub rule: `llllloc:references`. STYLE copies: type scale ratios, spacing rhythm, grid logic, colour roles. CONTEXT stays his: brand colours and fonts, content amount, format (hub TRANSFER).

## THE FILES

| File | Read when |
|---|---|
| [method.md](method.md) | Before the first pull or measure: PULL in full, VIDEO REFS, MIX, MEASURE (ratio sheet and by format), COMPONENTS, MATCH, REFS ON THE BOARD, MORE SCREENS, ART DIRECTOR MIND AND ADAPT, KNOWN LIMITS, WHERE FILES GO, RESEARCH |
| [TESTS.md](TESTS.md), [NOTES.md](NOTES.md) | When this skill changes: the tests, and one line per past change |
| `scripts/` | `chat_images.py` (save his drops), `web_refs.py` (Pinterest), `atlas_refs.py` (Atlas_Rust by tags), `video_frames.py` (style frames), `ref_measure.py` (ratio sheet), `ref_zoom.py`, `ref_pick.py`, `ref_contrast.py` (parts and colour logic), `ref_match.py` (our frame against the sheet), `design_profile.py` (the art director's rules), `design_adapt.py` (the rules on a new format, with `--selftest`), `trigger_test.py` (the `mix` trigger), `selftest.py` (every known answer) |

## DEPTH (pick before measuring)

| Tier | For | Does |
|---|---|---|
| ROUND | every ref of a design round, pulled or dropped by him ("make it like this"), and a `mix` owner | THE REFERENCE GATE, the ratio sheet of the refs that lead, COMPONENTS on a UI ref, the profile and an adapt spec when our format or content differs from the lead ref, MATCH once before handoff, REFS ON THE BOARD. This is the hub's ANALYZE for a design round: no dossier write |
| FULL | a design he drops to analyze, learn from, break down or judge ("is this good"), or with no instruction | THE REFERENCE GATE, the ratio sheet, COMPONENTS on a UI, THE PRO READ, the profile (`design_profile_<name>.json` and a MIND section), DESIGN.md and tokens.json, research, and the six passes and dossier of `llllloc:references`. MATCH and the board only when a build follows |

## A DESIGN ROUND, IN ORDER

Copy into the status list and tick:

```
- [ ] 1 His drops saved to disk (chat_images.py) and renamed to their role
- [ ] 2 PULL: his refs are the whole set; none dropped: web_refs.py and atlas_refs.py in ONE tool block
- [ ] 3 Video refs turned into style frames (video_frames.py)
- [ ] 4 Every used ref opened at full size, sources named (THE REFERENCE GATE)
- [ ] 5 Ratio sheet of the leading refs (ref_measure.py), noise floor once per ref
- [ ] 6 UI or layout ref: parts sheet (ref_zoom, ref_pick, ref_contrast) before the first element moves
- [ ] 6b Profile of the lead ref; another format, text or picture count: adapt spec with its three lists
- [ ] 7 Build (llllloc:task-design), refs on the board
- [ ] 8 MATCH once, in the background, never chased
```

A missed check: go back to that step, never on to the build. If MATCH shows a CORE OFF the eye agrees with, return to step 7 once. Every step's commands and fails are in [method.md](method.md).

PULL, his locked order (10 Dec 2026 15:34, "Yes, lock it"): his refs in this ask or thread are the whole set (no Pinterest, no Atlas, Stageshow off). None dropped: Pinterest leads with 12 refs, Atlas_Rust runs every round and joins only on a close match by eye at full size. Pick 4 to 8, skip AI pictures and template mockups.

MIX on his word only: his message STARTS with `mix` or `remix`, or says `mix refs` anywhere, and holds no sound word. `mix` pulls refs that COMBINE with the traits of the ref he likes; `mix close` pulls refs in the SAME style, and with his own refs on a UI each direction takes ALL of one ref's components. One owner ref per trait, the trait map shown before the build, MATCH with `--traits`. Test: `python3 -I "$S/trigger_test.py"`.

## THE PRO READ (FULL tier)

| Field | What to write |
|---|---|
| FORMAT | Poster, deck page, landing page, app screen, packaging, book. Size or viewport. |
| GRID | Columns, margins, gutters, fields (a grid is fields, not only columns: Müller-Brockmann), what breaks the grid and why. |
| TYPE | Families by class and traits, weights, the size scale with its ratio, tracking, leading, measure. The pairing logic. |
| HIERARCHY | First, second, third read, and the mechanism of each: size, weight, color, position, space. Weight and color beat size in premium work (Refactoring UI). |
| COLOR | The measured shares with hexes, roles (dominant, secondary, accent), neutrals (pure black or gray is a finding), contrast on the main text. |
| SPACE | The spacing unit and its multiples, density, white space, rhythm between blocks, alignment. |
| SURFACE | Radius, borders, shadows (small and tight is close, large and soft is lifted), fills, grain, gradients, glass. |
| IMAGE | How images and illustration sit in the system: crop, treatment, ratio to type. |
| MOTION HINT | For a UI: what looks like it moves, handed to `llllloc:references-motion`. |
| WHAT READS PREMIUM | The three to five choices, each with the number that proves it. Also what reads generic: system fonts, gray on color, nested cards, purple gradients, a default palette (impeccable's list). |

## THE OUTPUT SHAPE

The dossier (`llllloc:references`) carries the recipe. The system itself is written in two files the job skills read: `DESIGN.md` in the Google design.md shape (frontmatter name, description, colors, typography, rounded, spacing, components; sections Overview, Colors, Typography, Layout, Elevation and Depth, Shapes, Components, Do's and Don'ts) and `tokens.json` in DTCG 2025.10 shape (`$value`, `$type` color, dimension, fontFamily, fontWeight, shadow, typography). They go to the job's `*_CLAUDE/3_Design/` when a job is named, else beside the dossier. Ratio sheets, parts sheets and pulled refs: WHERE FILES GO in [method.md](method.md). Nothing goes under `llllloc/`.

## HAND-OFF

`llllloc:task-design` builds from DESIGN.md, tokens.json and the parts sheet, with `impeccable:impeccable` on every design job, then runs THE FRESH READER and THE TASTE JUDGE after MATCH. `llllloc:tool-figma` and `llllloc:task-app-builder` take the tokens. A motion hint, and the motion and timing of a video ref, go to `llllloc:references-motion`; its cut to `llllloc:references-edit`. A critique of a layout runs CRAFT with this read and TASTE with the DESIGN dossier.

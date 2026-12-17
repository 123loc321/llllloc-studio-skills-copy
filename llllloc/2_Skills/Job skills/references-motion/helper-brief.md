# Helper brief (references-motion): read one reference or one shot

Fill every <...> before sending. One helper per pulled ref for SKIM, one per shot (a busy shot per layer) for FULL. Start them all in one tool block.

Goal: read the motion of <ref or shot> the way its designer made it: every element, every channel (move, scale, rotation, opacity, colour, light, texture, effects such as blur, glow, motion blur, chromatic aberration), each change timed and fitted, the stagger between elements, then the rules. Depth: <SKIM | FULL>. His words for this job: <quote>.

## Paths
- Work folder (tools, job.json, `.venv` linked to the shared locked venv): `<job>/*_CLAUDE/2_References/_batches/<source>/motion_read/`. Run every tool there with `.venv/bin/python <tool>.py`. Each tool says its use in its first lines: read them, do not guess flags.
- Frames: `<job>/*_CLAUDE/2_References/_batches/<source>/Claude screenshots/all/f_0001.png ...` (kept, never deleted). Sheets and crops you make go beside them.
- Method: `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-motion/method.md`. Read CLOCK, TRACK, CHANNELS and CURVES before the first measure.
- Your frames: <first>-<last>. The lead's clock for this range: <rule, e.g. on twos, 15 fps grid, use curves.py --grid>. Lead's notes: <what is where, with frame numbers>.

## Steps
1. `discover.py --from <a> --to <b> --name <tag>` and `text.py` on your range. Open the crop sheet. Name each element and its role.
2. Per element: the tracker by type (`measure.py`), then `element.py --follow tracks/<track>.json`, then `curves.py` on each moving key (`--grid` when the clock says so).
3. Colour swaps: `colour.py`. Groups: `stagger.py`. FULL only: `texture.py` (grain, light, ghost, overlay, screen, shutter as they apply).
4. Lead moves: `proof.py` and a second measure (method.md, CHECK).

## Your files (write only these)
`tracks/*_<tag>*` and `tracks/curves.json` keys that start with `<tag>`. Never another helper's files, never `llllloc/`.

## Rules
- Numbers from tools only. `~` for by eye, `unknown` when nothing reads it. Observations, inferences and unknowns in separate sentences.
- One pass per measure, never chased. A miss is named with its frames and cause.
- Never call After Effects or ae-mcp. Never save anything into Atlas. Never delete: move into `_CLAUDE/_DELETE/<date>_<what>/`.
- Pinterest sources are SKIM: report the fit error, claim no sub-pixel numbers.

## Report to the lead (under 700 words)
Clock; the element list (name, type, role, frames); per element its events table `channel | start f | frames | ms | from | to | curve | fit error | tier`; stagger lines; texture and effects lines; checks and their numbers; what is not done.

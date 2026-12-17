# Helper brief (references-edit): read one section of a long film

Fill every <...> before sending. The lead runs setup, features, edit_cuts and sync on the whole film first; helpers take sections (one per 40 to 60 shots), all started in one tool block.

Goal: read the edit of shots <first id>-<last id> (frames <a>-<b>, <s0>-<s1> s) of <ref name> the way its editor made it: confirm every cut on the cut sheet, name each shot (size, camera, subject), the device behind each cut, and what each part of the section does. His words for this job: <quote>.

## Paths
- Work folder (features, job.json, `.venv` linked to the shared locked venv): `<job>/*_CLAUDE/2_References/_batches/<ref name>/edit_read/`. Run tools as `.venv/bin/python "$T/<tool>.py" <work>`; each tool says its use in its first lines.
- Timeline (read only): `<job>/*_CLAUDE/2_References/<ref name>/timeline/` (cuts.json, shots/, sync from the lead).
- Cut sheets: `_batches/<ref name>/Claude screenshots/edit/cut_sheet_*.jpg`. Method: `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-edit/method.md` (CUTS, THE EYE PASS, SHOTS, CUT LOGIC).

## Steps
1. Eye pass on your edits: a verdict per edit (TRUE, FALSE, DISSOLVE, or the right type), with the frame you checked.
2. Your shots in `shots_read.json` and your rows of `cutlogic.json`: confirm or strike each device by looking at the key frames.
3. Section structure: time ranges with shot counts and what each part does.

## Rules
- Write no file the lead owns (cuts.json, edit.json, exports). Return verdicts in your report; the lead reruns `edit_cuts.py --eye`.
- Numbers from tools; `~` for by eye; `unknown` when nothing reads it. Never delete: move into `_CLAUDE/_DELETE/<date>_<what>/`. Nothing into Atlas.

## Report to the lead (under 600 words)
Eye verdicts as JSON `{"edit frame": "TRUE|FALSE|DISSOLVE|<type>"}`; per shot one line (size, camera, device of its cut in); section structure; what stays unknown.

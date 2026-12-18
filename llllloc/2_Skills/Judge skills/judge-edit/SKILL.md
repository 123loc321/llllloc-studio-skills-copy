---
name: judge-edit
description: "The edit judge of llllloc: checks a cut, a timeline, a render or a preview page before he sees it, the way a senior editor and a QC operator would. Measured checks on the render (length and frame rate against the brief, black frames at 1-frame resolution, stuck frames, 1 or 2 frame flash shots, dead air, sound against picture, head and tail, baked-in bars, cuts against the cut list), his checklist (VO cut to the picture, on the beat, no SFX on the VO track, every moment long enough to see), an open look shot by shot, then an eye pass beside the reference or his last approved cut. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on an edit, a Premiere timeline, a render or a review page, before he sees the result."
---

# llllloc:judge-edit (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). DEFAULT ON AN EDIT (18 Dec 2026, his words): LIGHT, section 1 only, run by the maker with no `--cuts`; reply line `Judge: edit LIGHT (measured only)`. Sections 2 to 5, and `--cuts`, only when he asks for the full judge (`llllloc:judge` WHICH JUDGE). FULL runs inside the fresh judge helper. Inputs: the render, the brief's spec (length, frame rate, sound), the cut list when one exists, and his last approved version.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-edit/tools/edit_check.py" check <render> [--cuts <cut list>] [--spec duration=30 fps=25] [--strips <work folder>/Judge/R<n>_strips] --json <work folder>/Judge/R<n>_edit.json
```
One decode at 160 px, about 45 s for a 24 min film, plus a short full-size read for each repeated frame it finds.
- ED-01 length (`duration=` exact, `maxdur=` a ceiling), ED-02 frame rate (constant, and the spec's).
- ED-03 black frames inside the body: any hard-cut black under 2 s is a gap or a stray frame (his EC-07). Fades to black pass, `dip=ok` passes a planned one.
- ED-04 stuck frames: a frame repeated inside a moving shot, confirmed at full size (at 160 px a slow ease looks frozen: it failed all 11 of his real films before 14 Dec 2026). Freezes inside black, on flat cards, at the very first or last frame, and in held or stepped animation do not count.
- ED-11 choppy slow motion: repeated frames in a cadence inside a moving shot (footage slowed with no frame blend). Fails only with `footage=yes`, since animation on twos looks the same.
- ED-05 flash shots: a lone shot of 1 or 2 frames between two full-frame cuts. Flat one-colour flashes are listed as design.
- ED-06 sound present, no silence of 1 s or more inside. ED-07 sound and picture the same length and start, within 2 frames.
- ED-08 head black 0.5 s at most, tail 2 s at most (`headtail=black`: 1 s at both ends, broadcast).
- ED-09 `--cuts`: every hard cut of the cut list within 1 frame, no extra cut. Reads references-edit `cuts.json`, `cut_table_*.csv`, `.otio`, a CMX EDL or plain seconds. Dissolves are listed, not tested. Proven on references-edit's own synthetic reference in all four formats (7 of 7 hard cuts), not yet on a real cut of ours. Extra cuts on a `motion=yes` film come back UNKNOWN.
- ED-10 black bars baked in: the sequence ratio does not fit the footage.
- Spec keys the brief may set: `audio=none` (preview clips), `audio=sparse` (VO only, planned gaps), `motion=yes` (a motion-graphics film: designed glitches and squash-to-black frames come back UNKNOWN for the eye, never PASS), `footage=yes` (any cut of live footage: always set it), `bars=ok`.
- `--strips` writes a frame strip per hit, picked by frame number. Open every one. Never pick frames with `-ss` on a render: it can land frames off.
- A preview page (`llllloc:task-render-preview`): run its step 5 test as written there and read back its four numbers plus the notes test. A number off is a FAIL.
- A Premiere timeline: read it, never write. `get_timeline_gaps` and the track list (MCP), or `prproj_inventory.py` (`llllloc:tool-premiere-pro` 0b) on a saved copy.

## 2. OPEN LOOK (edit)
The parts of a cut are its shots, and inside each the picture, the VO line, the music and the effects over it. Get the shots from ED-09's cut list or from references-edit `edit_cuts.py` run on the render. For each shot, set its length, its motion, its loudness and its words against the shots beside it and against the reference. Name whatever stands out: a shot much shorter or longer than its neighbours with no reason, a hold where the VO runs on, a line that starts on a cut it should lead, a jump in loudness or colour at a cut, a transition used on most cuts, a shot that repeats one seen before. Where, how many frames, why it reads wrong.

## 3. EYE PASS
Play the render at full size and full speed, with sound. No checklist. Write every fault a top editor would name: story and emotion first, then rhythm, then eye trace and match, then the technical. Then check against his last approved cut that nothing he liked is lost. Anything too fast to see at speed is a fault, whatever the numbers say.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| black, flash or stuck frames, gap | the timeline in `llllloc:tool-premiere-pro` (snap the clips, 4. SAFETY), then a new render |
| wrong length, frame rate, bars | sequence settings (`llllloc:tool-premiere-pro` 0. START) |
| dead air, sound short, SFX on the VO track | `llllloc:task-sound-design` track rules |
| VO laid flat, a moment too fast to see | `llllloc:tool-premiere-pro` 3. TIME TO THE VO |
| off the beat, off the cut list | `llllloc:references-edit` `sync.py` and `fit.py`, then the cut |
| page numbers off | `llllloc:task-render-preview` step 3 |
| render settings, name, folder | `llllloc:judge-delivery` |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/edit.md` (14 Dec 2026): 8 approved and 12 rejected cases from 5 past jobs. The measured tool catches 4 of the rejections (choppy slow motion ED-11, too long ED-01). The other 8 are pace and VO faults (too fast to read, VO laid flat, a held still in a card): only the open look and the eye pass catch those, so never skip them. Run `golden.py edit` after any change here.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

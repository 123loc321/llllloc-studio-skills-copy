# THE SHARED TIMELINE: one video reference, four skills, one clock (12 Dec 2026)

His goal, 12 Dec 2026 15:35: "core goal, to be able to recreate the any type of video ref i gave you 100% down to the smallest detail no matter how complex it is, no matter what." And: "yeah ref in edit, motion, colorgarding, sound for most video".

## Contents
- Who loads, the run order
- The folder and who makes each file
- The creator profiles (one per medium)
- Shared conventions (bind every skill)
- Schemas: what is fixed, what is pending

## Who loads, the run order
Most dropped videos load `llllloc:references` + `llllloc:references-edit` + `llllloc:references-motion` + `llllloc:references-color-grading` + `llllloc:references-sound` together. `llllloc:references-cinematography`, `-people`, `-space` or `-art` join only when the video calls for them (a camera move or VFX to copy, a person, a set, a drawn style). A still layout inside a video (an end card, a UI) adds `llllloc:references-design` VIDEO REFS.

Run order:
1. `references-edit` first: the cut list (`cuts.json`) and the key frames per shot. Every other skill reads shots from it, never detects cuts again.
2. Then, side by side, one helper each: `references-sound`, `references-color-grading`, `references-motion`.
3. The hub writes one recreate sheet per reference that points to each skill's file, shot by shot. Nothing is measured twice: a skill that needs another's file uses it when it exists, else makes the minimum it needs itself and says so in its sheet.

## The folder and who makes each file
`<job>/*_CLAUDE/2_References/<ref name>/timeline/`

| File | Made by | Holds |
|---|---|---|
| `clock.json` | `references-motion` `clock.py` | the source frame rate and the holds |
| `cuts.json`, `shots/`, `edit.json` | `references-edit` `tools/edit_cuts.py` | every shot with start and end in frames and seconds, transitions with type and length, events (flash frames), key frames per shot; edit's own per-shot read |
| `audio/mix.wav`, `audio/stems/*.wav`, `beats.json`, `sections.json`, `loudness.json` | `references-sound` | the mix and its stems, beats and downbeats, song sections, loudness |
| `grade.json` | `references-color-grading` | one entry per shot id |
| motion files | `references-motion` | per shot id, as its method.md says |

No job output goes under `llllloc/` (H10). A reference with no job uses llllloc's `references/_batches/`.

## The creator profiles (one per medium, 14 Dec 2026, locked)
The hub rule CREATOR MIND, THEN COPY OR ADAPT. Each medium writes its maker's rules beside the edit one, in the same `timeline/` folder:
- `editor_profile_<name>.json`: `references-edit` `profile.py` (the model; `fit.py` takes it to a new length, music or VO).
- `<medium>_profile_<name>.json`, medium = `sound`, `grade`, `motion`, `design`, `photo`, `cinematography`, `art`, `people`, `space`.
- Each holds the rules with their evidence or test (a rule beats chance, else it is "follows the material"), plus a MIND section in that medium's sheet.
- A still with no video (a poster, a photo) keeps the same file name in its own `<ref name>/timeline/` folder.
- Every apply or fit to a new target writes the three lists: copied exactly, adapted (rule kept and why), dropped (why).

## Shared conventions (bind every skill)
From lane A's cuts contract v1 (12 Dec 2026), the clock all four read:
- Frames are 0-based decode indexes. A references-motion PNG `f_0001.png` is frame 0.
- fps is a rational `{"num": 30000, "den": 1001}`; seconds = frame * den / num. Never a float alone.
- Seconds are video-stream time from the first frame. The audio offset is `av_offset_s` in `cuts.json`; sound's seconds line up after it is subtracted.
- Every range is [start, end): start inclusive, end exclusive, in frames.
- Shots partition the timeline and carry an `id`. Every per-shot file of every skill is keyed by that `id`.

## Schemas: what is fixed, what is pending
- `cuts.json`: fixed, `"schema": "llllloc.timeline.cuts/1"`. The full shape and rules are owned by `llllloc:references-edit` (its `tools/edit_cuts.py` and its method file, being written by lane A on 12 Dec 2026). Edit expects `beats.json` to hold at least `{"bpm": float, "beats": [s...], "downbeats": [s...]}`.
- `beats.json`, `sections.json`, `loudness.json`, stems: pending from lane B (`references-sound`).
- `grade.json`: pending from lane C (`references-color-grading`).
- `clock.json` and the motion per-shot files: as `llllloc:references-motion` method.md writes them today.
Each owner skill holds its exact schema in its own files; this file names the owner and the shared clock only.

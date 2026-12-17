---
name: references-edit
description: 'Reads a cut reference (film, ad, music video, reel, social cut) the way a senior editor would, frame by frame, so the edit can be recreated exactly: every cut to the frame (hard, dissolve with length and curve, dip, wipe, whip, jump, flash, inverted and light-leak frames), the pace of every frame and second, shot length patterns (ratios, runs, motifs, beats per shot), what each shot is (size, camera move, shake, subject), why each shot sits where it does (cut on action, eye trace, graphic and colour match, scale, direction, callbacks, pattern breaks), every cut against beat, downbeat, hits and words, ramps and freezes, then an OTIO, FCP XML and EDL timeline and a cut table, proven by a frame-by-frame recreate check. Loads with llllloc:references. Use when he types its name, or when /llllloc:router picks it for a dropped video to break down or learn from, a pace, cut or music sync to follow, or is this good on a cut. Motion graphics alone: llllloc:references-motion; the mix: llllloc:references-sound.'
---

# llllloc:references-edit (rebuilt 12 Dec 2026 on the references-motion model, his words: "recreate any type of video ref i gave you 100% down to the smallest detail")

An edit is a chain of decisions: where each shot starts and ends to the frame, how it joins the next, how long it holds against the music, and why that piece of footage sits there. This skill measures every decision with tools, names the device behind each cut, and writes a spec plus a timeline an editor (or `llllloc:tool-premiere-pro`) rebuilds from. Shared reference rules, the six passes and the dossier: `llllloc:references`.

## TOP RULES

1. Numbers, not words. Never "fast paced": ASL and MSL together, cuts per second, shot lengths in frames and in beats. A cut is `f412 (13.747 s), dissolve 12 f linear, centre on the downbeat -0.3 f`.
2. One clock for all four video skills. Frames are 0-based, fps is a rational (`30000/1001`), a cut is the first frame of the new shot, a dissolve's edit is its centre, a flat flash frame is its own shot; an inverted or light-leak frame is an effect on the shot it shows. This skill makes `timeline/cuts.json` FIRST; sound, colour and motion read it and never detect cuts again (method.md, CUTS.JSON).
3. Proposers propose, the frames decide. TransNetV2, PySceneDetect and our own signals only propose; `edit_cuts.py` confirms each on its own frames. Every cut only one proposer found, and every jump, whip, wipe and morph, gets an eye check on the cut sheet before the read is written.
4. Why, not only what. Every cut gets its devices (`cutlogic.py`), then the read says why this footage sits here, in Murch's order: emotion, story, rhythm, eye trace, 2D plane, 3D space. A device the tools name is a candidate until the eye confirms it.
5. Music in signed frames. Each cut's offset to the nearest beat and downbeat, the share on the beat against the share chance gives, and whether the editor cuts early. Beats come from `timeline/beats.json` (references-sound) when it exists.
6. Estimates say so. Shot size, angle, depth, saliency, ramp speed and beats estimated here are `~`, with their error where it was measured. An export is "not import-tested" until it was opened in Premiere or Resolve.
7. Prove it outside. The RECREATE check rebuilds the cut from the exported timeline and diffs it frame by frame (CHECK). A fit that only agrees with itself proves nothing.
8. What transfers is the rhythm, the cut logic, the structure and the sync rule. The client's own footage, music and brand go in as given; an outside reference's footage comes in when he says so.
9. Read the editor's mind, then reuse it (12 Dec 2026, his words: "understand the editor mind of the ref clips ... and be able to replicate it in any type of edit job"). Every FULL read ends with `profile.py`: what triggers each cut (beat, downbeat, word or phrase edge, action, or the picture, each tested against chance), the sections and their entry devices, the rhythm in beats, the holds, what follows what. A new edit of any length is built from it with `fit.py`, never from a glance. STYLE copies: what triggers a cut, the rhythm pattern and its variation, entry devices, hold ratios. CONTEXT stays his unless it matches: runtime, footage amount and variety, genre, VO; check that his footage has the coverage the pattern needs (hub TRANSFER).
10. Job material stays in the job (references rule H10), never under `llllloc/`.

## THE FILES

| File | Read when |
|---|---|
| [method.md](method.md) | Before the first measure: the cuts.json contract, every tool and its traps, the professional fields with their sources, the checks, escape hatches |
| [handoff.md](handoff.md) | Before writing the spec for a rebuild: Premiere, Resolve, OTIO, EDL, beat markers, what survives each route |
| [helper-brief.md](helper-brief.md) | Before handing a section of a long film to a helper |
| [TESTS.md](TESTS.md) | When this skill changes |
| [NOTES.md](NOTES.md) | Before changing a tool: what changed when, and why |
| `tools/` | Each file says its use in its first lines. `T` = `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-edit/tools` |

Tools: `setup_edit.py` (folders, venv, audio), `features.py` (decode once: every per-frame signal), `edit_cuts.py` (the cut list), `sync.py` (music and words), `timefx.py` (ramps, freezes, duplicated and blended frames), `pace.py` (curves and rhythm), `shots.py` (what each shot is), `cutlogic.py` (why), `export.py` (OTIO, FCP 7 XML, FCPXML, EDL, an After Effects script, cut table, match back), `recreate.py` (the frame diff), `report.py` (edit.json and the draft sheet), `profile.py` (the editor's rules), `fit.py` (those rules on a new length, music or VO), `selftest.py` with `synth.py`. Needs `brew install ffmpeg`, `uv tool install transnetv2-pytorch==1.0.5`, `uv tool install "scenedetect[opencv]==0.7.2"`; `setup_edit.py` builds the shared venv `~/.venvs/references-edit` once per Mac (Python 3.12, uv, exact versions with hashes from `tools/requirements-lock.txt` through `lockvenv.py`; later runs skip it). Never `pip install` into it by hand: a bump goes through the weekly tool check.

## THE SHARED TIMELINE

One folder per reference, shared by the four video skills: `<job>/*_CLAUDE/2_References/<ref name>/timeline/`. Edit writes `cuts.json`, `shots/` (key frames), `edit.json`, `edit_<name>.otio/.xml/.edl`, `cut_table_<name>.csv`, and `audio/mix.wav` only when sound has not. Raw reads go to `2_References/_batches/<ref name>/edit_read/`, cut sheets to `_batches/<ref name>/Claude screenshots/edit/` (kept for good). When all four skills load: edit's cuts first, then sound, colour and motion side by side; edit's `sync.py` then reads sound's `beats.json`.

## DEPTH (pick before measuring)

| Tier | For | Runs | Time |
|---|---|---|---|
| QUICK | a pace or rhythm question, a pulled ref | setup, features, edit_cuts, sync, pace | about 1 min per minute of 1080p |
| FULL | his dropped refs, a rebuild, a client job | every tool, the eye pass, research, the read | add the eye pass and the writing |
| LONG | over 3 min or over 150 shots | FULL, with helpers per section after the shared steps (helper-brief.md) | split by section |

## THE READ

Copy this checklist into the status list and tick it:

```
- [ ] 1 Setup and features: folders, venv, probe (rational fps, VFR, start times), decode once
- [ ] 2 Cuts: edit_cuts.py, then the eye pass on the cut sheet; FALSE ones removed with --eye
- [ ] 3 Music and time: sync.py (beats.json first), timefx.py
- [ ] 4 Pace and rhythm: pace.py
- [ ] 5 Shots and logic: shots.py --ocr, cutlogic.py, eye check of the top devices on the key frames
- [ ] 6 Export and RECREATE check (export.py, recreate.py), numbers in the sheet
- [ ] 7 The read written: structure, why each footage sits here, what makes it land; research; dossier
- [ ] 8 Editor mind: profile.py, its rules checked against the read and written as EDITOR MIND in the sheet
```

1. `python3 -I "$T/setup_edit.py" <video> "<job>/*_CLAUDE/2_References/<ref name>"`. It prints the work folder; run every other tool as `<work>/.venv/bin/python "$T/<tool>.py" <work>` (`.venv` links to the shared locked venv). A VFR warning: read cut times per frame, never from a rate.
2. `features.py`, then `edit_cuts.py`. Open every `cut_sheet_*.jpg` (last frame before | first frame after). Write a verdict for each edit on `eye_check` and each suspicious one: `{"412": "FALSE", "530": "DISSOLVE"}`, rerun with `--eye <that json>`. A frame the sheet cannot settle: grab frames 2 before and after with `common_edit.one_frame`.
3. `sync.py` (add `--words` for VO), `timefx.py`. Reverse motion is by eye.
4. `pace.py`. Open `pace.png`.
5. `shots.py --ocr`, `cutlogic.py`. Open the key frames of the top cuts: confirm or strike each device. Shot size with no face, angle and the 180 line are by eye (method.md, SHOTS).
6. `export.py` (`--match <rushes>` when his or the client's source files exist), `recreate.py`, `report.py`. A differing run outside a known reason: go back to step 2 for that edit.
7. Write the READ sections of `EDIT_<name>.md` (THE PRO READ), research, dossier (`llllloc:references`).
8. `profile.py` writes `timeline/editor_profile_<name>.json` and prints the rules. Check each against what you saw, then write EDITOR MIND in the sheet (method.md, EDITOR MIND AND FIT).

## CHECK (the outside proof)

- Tools: `python3 -I "$T/selftest.py" <empty scratch folder>` after any tool change: known cuts, a dissolve, flashes, a jump, a ramp, a freeze and a click track. Last run 12 Dec 2026 (and repeated by an outside check): every edit at 0 frames, dissolve 12 of 12 frames, worst beat offset error 0.24 f, ramp within 1 f and 2 percent, recreate 0 differing frames outside the ramped shot and 42 of 60 inside it (a flow-read ramp drifts about 2 source frames: exact remaps need rushes).
- RECREATE: `recreate.py` rebuilds the exported OTIO and diffs every frame. With matched rushes a wrong cut, in-point or dissolve length shows as differing frames. On the reference alone every frame matches by construction: it proves frame count, no drift and a clean OTIO, nothing about cut positions, so the eye pass of step 2 is the proof there. Say which one ran.
- Real reads, 12 Dec 2026: his Atlas creator vlog (59 s, 1420 frames) in 76 s of tools plus an eye pass on all 53 proposed edits (2 struck): 51 transitions with 3 inverted frames and 5 light-leak flashes named, cut timing at chance against beats and word edges. The Westpoint spot (87 s, graphics and live action) in 107 s, where glows and flares first read as dissolves (now a light change, method.md CUTS); its final 51-transition list is not eye-checked. Recreate on both ran on the reference alone (proves frame count and a clean OTIO only). Not yet in the known-answer clip: other dissolve lengths, eased dissolves, the inverted and light-leak effect rules.
- Real ground truth when it exists: his own Premiere project beside its render (read-only `.prproj`, never opened in Premiere) gives the true edit points to diff against.

## THE PRO READ (what `EDIT_<name>.md` holds)

| Field | What to write |
|---|---|
| SPEC | Length, rational fps, VFR, size, shots, transitions by type, false proposals dropped |
| PACE | ASL, MSL, MSL/ASL, IQR, CV, cuts per second and per 10 s, the energy curve with its peaks and valleys, the four quarters (where the climax sits), the hook (first 3 s) |
| RHYTHM | Lengths in frames and in beats, neighbour ratios, autocorrelation, accelerando and ritardando runs, motifs, the longest holds and why they sit there |
| STRUCTURE | Time ranges with shot counts (hook, build, turn, payoff, end card), what each does to the viewer, song sections against picture sections |
| CUT TABLE | One row per shot: frames, transition in, size, camera, beat offset, devices, time effects |
| CUT LOGIC | Per cut, the confirmed device: cut on action, eye trace, graphic or colour match, punch in or out, direction, exit and entry, callback, shot-reverse-shot, contrast, pattern break. Eisenstein type per sequence (metric, rhythmic, tonal) |
| MUSIC SYNC | On-beat share against chance, median offset (cutting early), downbeat and phrase cuts, hits, J and L cuts, words |
| TIME | Ramps (frames, ratio, curve), freezes, slow motion by duplication or blending, reverse by eye |
| TEXT | Type on screen per shot (timing and animation go to references-motion) |
| WHAT MAKES IT LAND | Three to five choices, each with its number and what breaks without it |
| EDITOR MIND | The editor's rules: the cut trigger with its p value, the offset habit, the sections and entry devices, the rhythm in beats, the hold rule, the grammar. Only rules that beat chance are called rules |
| CHECKS | Self-test status, recreate result, eye pass count, what stays `~` |

## RESEARCH (with `llllloc:task-research`)

The editor, director and production company (credits, Shots, LBB, the agency case study), the editor's own breakdown or interview, what editors call the device, whether the pace is durable craft or a dated trend, what breaks when copied. Cache: `llllloc/5_Research cache/jobs/reference-analysis/edit.md`, `jobs/edit-transitions.md`.

## APPLY TO A NEW EDIT (`fit.py`): COPY OR ADAPT (references hub rule, 14 Dec 2026)

`<venv python> "$T/fit.py" <editor_profile.json> --length <s> --out <job>/*_CLAUDE/3_Design/<name>_fit [--beats <new beats.json> | --bpm N] [--words <new words.json or sound's vo.json>] [--audio <music>]`. Copy by default, adapt only what the target changes: devices stay in frames, sections keep their order and shares (a short hook its seconds), holds keep their count and order and, with new VO, move onto its key line near their place, shot lengths stay in beats on new music (in frames without it), cuts follow the editor's proven trigger (a beat-led editor snaps to the new beats with its offset; a picture-led one is never snapped), each slot carries its reference shot's recipe. Every run writes `FIT_<name>.md` with COPIED, ADAPTED (rule kept, why) and DROPPED (why), each line a measured result, plus CHECKS: the trigger against the new beats (per-cut offsets, share, chance, p against the reference's measured p), each hold's length and VO line coverage, section order, shares and entries. Plus the slot plan, a slate preview with the music and OTIO, XML and FCPXML timelines. Self-checks: a refit at the original length gives the original back; new music keeps the trigger habit; a hold lands on the VO key line.

## HAND-OFF

`llllloc:tool-premiere-pro` builds the cut from the cut table and the FCP XML (handoff.md). `llllloc:tool-davinci-resolve` imports the OTIO or XML. `llllloc:tool-filmcraft` imports the XML, FCPXML or OTIO (tested), `llllloc:tool-after-effects` runs the `_AE.jsx`. CapCut has no import: the cut table. `llllloc:task-art-direction` takes the structure for a treatment. `llllloc:task-prompt` VIDEO takes the shot table for AI shots, numbers and words only. The same reference also loads `llllloc:references-sound` (the mix, beats.json), `llllloc:references-color-grading` (grade.json per shot id), `llllloc:references-motion` (graphics, type animation) and, for how each shot was filmed, `llllloc:references-cinematography`. An exact frame copy of a motion piece is `llllloc:task-rea-motion`.

## THE REPLY

Line one in bold: the edit in one sentence with its key numbers (ASL, cut rate, on-beat share, the structure). Then the strongest finding with its number and tool, the devices that make it land, what research added with links, the checks (self-test, recreate, eye pass) and what stays `~`, the file cards (`llllloc:task-sending-files`).

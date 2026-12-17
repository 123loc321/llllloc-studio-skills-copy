## FROM SKILL.md 0b (moved here 12 Dec 2026 to keep SKILL.md under 16,500 characters)

His rule (7 Dec 2026): the creator's own tool comes first where it is faster or better. py-premiere reads a saved `.prproj` with no Premiere: inventory, sequences, clips, markers, keyframes, offline media, captions (the connector cannot read captions), a batch over many projects, any read while Premiere is closed or busy. The connector keeps the open project: unsaved work, custom track names, untouched Motion and Opacity values, pixels, renders, and every sequence version (4b). Writes: py-premiere for markers, bins, imports, effect values or keys across many files, or with Premiere closed. Imports still get the pink label and bin rules (2, 4b). Only on a file not open in Premiere, saved as the next version file beside it, never over the original. Read it back. Premiere 2027 opens py-premiere files intact (tested 7 Dec 2026). Indexes are 0-based; caption-track writes are not yet seen in Premiere. Install once: `uv tool install py-premiere`. Run:
`~/.local/share/uv/tools/py-premiere/bin/python "$HOME/Desktop/Claude/llllloc/2_Skills/Program skills/tool-premiere-pro/scripts/prproj_inventory.py" <file.prproj>... [--sequence "<name>"] [--json <out>]`
Tests, the comparison and traps: `references/py-premiere.md`.

# py-premiere: reading and writing .prproj files without Premiere (7 Dec 2026)

Contents: 1 What and where. 2 When to use it. 3 What it reads right (tested). 4 Writes (tested). 5 Against the connector. 6 Traps. 7 API in six lines.

## 1 What and where
- py-premiere (Pouf/py-premiere, Aurore Delaunay, MIT, Python), PyPI 0.1.0, docs https://Pouf.github.io/py-premiere/. Sibling of py-aep, same author family.
- Installed as a `uv tool`: Python at `~/.local/share/uv/tools/py-premiere/bin/python`, CLIs `pr-inspect`, `pr-compare`, `pr-visualize`, `pr-validate` in `~/.local/bin`. System `python3` cannot import it. Card: `llllloc/1_Connectors/1_Apps/py-premiere/README.md`. New Mac: `uv tool install py-premiere`.
- Script: `scripts/prproj_inventory.py` beside SKILL.md. `--self-test` builds a tiny project with `py_premiere.new()`, reads it and proves the file hash did not change.

## 2 When to use it
| Job | Tool |
|---|---|
| Inventory of one or many projects: sequences, clips, markers, offline and missing media, effects used, speed changes | py-premiere |
| Caption text and times of a sequence | py-premiere (the connector cannot read captions) |
| A read while Premiere is closed, busy, or holds another project | py-premiere |
| Diff of two project versions (what changed) | `pr-compare` |
| Unsaved work, custom track names, untouched Motion and Opacity values, Lumetri values, pixels, renders, audio mixer | live connector |
| A write in many files, or Premiere closed: markers, bins, imports, a new sequence, effect values and keyframes, text layer words | py-premiere: file not open in Premiere, saved as the next version file, read back, then the pink label and bin rules (SKILL.md 2, 4b) |
| A write in the open project, anything he looks at now, and every sequence version (4b: duplicate, never a fresh sequence) | live connector |

py-premiere sees the file as last saved, never unsaved work in an open Premiere.

## 3 What it reads right (tested on copies of 6 of his projects, Premiere 2022 to 2027)
All 206 .prproj on his Mac parsed, 0 failures, 18 s in all (1 GB memory). Truth = the live connector on the same copy (TAL IV, 41 sequences, 3,370 items).

| Area | Result | Checked against |
|---|---|---|
| Items, sequences, offline count | 3,370 items, 41 sequences, 12 offline: identical | connector |
| Active sequence | same name (read from the file's open list) | connector |
| Clips per track | all 21 tracks of the active sequence identical (15/8/5/6/1/1/2/2/0/0 video, 30/15/14/12/... audio) | connector |
| Track mute | identical | connector |
| Sequence markers | 12 of 12: names, times, colours, comments identical | connector |
| Keyframes | Transform Scale Height 100 at tick 914457600000000, 120 at 915738264000000: identical to the tick | connector |
| Offline media | same 11 files; py-premiere also flags the After Effects Dynamic Link comp | connector |
| Captions | 1,990 caption cues read on a client; the connector reads none | READ |
| Transitions, speed, reverse, disabled, time remap, MOGRT text, subclips | read | READ |
| Re-save of an unchanged file | XML identical on 6 of 6; the gzip bytes differ on 2 (packing only) | pr-compare |

## 4 Writes (tested 7 Dec 2026)
Built project (`new()`): 58 of 62 calls passed; the 4 left passed on a real project or failed as listed below. A second run covered the rest. Working: bins, import (mp4, ProRes mov, wav, png), rename, colour label, move, proxy, subclip, merged clip, multicam, sequence, add/insert/linked clip, move clip, trim, transition add/remove, time remap, mask, dialogue tag, text graphic, .mogrt (two ways), markers (all 4 types, edit, remove), in/out, work area, playhead, track mute/lock, remove item, zero point, display formats, marker start/end, keyframe search (nearest, next, previous, interpolation), effect mask, colour and shape-path params, text and font of a text layer, item marker remove, `save_in_place` (scratch copy only), Preferences, save (refuses to overwrite).
Real project (TAL copy): marker, bin, import, new sequence, caption track from his .srt, Motion Scale value and keyframes. `pr-compare` shows only those changes. Premiere 2027 opened it with no dialog: the marker, bin, sequence and keyframes (100 to 110) read back through the connector. The caption track was built and re-parsed but not seen in Premiere (the connector cannot read captions, no screenshot taken).
Not working: a marker on a project item that has no markers yet ("marker collection has no inner list"); it works on an item that already has one. Text on a MOGRT control (only plain text layers). Spatial tangents: not run (no keyed Position found). `export_fcpxml` fails when V1 has a gap. `pr-validate` needs an ExtendScript truth file: not run.

## 5 Against the connector (7 Dec 2026, same TAL copy, Premiere 2027)
| Job | py-premiere | Connector | Winner |
|---|---|---|---|
| Open a big project (4.6 MB, 3,370 items) | 2.2 s parse | about 30 s (cold launch of Premiere plus open) | py-premiere |
| Whole-project read: items, 41 sequences, 3,532 clips, markers, offline | 2.2 s in one run | many calls, paged at 50 clips | py-premiere |
| One small question in the project already open | 2 s parse first | about 0.24 s median | connector |
| 206 projects in one run | 18 s | one project at a time | py-premiere |
| Captions | reads text and times | cannot | py-premiere |
| Media paths, all files | read (2,927 paths) | `get_all_project_paths` not run | not compared |
| Custom track names | reads "Audio 1, 2..." | reads "ORIGINAL VO", "GEN SFX" | connector |
| Untouched effects (Motion, Opacity never changed) | absent | listed with values | connector |
| A write | 2.2 s parse + under 1 ms per change + 1.2 s save, into a new file | about 0.25 s each, live, he sees it | depends: many files or Premiere closed = py-premiere; the open project = connector |
| Unsaved work, pixels, renders, export, audio mixer | cannot | can | connector |
Verdict: keep both.

## 6 Traps
- Track names come back as "Video N" / "Audio N", not his custom names. Use the connector for names.
- Effects Premiere never changed (default Motion, Opacity) are not stored, so they are absent: an empty component list is not "no Motion". A new clip has no components at all, so `set_keyframes` needs a stored param.
- Keyframe times are media time (an adjustment layer starts at 3600 s). Subtract the clip's in point for clip time.
- Indexes are 0-based (tracks, clips), like the connector's `track_index`.
- `new()` writes project version 45. Premiere 2027 (version 46) upgrades it into a `<name>_1.prproj` copy on open. The connector then says "did not open": treat the `_1` copy as success, and inspect then acknowledge the recovery flag it leaves.
- `add_mgt` / `import_mgt` copy the graphic into `Motion Graphics Template Media/` beside the project, and for a `new()` project into the CURRENT folder. Run from the target folder. A missing font opens a modal "Resolve Fonts" box on another desktop that blocks quit.
- Strict inputs, by design: transitions need `name=` ("Cross Dissolve"), time remap values are source seconds with 2+ keys, multicam takes one stereo audio angle, merged clip needs a video-only file plus an audio file, `insert_clip` refuses to split a clip, `start_time` only on media with a stored timecode, `create_caption_track` only from an imported caption file.
- One opened copy was rewritten during a no-save session (7 Dec 2026): bin view state, media change counters, 2 items moved between bins, and empty `2_GRAPHIC ASSET` folders made beside it. None of the connector edits were in it. Likely his SORT panel; cause not proven. A second copy opened the same way was not touched. Never judge "saved or not" by the file time alone: read the content.
- Scan note: SkillSpector score 55/100 HIGH, "DO NOT INSTALL": 3 HIGH flags are base64 caption template bytes (binary data written into files, never run). Standard library only, no network.

## 7 API in six lines
```python
import py_premiere; from py_premiere import Time
p = py_premiere.parse("edit.prproj").project
s = next(x for x in p.sequences if x.name == "Main_PR_V1")
for t in s.video_tracks: print(t.index, [(c.name, c.start.seconds, c.end.seconds) for c in t.clips])
s.add_marker("note", Time.from_seconds(2), "comment")
p.save("edit_V2.prproj")  # refuses to overwrite
```

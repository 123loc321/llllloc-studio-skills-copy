# py-aep: reading .aep files without After Effects (6 Dec 2026)

Contents: 1 What and where. 2 When to use it. 3 What it reads right (tested). 4 Traps. 5 API in five lines.

## 1 What and where
- py-aep (forticheprod/py-aep, MIT, Python), PyPI 0.21.0, docs https://forticheprod.github.io/py-aep/.
- Installed as a `uv tool`: Python at `~/.local/share/uv/tools/py-aep/bin/python`, CLIs `aep-inspect`, `aep-compare`, `aep-validate`, `aep-visualize` in `~/.local/bin`. System `python3` cannot import it. Card: `llllloc/1_Connectors/1_Apps/py-aep/README.md`. New Mac: `uv tool install py-aep`.
- Script: `scripts/aep_inventory.py` beside SKILL.md. `--self-test` builds a tiny project, reads it and proves the file hash did not change.

## 2 When to use it
| Job | Tool |
|---|---|
| Inventory of one or many files: comps, layers, effects, third-party plugins, fonts, missing footage | py-aep |
| Keyframes, eases, expression TEXT, markers, masks, text strings and styles from a saved file | py-aep |
| A read while After Effects is closed, busy, or owned by another session | py-aep |
| Unsaved changes, expression RESULTS, effect output, pixels, renders | live connector |
| A write: one change across many comps or files, or After Effects closed or busy | py-aep: file not open in After Effects, saved as the next version file, read back (SKILL.md) |
| A write in the open project, or anything he is looking at now | live connector |

py-aep sees the file as last saved, never unsaved work in an open After Effects.

## 3 What it reads right (tested on copies of 6 of his files, AE 18 to 26.5)
Truth sources: AE = matched against After Effects' own export. JOB = matched against a client job's own notes, read live from AE (its `AE-BUILD.md`). READ = read, looks right, not checked against AE.

| Area | Result | Checked against |
|---|---|---|
| Keyframes and eases | exact: 78 keys, times and values exact, ease within 0.0005 (Wix template, MOTION LIBRARY job, 6 Dec 2026) | AE |
| Animated property count of `aep_inventory.py` | 37, the same 37 as After Effects' own export (Wix `Main`) | AE |
| Effects and their values | right: the `MOTION_CONTROL` sliders read 80 / 1 / 1 / 0.1 / 8 with their names | JOB |
| Third-party effect values | Deep Glow 2 reads by name: Radius 1000, Exposure 1.008, Threshold 45, Threshold Smooth 67 | READ |
| Expression text | same text as the job note, read on an archived copy whose comp name differs; adjustment layer flag right | JOB (shape only) |
| Fonts | right: the 8 fonts found are in the 10-font list of the job's .ai | JOB |
| Text layers | string, font, size, fill, stroke, tracking, leading, box flag read (Japanese too). Per-character style ranges not tested (one template: 18 fonts used, 17 seen in text layers' first style) | READ |
| Shape layers | full contents tree (groups, rect, fill, transform) | READ |
| Masks | path vertices, closed flag, feather, mode | READ |
| Precomps, parents, cameras, 3D flags | right names and links, camera zoom and focus | READ |
| Markers | counts, plus comment and time ("TR In" at 0.5 s) | READ |
| Footage | file paths, missing-on-this-Mac check by path | READ |
| Re-save of an unchanged file | byte-identical; a comp rename survived (scratch copy, never opened in AE) | READ |

Writes tested (7 Dec 2026): every write call worked: comp, folder, text, box text, shape, solid, null, camera, light, precomp, footage import, effect, effect value, slider, keyframes, expression, text change, parent, rename, 3D switch, marker, mask, duplicate, save. After Effects 27 opened the built files in under 0.2 s with all of it intact. A re-save of an unchanged file is byte-identical.

### py-aep against the live connector (7 Dec 2026, same files, After Effects 27.0)
| Job | py-aep | Connector | Winner |
|---|---|---|---|
| Open a big project (a client copy, 1,026 items) | 1.0 s | 26.6 s | py-aep |
| Full read of every property, same project | about 22 s | 24.2 s | tie |
| Counts (comps, layers, animated, expressions, effects) | 266 / 6,493 / 4,081 / 1,931 / 8 | identical | tie |
| One small question in the project already open | 1 s parse first | about 0.4 s | connector |
| Many files in one run | about 80 files | one project at a time | py-aep |
| A write | under 20 ms each, into a new file | live, he sees it | depends: many files or AE busy = py-aep, the open project = connector |
| Unsaved work, expression results, pixels, renders | cannot | can | connector |
| Fonts list on a big project | 8.8 s (slow call) | not tested | |
Verdict: keep both. Neither can replace the other.

Missing or weak:
- Expression results, effect output, rendering: not possible (docs, limitations).
- Enums carry names and After Effects numbers (`MaskMode.ADD: 6813`, `ParagraphJustification.CENTER_JUSTIFY: 7415`).
- Projects saved by an older After Effects or by tools: 13 of 86 of his files failed (old Glitch Transitions and GifGun templates, AME temp copies, a crash-recovery copy). The script reports them as NOT READ and goes on.

Speed: parse 0.4 to 2 s. A full read of every property: 1.7 s (306 items) to 21 s (1,026 items, 6,500 layers). Six big files in one run: 83 s, 4.3 GB of memory.

## 4 Traps
- Layer and keyframe indexes are 0-based. Pass `layer.index + 1` to ae-mcp.
- Find animated properties with `keyframes` or `is_time_varying`, not `num_keys`. `ADBE Marker` is keyed too: skip it when counting animation.
- `getattr(layer, "source", None)` on a camera builds all its properties. Test the type first (docs, large projects).
- Turn the garbage collector off for one file, and run `gc.collect()` between files: a batch without it reached 12 GB.
- Positions are 3 values even on a 2D layer.
- Scan note: the SkillSpector URL scan fails on this repo (Git LFS samples). Scan the installed package folder instead.

## 5 API in five lines
```python
import py_aep
p = py_aep.parse("file.aep").project
comp = next(c for c in p.compositions if c.name == "Main")
for L in comp.layers: print(L.index + 1, L.name, type(L).__name__)
op = comp.layers[0].transform.opacity; print(op.expression, [(k.time, k.value) for k in op.keyframes])
```

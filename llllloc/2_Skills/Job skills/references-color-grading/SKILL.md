---
name: references-color-grading
description: 'Reads the colour grade of a photo, still or video the way a senior colourist would, as numbers per zone, hue and shot: tone curve (black and white points, toe, shoulder, mid slope), shadow, mid and highlight tint, saturation by luma and the six vectors, palette, skin on the vectorscope from a detected face, key-to-fill, white balance in Kelvin, memory colours, grain, halation, vignette, sharpening, SDR or HDR, log or graded, scene looks and drift across shots. A before and after gives the exact grade as ASC CDL and a LUT proved in delta E 2000. Writes the shared grade.json, a grade sheet, numbers for DaVinci (measured maths), Premiere, Final Cut, Photoshop, Lightroom, Capture One and more, and prompt lines. Loads with llllloc:references. Use when he types its name or the router picks it for a dropped look: this grade, this colour, film look, match this, LUT. Light and lens of a still: llllloc:references-photo; the cut is llllloc:references-edit; grading his footage is llllloc:task-colorist.'
---

# llllloc:references-color-grading (rebuilt 12 Dec 2026, his words: "the value of each element in the image, skin tone, light, brightness, contrast level, saturation, hue ... the tone of shadow, highlight and midtone ... analyse and identify them perfectly"; core goal: "recreate any type of video ref i gave you 100% down to the smallest detail")

A grade is a set of decisions: where black and white sit, how the toe and shoulder bend, which tint lives in each zone, how saturation falls with brightness, where skin sits, what texture is laid on top, and how all of it holds across shots. This skill measures every one of them with tools, writes them as numbers with their error, and hands them to `llllloc:task-colorist`, which grades his footage to them and proves the match. Shared reference rules, the six passes and the dossier: `llllloc:references`.

## TOP RULES

1. Numbers, not adjectives. "Moody" is not a finding; "black 0.1 IRE with 14.7 percent crushed, white 82 IRE rolled off, mids tint Lab hue 166 C 2.5, skin 116.5 deg (6.5 under the 123 line)" is. Every number carries its tool; `~` is by eye; `unknown` is a field nothing could read.
2. The honest limit, said in every sheet (Perplexity report and selftest, 12 Dec 2026): from one graded picture no tool gets the exact grade back, because the scene's own colours and the grade are mixed in the pixels. A before and after (PAIR) gives the grade exactly. A single reference gives TARGETS: numbers to reach on the scopes of the new footage. Transfer onto other footage is an estimate and, on different content, measured worse than doing nothing.
3. Grade colour lives in the near-neutral pixels. Tints are read on the lowest-chroma third of each zone, never on the mean: the mean is the set's palette (art direction), not the grade.
4. Skin is the anchor. Faces are found by Apple Vision (its landmarks detector when glasses or a visor hide the eyes); skin is read inside the face, following the face's own hue under coloured light, as vectorscope angle against the 123 deg line, IRE, chroma and spread. A 5 deg move is already large. Skin without a face is marked `~` and never drives drift.
5. Pipeline first. Video: SDR or HDR, range, primaries, transfer, bit depth and log tells from the probe; HDR frames are code values, never SDR nits. Photo: the embedded profile (Display P3, Adobe RGB) is converted to sRGB by ColorSync and decoded with the sRGB curve, never read raw (selftest: a P3 JPEG read unconverted is off by dE 1.7); HEIC, PSD and camera raw files read too (raw = the camera's default render, not a graded reference); camera data (lens, ISO, white balance) from exiftool.
6. Read texture on FULL sources only. A web re-encode erases grain (selftest: 4.84 to 2.02 code values at crf 28) and smears halation; colour, tone and skin survive it (split within 2.2 deg, skin within 0.3 deg).
7. A stock name is never a guess. The look bank names a family only when the nearest look is within distance 4.0 and leads by a margin of 2.0; else write the measured tells (crushed or lifted toe, rolled shoulder, saturation by zone, split pair, mono) and `unknown` for the stock.
8. Use the shared timeline. Shots come from `timeline/cuts.json` of `llllloc:references-edit`, keyed by its ids; this skill writes only `timeline/grade.json`. Job material stays in the job (H10), never under `llllloc/`.
9. Read the colourist's mind, then copy or adapt (14 Dec 2026, his words: "dont just copy and paste 100% blindly, think about the mindset, the pattern, thinking ... of the creators of the ref, and apply it to my work smoothly ... while preserving the original style, spirit"). Every FULL read ends with `grade_profile.py`: the grade as RELATIONS (skin and subject against ground, curve, saturation by zone, who carries the colour, FIXED or matched per shot, habit per scene type); a RULE only when it beats chance (sign test p < 0.05) or 3+ shots agree with no counter-case, else it follows the material. His footage gets the look through `adapt.py`: copy 100% by default, adapt only where the footage differs or a copy would break it, and report COPIED, ADAPTED (rule kept, why) and DROPPED.

## THE FILES

| File | Read when |
|---|---|
| [method.md](method.md) | Before the first read: every field, its maths and thresholds, the grade.json schema, the limits with their measured numbers, the checks |
| [programs.md](programs.md) | Before writing the sheet: how each number goes into DaVinci (house tree), Lumetri, ASC CDL, a .cube and a prompt, with its proof level |
| [TESTS.md](TESTS.md), [NOTES.md](NOTES.md) | When this skill changes: the tests, and one line per past change |
| `tools/` | `setup_read.py` copies them into the job. Each file says its use in its first lines |

Tools (`T` = `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-color-grading/tools`): `setup_read.py` (probe, shots or a photo, 16-bit frames, venv), `read.py` (one shot or still), `read_all.py` (every shot in parallel, then scenes and family), `texture.py`, `shots.py` (scene looks, drift), `pair.py` (CDL + LUT from a before and after), `apply.py` (estimate onto a base + RECREATE check), `grade_profile.py` (the colourist's mind), `adapt.py` (copy or adapt onto his footage), `grade_only.py` (every still and video not the reference's source), `judge.py` (`llllloc:judge-colour`), `nodes.py` (numbers for every app), `maps.py` (a colourist's analysis maps, MATCH or MISS per map against ours: method.md MAPS), `resolve_primaries.py` + `resolve_measured.json` (Resolve's wheel maths, measured), `family.py` + `looks.py` + `bank.json` (look bank), `gradelib.py` (shared maths), `selftest.py`. The venv: `setup_read.py` builds the shared `~/.venvs/references-color-grading` once per Mac (hashed lock `tools/requirements-lock.txt`, `lockvenv.py`) and links it as `<work>/.venv`. Never matplotlib: it breaks colour-science on his Mac. Never `pip install` into it by hand: a bump goes through the weekly tool check. Also `brew install ffmpeg exiftool` (sips and Apple Vision are built into macOS).

## DEPTH (pick before reading)

| Tier | For | Reads | Time |
|---|---|---|---|
| SKIM | a photo or still, a pulled ref, one shot | `setup_read.py` (converts the photo's profile), `read.py --transfer srgb` for a photo, `nodes.py` | about 5 to 20 s |
| FULL | his dropped video, the hero ref of a job | `setup_read.py` + `read_all.py` (every shot, texture, scenes, drift, family), `nodes.py` on each scene look's hero shot, RECREATE check | about 1.5 min for a 90 s clip of 33 shots |

## THE READ

Copy this checklist into the status list and tick it:

```
- [ ] 1 Setup: probe, shots (timeline/cuts.json or own), 16-bit frames, venv
- [ ] 2 Read every shot (read_all.py): tone, zones, saturation, palette, memory colours, skin, light, texture
- [ ] 3 Scene looks and drift (shots.py), family tells (family.py)
- [ ] 4 Contact sheet and maps.py sheet of each hero shot opened: every number checked by eye
- [ ] 5 PAIR when a before and after exist (pair.py); else RECREATE check on a base (apply.py)
- [ ] 6 Program numbers per scene look (nodes.py, programs.md)
- [ ] 7 Colourist mind: grade_profile.py, its rules checked against the contact sheet, MIND written in the sheet
- [ ] 8 Sheet and grade.json written, research done, dossier and index updated
```
A number that fails the contact-sheet check (step 4): go back to step 2 for that shot (more frames, a cleaner frame) or name it as a miss; never keep it.

1. Setup. `python3 -I "$T/setup_read.py" <file> "<job>/*_CLAUDE/2_References/_batches/<source>/grade_read" --timeline "<job>/*_CLAUDE/2_References/<ref>/timeline" --per-shot 3`. No `cuts.json` yet: it detects cuts itself into `grade_cuts.json` and says so. Frames land in `_batches/<source>/Claude screenshots/grade/shot_<id>_<s>s.png`, kept.
2. Read. In the work folder: `.venv/bin/python read_all.py --timeline <ref>/timeline --workers 8`. It writes `grade_<id>.json` per shot, `timeline/grade.json` and `family.json`.
3. Look. Build and open the contact sheet (method.md, CHECK): each tile shows black, white, chroma and skin. A number that disagrees with the picture is a tool miss: name it, never keep it.
4. Hero shots. For each scene look pick the shot with a face and the widest frame. `nodes.py --entry grade_<id>.json --out GRADE-NODES_<name>_<look>.md`.
5. PAIR (his own footage before and after, or a reference with its ungraded plate): `pair.py --before b*.png --after a*.png --out <folder> --holdout last`. Gives the CDL, the luma curve, the saturation map and a proved `.cube` (held-out delta E 2000 mean and p95).
6. RECREATE check (no pair): `apply.py --ref <hero frame> --base <a neutral frame of his footage> --out <png> --mode anchors --cube <estimate.cube> --json <report>`. Same scene: `--mode full`. It prints the recreated numbers next to the untouched base. Ship the estimate only where it beats untouched; else the TARGETS carry the look.

## COLOURIST MIND AND APPLY TO HIS FOOTAGE (14 Dec 2026)

- Profile: `.venv/bin/python grade_profile.py --work <grade_read> --name <ref> --timeline <ref>/timeline` (a still: `--frames <png> --transfer srgb`). Writes `timeline/grade_profile_<name>.json`, prints the rules. Subject masks come from Apple Vision (people and products), skin from the face. One picture gives "observed once", never a rule.
- Status per key: RULE (relation beats chance) and FIXED (the colourist locked it, spread under its scale) are copied; MATCHED PER SHOT keeps the footage's own value inside the reference's per-shot range; FOLLOWS THE MATERIAL is left as the footage has it and listed as dropped. A scene type (night or low key, day exterior, interior, product) with 2+ shots gives its own habit.
- Apply: `.venv/bin/python adapt.py --profile <json> --target <his frame> --out <job>/*_CLAUDE/3_Design/<ref>_on_<shot> --name <shot>`. Order: tone, look (zone tints, saturation), skin angle, then the separation rule under a soft subject mask (1.5 stops at most). A target that is a reference shot's source (structure, brightness order, relations, pair-fit residual: method.md): copied 100%. A wide-spread RULE holds its direction only. Then a MAPS CHECK on the hero shot fixes what the colourist held. It writes the picture, a global .cube, the relation table, the three lists and the local step as numbers for DaVinci, Lightroom, Capture One, Photoshop and Premiere.
- GRADE ONLY (his method, approved 14 Dec 2026): another set, or unsure, takes the grade keys only, through `grade_only.py` (stills, and `--video` with one grade and one exact .cube per shot, one skin level per scene): black, white, roll-off, shadow density, contrast (follow the reference, a bit past it if better), brightness, saturation per element, skin hue, the deep-shadow cast when it holds. Never the backdrop colour, the light or web grain. Why and how: method.md.

## LIMITS (measured, 12 Dec 2026, selftest and two real reads)

- PAIR: held-out LUT delta E 2000 mean 0.13, p95 0.36; CDL parameters exact; luma curve within 0.003; saturation map within 0.07. Colours the pictures never had: mean 4.5, p95 13.9 (the cube falls back to its CDL part there).
- One graded picture: split hue within 9 deg, skin angle within 0.8 deg (L within 2.6), toe and shoulder right only with a true black and white in frame. Family: 3 of 13 (rule 7).
- Estimate on the same scene: pixel delta E 3.5 (untouched 6.5). On different content: worse than untouched (8.6 against 6.8 on the true grade). This is why TARGETS lead.
- Colourist mind and grade only (selftest, method.md): own source back at dE 0.07; a relight is not taken for it; relations held where a plain copy misses; one scene's skin within 0.2 deg and 0.1 L.
- Photo: Display P3 JPEG within dE 0.7 of its sRGB original after conversion, HEIC within 1.3 (codec loss).
- Resolve: Lift, Gamma, Gain, Saturation, Temp, Tint and CDL maths measured from Resolve itself (programs.md); Lumetri, Camera Raw, Capture One and Final Cut slider maths are not published and not measured yet, so their sliders stay TARGETS.

## OUTPUT (in the job, never in `llllloc/`)

- `<job>/*_CLAUDE/2_References/GRADE_<name>.md`, the sheet:

```markdown
# GRADE <name>          <date> · llllloc:references-color-grading · source grade FULL|SKIM
## PIPELINE      SDR/HDR, range, primaries, transfer, bit depth, log tell
## LOOKS         each scene look: time range, shots, hero shot
## TONE          black and white IRE, toe and shoulder words + indexes, mid slope, contrast, crush and clip percent
## ZONES         shadows, mids, highlights: tint a b (hue, C) as RGB offset and wheel angle, chroma, neutral CCT
## SATURATION    chroma by luma, six vectors (hue offset, chroma), colourfulness, palette with shares, harmony
## SKIN          angle against 123, IRE, chroma, spread, key-to-fill stops and side, per look
## LIGHT         neutral CCT and Duv, dynamic range, practicals, memory colours (sky, foliage, whites, neutrals)
## TEXTURE       grain (std, size, mono or colour, by zone), halation radius and colour, bloom, vignette, sharpening, CA
## FAMILY        measured tells; stock only over the 2.0 margin, marked ~
## ACROSS SHOTS  drift by shot with cause
## MIND          the rules with their evidence (RULE, FIXED, MATCHED PER SHOT, follows the material), habits per scene type; on an apply: COPIED, ADAPTED, DROPPED
## TRANSFORM     PAIR: CDL + cube with its proof | else: TARGETS, and the estimate cube only if it beat untouched
## PROGRAMS      from GRADE-NODES: DaVinci house tree, Lumetri, prompt lines
## OPEN          every unknown by name
```

- `<ref>/timeline/grade.json` (schema in method.md): one entry per shot keyed by the cuts.json id, scene looks, drift.
- `GRADE-NODES_<name>_<look>.md`, `.cube`, `.cdl` beside the sheet. Raw reads stay in `_batches/<source>/grade_read/`.

## SHARED TIMELINE (with edit, sound and motion)

Run order when the four load: `llllloc:references-edit` makes `cuts.json` first, then sound, colour and motion side by side. This skill reads `cuts.json` (and `clock.json` when it needs frame times), writes `grade.json`, and never measures cuts, beats or motion itself, except its own minimum `grade_cuts.json` when edit has not run.

## RESEARCH (with `llllloc:task-research`)

The colourist and facility (credits, Shots, LBB), the DP's camera and log, the look's lineage (print emulation, bleach bypass, CineStill halation, a known LUT family), the colourist's own breakdown (Mixing Light, Lowepost, Cullen Kelly), durable or trend, what breaks when copied. Cache: `llllloc/5_Research cache/jobs/reference-color-grading-tools.md`, the Perplexity report in `5_Research cache/perplexity/`.

## HAND-OFF

`llllloc:task-colorist` grades his footage to the TARGETS (house tree, `davinci-tree.md`) and proves the match with this skill's `read.py` on its result. `llllloc:tool-davinci-resolve` sets a cube with `SetLUT` or a CDL with `SetCDL`. `llllloc:tool-premiere-pro` loads the cube as a Lumetri Look by hand. `llllloc:task-prompt` takes PROMPT LINES, numbers and words only. A client's own footage goes in as given; an outside reference gives its system.

## THE REPLY

Line one in bold: the look in one sentence with its key numbers. Then the strongest finding with its number and tool, the looks across shots, PAIR proof or the honest limit, what research added with links, the misses by name, the file cards (`llllloc:task-sending-files`).

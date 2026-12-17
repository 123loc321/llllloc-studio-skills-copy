---
name: references-motion
description: 'Reads a motion reference (motion graphics, animation, title, kinetic type, UI or web motion, a Lottie or Rive file, a screen recording) the way the motion designer who made it would, with the REA motion measuring method and no rebuild: the real frame rate and holds, every element found and tracked on every frame, each change in move, colour, light, texture, opacity and effects (blur, glow, motion blur, chromatic aberration) timed and fitted as a cubic-bezier, spring or linear curve, the stagger and choreography between elements, then the motion system behind it and its numbers for After Effects, Figma, Blender, Cavalry, Rive, Lottie and code. Pulls its own refs (Pinterest videos and his Atlas videos) when he drops none, with MIX and MIX CLOSE on his word. Loads with llllloc:references. Runs when he types its name, or when /llllloc:router picks it for a dropped animation, a motion round, or a timing or easing to follow. Never rebuilds the reference (that is llllloc:task-rea-motion) and never saves into Atlas.'
---

# llllloc:references-motion (rebuilt 10 Dec 2026 on the REA motion method, his words: "understand the easing, timing, texture ... exactly ... the motion principle, style, system 100%")

A motion reference is a set of decisions. This skill measures every element on every frame, finds each decision (when, how long, which curve, which colour space, which effect, who leads), then names the system the designer followed. Numbers come from tools, never from the eye. The rebuild loop of REA motion is replaced by outside checks (CHECK below), because the output goes to After Effects, Figma, Blender or code, not to HyperFrames. Shared reference rules, the six passes and the dossier: `llllloc:references`.

## TOP RULES

1. Numbers, not words. A move is `24 f at 29.97 (801 ms), cubic-bezier(0.16, 1, 0.3, 1), fit error 0.2 px`, never "snappy". Every number carries its tool. `~` marks a number by eye, `unknown` a field nothing could read.
2. The clock first. Find the source frame rate and the holds before any fit (`clock.py`). A 15 fps animation inside 29.97 fitted on display frames left 0.8 to 2.6 px errors; on its own grid, 0.04 to 0.15 px (REA, 7 Dec 2026).
3. Every element, every channel (10 Dec 2026, his words: "motion, motion change, color, color change, light, light change, texture, texture change, staggering time ... effect too, like blur, glow"). An element is read for move, scale, rotation, opacity, colour, light, texture and effects, each on its own sample list. Copying the curve but not the choreography is the common miss: blur and opacity often lead a move by about 100 ms.
4. Name the system, not just the moves. The read ends with the rules a designer would write: duration scale, easing families, enter against exit, stagger rule, hierarchy, clock, texture. That is what transfers to a new subject.
5. Grade the source. Pinterest serves at most about 736 px through a re-encode: a SKIM source. Atlas originals and his files are FULL sources. Every fit reports its error, and a pin never claims REA numbers.
6. Outside check on every key number (CHECK). A fit's own error proves the curve fits the track, not that the track is right.
7. Never a rebuild here, never After Effects calls (another session may own it), never a cut-out of the reference's text. One pass per measure, never chased: a miss is named with its frames and its cause.
8. Nothing into Atlas. Pulled files are copied into the job. Job material stays in the job (references rule H10), never under `llllloc/`.
9. Creator mind, then copy or adapt (14 Dec 2026, his words: "think about the mindset, the pattern, thinking ... of the creators of the ref, and apply it to my work smoothly ... while preserving the original style, spirit"). Every FULL read ends with `mind.py`: the designer's rules (timing, easing by role, stagger, choreography, holds, cut, beat, signature, type), each tested against chance. Copy 100 percent by default; a new length, size, aspect or element count goes through `refit.py`, never by eye, and reports copied, adapted and dropped. STYLE copies: easing per role, stagger ratios, hold proportions, choreography. CONTEXT stays his unless it matches: duration, aspect, element count, text length; the intro and outro keep their timing when the middle stretches, and text stays on screen long enough to read (hub TRANSFER).

## THE FILES

| File | Read when |
|---|---|
| [method.md](method.md) | Before the first measure: the read order, every tool, noise floors, element types, the checks, the escape hatches |
| [programs.md](programs.md) | Before writing the spec: how each number goes into After Effects, Figma, Blender, Cavalry, Rive, Lottie, CSS and GSAP, with its proof level |
| [helper-brief.md](helper-brief.md) | Before handing a reference or a shot to a helper |
| [TESTS.md](TESTS.md) | When this skill changes |
| `tools/` | `setup_read.py` copies them into the job. Each file says its use in its first lines |

Tools (`T` = `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-motion/tools`): `motion_refs.py` (PULL), `setup_read.py` (frames, tools, venv), `clock.py`, `discover.py`, `measure.py`, `curves.py` (+ `translate.py`), `element.py`, `colour.py`, `text.py`, `stagger.py`, `texture.py`, `system.py`, `proof.py`, `selftest.py`, `mind.py`, `refit.py`, `mindtest.py` (MIND below). They reuse the REA tools (`common.py`, `fit.py`, `tmatch.py`, `photo_motion.py`) from `llllloc:task-rea-motion` by path, never a fork. `setup_read.py` builds the shared venv `~/.venvs/references-motion` once per Mac (Python 3.13, exact versions with hashes from `tools/requirements-lock.txt` through `lockvenv.py`; later runs skip it) and links it as `<work>/.venv`. Never `pip install` into it by hand: a bump goes through the weekly tool check. Also `brew install ffmpeg gallery-dl`.

## PULL (every motion round but a tiny edit)

The order and the `mix` trigger are owned by `llllloc:references-design` (PULL and MIX, his locked order of 10 Dec 2026). What differs for motion:
1. He dropped refs in this ask or thread: they are the whole set. No pull.
2. He dropped none: one run gets both, about 30 s:
   `~/.venvs/references-motion/bin/python -I "$T/motion_refs.py" --query "<3-6 motion words>" --atlas "<short words>" --out "<job>/*_CLAUDE/2_References/motion" --n 8`
   It searches Pinterest video pins (logged out, never his account) and his Atlas videos (`kind video`) at the same time, copies the best stream of each, proves it decodes clean, and writes `MOTION_refs.jpg`. Motion words a designer types: "kinetic typography grid", "ui micro interaction spring", "logo reveal mask", a studio name.
3. Pinterest leads, Atlas joins on a close match by eye. Skip AI video, template-shop promos and screen captures with a cursor wobble. Pick 3 to 6.
4. Fails: no video pins, a 403 or 429: one line, go on with Atlas. Atlas_Rust not reachable: `open -g -a Atlas_Rust` (search by tags: `atlas_refs.py` in `references-design/scripts`).

MIX on his word only (`mix` or `remix` at the start of his message on a motion job, never with a sound word: `references-design` MIX and its `trigger_test.py`):
- `mix`: read the ref he likes, name 3 to 5 traits by motion group (TIMING, EASING, CHOREOGRAPHY, TYPE BEHAVIOUR, COLOUR AND LIGHT, TEXTURE AND EFFECTS), then pull refs that COMBINE with them. Each trait gets one owner ref. Show the trait map before the build.
- `mix close`: refs in the SAME motion style. With refs he dropped, each direction takes ALL of one ref's system, never traits spread across refs.

## DEPTH (pick before measuring)

| Tier | For | Reads | Time |
|---|---|---|---|
| SKIM | every pulled ref | clock, discover, the 2 or 3 lead moves fitted, stagger of the lead group, texture quick read | about 3 to 5 min each, one helper per ref, all at once |
| FULL | his dropped refs, the 1 to 3 refs he picks, a `mix` owner | every element through `element.py`, `curves.py` per key, `text.py`, `colour.py`, `stagger.py`, `texture.py`, `system.py`, `proof.py` | one helper per shot, a busy shot by layer (REA split rule) |

A long video: read the part that carries the look (`setup_read.py --start --end`). The lead does the shared part first (setup, clock, cut list), then starts every helper in one tool block with [helper-brief.md](helper-brief.md).

## THE READ

Copy this checklist into the status list and tick it:

```
- [ ] 1 Setup: frames, tools, venv, cuts (setup_read.py)
- [ ] 2 Clock per shot and per element area (clock.py): rate, holds, rounding rule
- [ ] 3 Inventory: discover.py + text.py, every element with its role (lead, support, ambient)
- [ ] 4 Each element: its tracker (measure.py), every channel (element.py), every move fitted (curves.py)
- [ ] 5 Colour swaps (colour.py), stagger and choreography (stagger.py), texture and effects (texture.py)
- [ ] 6 Outside checks passed or the miss named (CHECK)
- [ ] 7 System (system.py) and the program numbers (programs.md)
- [ ] 8 Mind: mind.py, its rules checked against the read, MIND written in the sheet
- [ ] 9 Files written, research done, dossier and index updated
```

1. Setup. `python3 -I "$T/setup_read.py" <video> "<job>/*_CLAUDE/2_References/_batches/<source>/motion_read"`. Run every other tool from that folder with its `.venv/bin/python`.
2. Clock. `clock.py` on the whole frame, then `--box` on each lead element. On twos with mixed 1, 2, 3 gaps: fit that element with `curves.py --grid`. A screen recording has the recorder's rate and may be variable: say so, never read its gaps as timing.
3. Inventory. `discover.py` lists every changing area with its frames. `text.py` tracks every word. Open the crop sheets. Name each element, its type and its role.
4. Each element. Pick the tracker by type (method.md, TRACK). `element.py --follow` reads every channel along the track and lists every change event with its curve. A move whose fit error is over 8 percent of its travel has two phases: split it and fit each.
5. The relations. `colour.py` on each colour swap (space first, then easing). `stagger.py` on each group. `texture.py` for grain, light, ghosting, overlays, halftone, vignette and shutter.
6. Check (below). If a check fails, go back to step 4 for that element (the track), or to step 2 (the clock). Never refit to make a check pass.
7. System. `system.py` turns every move into the duration scale, families, enter against exit and the nearest system curve. Then translate each kept move with [programs.md](programs.md).
8. Mind. `mind.py --work <motion_read> [--spec <MOTION-SPEC>] [--roles roles.json] --name <ref> --out <job>/*_CLAUDE/2_References/<ref>/timeline`. Check each rule against what you saw (a wrong role or group: fix `roles.json`, run again), then copy `MIND_<ref>.md` into the sheet.

## MIND AND REFIT (method.md, MIND AND REFIT)

- `mind.py` writes `timeline/motion_profile_<ref>.json` and `MIND_<ref>.md`. Status per rule: `rule` (beats chance, p under 0.05, and a majority), `consistent` (3 or more cases, 75 percent agree, counter-cases named), `not testable` (too few), `follows the material` (never called a rule). Roles come from names, values and place, never from the curve.
- `refit.py <profile> --duration S --size WxH --fps N/D --count GROUP=N --layout layout.json`. Default `--timing hold`: move durations, curves, stagger gaps, overlaps and leads stay in ms, holds take the new time, shots keep their share, exits stay on the cut, positions keep their share of the axis, a left-to-right cascade in a portrait column runs top to bottom. Too short: moves speed up evenly, flagged when one frame covers over 40 percent of a move. `--timing scale` scales every time. Writes `refit_<name>.json` and `.csv` with every program's numbers and the three lists. Only fitted moves refit: stepped keys (tier B) are re-placed by hand.
- Same target gives back every key (0 f). `mindtest.py` after any change.

## CHECK (the outside proof, replaces the REA rebuild)

- Every lead move: `proof.py` draws the fitted value on every reference frame. Open the MP4: the line rides the element on every frame, or the miss is named with its frames.
- Every lead move: measure it a second way (another reference frame for `--ref`, the other edge, or `template` against `edges`). The two fits agree within their error, or the track is wrong.
- The clock: the per-sample steps of a clean move are even on the chosen grid.
- The tools: `python3 -I "$T/selftest.py" <scratch>` and `python3 -I "$T/mindtest.py" <scratch>` after any tool change. Known answers on a clean clip and a Pinterest-quality copy. Ground truth for a real reel: `MOTION-SPEC_reel.md` of the MOTION LIBRARY job (method.md, CHECK).

## OUTPUT (in the job, never in `llllloc/`)

- `<job>/*_CLAUDE/2_References/MOTION_<name>.md`: the read. Source and grade, clock, cut list, element inventory, per element the events table, the stagger and choreography, colour and light, texture and effects, THE SYSTEM, MIND (from `mind.py`), what makes it land (3 to 5 choices, each with its number), the checks, open unknowns.
- `<job>/*_CLAUDE/3_Design/MOTION-SPEC_<name>.md`: one row per kept move: `element | property | from | to | start frame | frames | ms | curve | fit error | tier`, with the program lines under it, and the tokens file `motion-tokens_<name>.json` beside it. Tiers: A fitted and checked, B stepped (keyed per sample), C not readable (why).
- Raw tracks, sheets and proof videos stay in `_batches/<source>/motion_read/tracks/`. Frames in `_batches/<source>/Claude screenshots/all/`, kept for good.
- Universal lessons go to the MOTION dossier (`llllloc:references`, THE DOSSIER): only what recurs across jobs.

## NOT A VIDEO

- A Lottie JSON: read it directly. `fr` fps, `ip` and `op` frames, each keyframe `t`, `s`, `e`, handles `o` (out of this key) and `i` (into the next), `h: 1` a hold. The handles are the cubic-bezier.
- A Rive file: no reader. Record it and read the video.
- A live site or app: `llllloc:references-code` reads the code's own numbers (`document.getAnimations()`, GSAP); this skill reads its recorded frames.
- An After Effects project he owns: `llllloc:tool-after-effects` reads the keys. Influence and speed convert with [programs.md](programs.md).

## RESEARCH (with `llllloc:task-research`)

The studio or designer and their stated process, the tool it was likely made in (from its tells: AE Posterize Time, Rive state machines, Lottie limits, GSAP SplitText), the device names (field swap, smear, shared axis, container transform, mask reveal), durable or trend, what breaks when copied. Cache: `llllloc/5_Research cache/jobs/motion/_TOPICS.md`, then the one topic file.

## HAND-OFF

`llllloc:task-motion` owns the house motion rules and builds from the spec. The program skill keys it: `llllloc:tool-after-effects`, `llllloc:tool-cavalry`, `llllloc:tool-motion-app`, `llllloc:tool-blender`, `llllloc:tool-figma`. A code job takes `motion-tokens_<name>.json`. `llllloc:task-prompt` VIDEO gets numbers and words only, never the clip as motion input (his rule, 10 Nov 2026). An exact copy is `llllloc:task-rea-motion`. A client's own assets go in as given; an outside reference gives its mechanism.

## THE REPLY

Line one in bold: what the motion system is, in one sentence with its key numbers. Then the strongest finding with its number and tool, the trait map or picks when PULL or MIX ran, what research added with links, the checks and their numbers, the misses, the file cards (`llllloc:task-sending-files`).

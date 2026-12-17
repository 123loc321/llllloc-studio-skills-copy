---
name: references-sound
description: 'Reads the sound of a video or audio reference (ad, brand film, trailer, reel, music video, track, mix) the way a music editor, a sound designer and a re-recording mixer would, so the music edit, the SFX and the mix can be rebuilt exactly: which songs and where each starts and ends, how the song was cut, looped, faded and switched (edit points to the millisecond on the bar grid), tempo, beats, sections, key, VO, music and effects stems with levels in LUFS, VO over music and ducking, every SFX hit with its class, layer stack and offset to the cut and beat, VO words and pace, loudness against delivery targets. Measured with BandIt Plus, Demucs, Beat This!, Shazam, Whisper and a known-answer self-test. Loads with llllloc:references and shares one timeline folder with references-edit, -motion and -color-grading. Use when he types its name, or when /llllloc:router picks it for a dropped video or audio whose sound he wants read, copied, matched or learned from.'
---

# llllloc:references-sound (rebuilt 12 Dec 2026, his words: "be more detail, analyze more in the detail of even the smallest point of the ref", "to be able to recreate the any type of video ref i gave you 100% down to the smallest detail")

A soundtrack is a set of decisions: which music, cut where, how loud against the voice, which hit on which frame, built from which layers. This skill measures each decision with a tool and writes a sound spec that `llllloc:task-sound-design` and Premiere can rebuild for new footage. Shared reference rules, the six passes and the dossier: `llllloc:references`.

## TOP RULES

1. Numbers, not words. "Music sits 6.7 dB under the VO, no ducking, cut on the downbeat of bar 9", never "the music is low". Every number carries its tool; `~` marks a number by ear, `unknown` a field nothing could read.
2. Split before you list. Layers come from stems (`stems.py`: speech, music, effects), never from the mix by ear alone. But a stem is an estimate: a quiet stem reads loud (bleed), and a hit on the beat often lands in the MUSIC stem. Levels come from `levels.py`, with the error bars in [method.md](method.md): on a real film a separated layer's level is off by about 1.2 dB (median; 3.5 dB at the 90th percentile).
3. Two trackers for tempo, every time. Beat This! and librosa must agree or sit at 2x / 0.5x; the octave call is printed. Beat-grid gaps (music drops out) are not tempo changes. Every flag in `beats.json` `confidence` goes into the reply: a flagged grid or key is never written as fact.
4. The edit map needs the original. With his licensed copy of the song, `edits.py --original` finds every cut, loop and switch to a few ms (selftest: 1 to 2 ms). Without it, only loops and grid breaks can be seen: say so. A repeated chorus is the same audio twice: an edit between two copies cannot be seen and changes nothing.
5. Hits are read against the picture. Sound uses references-edit's `cuts.json` (never re-detects cuts) and reports each hit's offset in ms and frames, sound early negative.
6. Stack counts are estimates. On clean effects the selftest counts 4 of 4 stacks; on a separated stem 0 to 1 of 4. Confirm hero hits by ear on the effects stem and say which counts are heard and which are measured.
7. Grade the source. His WAV or a client's stems: FULL. Any AAC or MP3 (web, Atlas, Pinterest): SKIM, highs and stereo detail are the codec's. Always read the decoded WAV with `av_offset_s`, never a raw stream time.
8. Privacy and licences: only the MUSIC stem goes to Shazam, never the VO or a client's unreleased audio. Essentia models, madmom models and the AcoustID free key are non-commercial: allowed (`llllloc:task-research` TOOL HUNT). Job material stays in the job (H10), never under `llllloc/`.
9. Never re-tune a threshold to make a read pass, never chase. A miss is named with its time and its cause.
10. Read the creator's mind, then copy or adapt (14 Dec 2026, his words: "dont just copy and paste 100% blindly, think about the mindset, the pattern ... and apply it to my work smoothly ... while preserving the original style, spirit"). Every FULL read ends with `sound_profile.py`: the music editor's, sound designer's and mixer's rules, each tested against chance on a fixed list (a rule needs p under 0.05 and 3 or more cases, else "follows the material"). A new job is built with `fit.py`: copy 100% by default, adapt only when the target differs (length, song, picture, VO) or an exact copy hurts the flow, and report COPIED, ADAPTED (the rule kept, and why) and DROPPED (why). STYLE: relations (VO over music, ducking, SFX per cut, edits on bars); CONTEXT stays his unless genre and tempo match: loudness target, song (hub TRANSFER).

## THE FILES

| File | Read when |
|---|---|
| [method.md](method.md) | Before the first measure: the pro checklist (22 fields), the timeline files and their schemas, every tool, error bars, licences, escape hatches, sources |
| [programs.md](programs.md) | Before writing the spec: how each number goes into Premiere, DaVinci Fairlight, Soundly, and a music or SFX prompt |
| [helper-brief.md](helper-brief.md) | Before handing a part (a song edit, an SFX pass, a VO pass) to a helper |
| [TESTS.md](TESTS.md) | When this skill changes |
| [NOTES.md](NOTES.md) | Before changing a tool: what changed and why, one line per change |
| `tools/` | Run from this folder with the shared venv. Each file says its use in its first lines |

Tools (`T` = `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-sound/tools`, `PY` = `$HOME/.venvs/references-sound/bin/python`): `setup_read.py` (venv, mix.wav), `loudness.py`, `stems.py`, `music.py`, `chords.py`, `songid.py`, `edits.py` (edit points and crossfades), `levels.py`, `space.py` (reverb, saturation), `sfx.py`, `vo.py`, `recreate.py`, `sound_profile.py` (the creator's rules), `fit.py` (the rules on a new job), `selftest.py`, `selftest_mind.py`, `common.py`. First run: `python3 -I "$T/setup_read.py" <video> <timeline>` builds the shared venv once per Mac (Python 3.12, exact versions with hashes from `tools/requirements-lock.txt` through `lockvenv.py`; later runs skip it) and downloads BandIt Plus (149 MB) to `~/.cache/references-sound/`. Never `pip install` into it by hand: a bump goes through the weekly tool check. Also `brew install ffmpeg`. The lock holds numpy scipy soundfile librosa pyloudnorm, torch, audio-separator, beat-this, shazamio, mlx-whisper, torchcodec, lv-chordia and the BandIt Plus needs. msclap (`sfx.py --clap`) has its own locked venv `~/.venvs/references-sound-clap` (`tools/clap/`, built on the first `--clap`), because it needs numpy below 2 and librosa below 0.11 (14 Dec 2026).

## THE SHARED TIMELINE

One folder per reference: `<job>/*_CLAUDE/2_References/<ref name>/timeline/`. On most video references four skills load together (edit, sound, colour, motion): edit writes `cuts.json` first, then sound, colour and motion run side by side. Sound writes `audio/mix.wav`, `audio/source.json`, `audio/stems/`, `beats.json`, `sections.json`, `loudness.json` and its reads in `audio/read/`. All sound times are seconds on the wav clock (`clock: "wav"`); wav time + `av_offset_s` = video time. Schemas: [method.md](method.md), THE SHARED TIMELINE. A file that exists is used, never remade; a missing one is made at its minimum and named.

## DEPTH (pick before measuring)

| Tier | For | Runs | Time (89 s clip, M3 Max) |
|---|---|---|---|
| SKIM | a pulled ref, a quick "what is this sound" | setup, loudness, stems, music, levels, sfx (no stacks named as fact) | not timed (the FULL run below minus the music stems, vo, songid) |
| FULL | his dropped refs, a ref to copy, a client job | all tools, `--music-stems`, `edits.py --original` when he has the song, `sfx.py --clap`, vo, songid, recreate, then the hero hits by ear | 8.9 min measured (89 s AAC clip) plus listening |

A long film: read the part that carries the sound (`--start --end`). Helpers take parts with [helper-brief.md](helper-brief.md): one for the song edit, one for SFX, one for VO and mix, all in one tool block after the shared setup and stems.

## THE READ

Copy this checklist into the status list and tick it:

```
- [ ] 1 Setup: mix.wav, source grade, venv (setup_read.py); cuts.json from references-edit if it exists
- [ ] 2 Loudness, tone, width of the mix (loudness.py), ffmpeg agrees
- [ ] 3 Stems (stems.py, --music-stems on FULL), null residual under -30 dB
- [ ] 4 Music: grid, sections, key (music.py on the music stem), song ID (songid.py), edit map (edits.py, --original when he has the song)
- [ ] 4b Chords (chords.py on the music stem)
- [ ] 5 Mix: level ladder and ducking (levels.py), loudness of each stem, reverb and saturation per layer (space.py)
- [ ] 6 SFX: events, classes, stacks, sync, on-beat sweeteners (sfx.py), hero hits checked by ear
- [ ] 7 VO: words, pace, tone (vo.py)
- [ ] 8 Creator mind: sound_profile.py, every test printed, the rules checked by ear and written as MIND in the sheet
- [ ] 9 Checks passed or the miss named (CHECK), research done, files written, dossier updated
```

1. Setup. `python3 -I "$T/setup_read.py" <video> "<job>/*_CLAUDE/2_References/<ref>/timeline" --full`. Then `cd "$T"` and run every tool with `$PY <tool>.py <timeline>`.
2. `loudness.py` on the mix, then `--file audio/stems/<stem>.wav --name <stem>` per stem after step 3.
3. `stems.py --music-stems`. A null residual over -30 dB: the split does not add up, say so and read layers by ear.
4. `music.py --file <timeline>/audio/stems/music.wav` (the mix when there is no VO). `songid.py`. `edits.py` (`--original <his copy>` per song found). Check: the two trackers agree or the octave call is right by ear (count 8 bars).
5. `chords.py`. `levels.py`: ladder, VO over music, music in gaps against under VO, ducking verdict. `space.py`: RT60, pre-delay and wet class per layer, clipping and the harmonic profile.
6. `sfx.py --clap`: the spotting table. Listen to every hero hit on the effects stem and the music stem around it; write what you hear beside the measured stack.
7. `vo.py` (`--lang` when not English).
8. `sound_profile.py <timeline> --name <name>` (`--original-timeline` when the original song was read: then the edit is stored in bars and section roles). Check each rule against what you heard, then write MIND in the sheet (CREATOR MIND below).
9. CHECK below. If a check fails, return to the step it belongs to (step 3 for the split, step 4 for the grid, step 6 for a hit), never refit to pass.

## CHECK (outside proof)

- Loudness: ffmpeg ebur128 agrees within 0.3 LU (printed by loudness.py).
- Split: null residual under -30 dB (stems.py). Levels: the self-test error bars (method.md, ERROR BARS) go beside every per-layer dB.
- Edit map: each edit point heard at its time (the jump is audible on the music stem), and with the original the kept runs line up to the sample.
- Rebuild: `recreate.py --stems audio/stems` (and `--truth <stems>` when the client sent stems): LUFS and 7-band differences printed.
- Tools: `$PY "$T/selftest.py" <scratch> --tier both` after any tool change: tier 1 prints SELFTEST PASS (17 checks), tier 2 prints the separation error bars. `$PY "$T/selftest_mind.py" <scratch>`: SELFTEST MIND PASS (refit returns the edit, new length and new song keep the rules, random hits give no rule).

## CREATOR MIND (`sound_profile.py`)

Writes `timeline/sound_profile_<name>.json` beside references-edit's `editor_profile_<name>.json`. MUSIC: songs and why (tempo against the cut rate, key, the lift's place in the runtime, energy per section), start and end habits, the edit in musical units, and the tests: edits leave and enter the original song on its downbeats and 4-bar phrases (binomial, its own grid), edits on the film's downbeats, edits and section changes on a picture cut (circular-shift test). SFX: hits on picture cuts (circular shift, 10,000 shifts), hits on beats, the offset to the cut, the share of cuts with a hit, whoosh lead, layers by class, silence before hits, risers into changes. MIX: integrated loudness, true peak, the loudness curve in tenths, VO over music, music in gaps, ducking. Gates: a flagged grid makes beat tests `~`; no VO means no SFX habits (the effects stem holds music); edits known only from Shazam are "not testable". Method and limits: [method.md](method.md), SOUND MIND AND FIT.

## APPLY TO A NEW JOB (`fit.py`)

`$PY "$T/fit.py" <sound_profile.json> --music <song> --length <s> --out <job>/*_CLAUDE/3_Design/<name>_sound_fit [--cuts <new cuts.json>]`. The song gets its own read; the reference's units are found again in it (same song and length = the same edit); the length is reached in whole bars (cut whole middle blocks, loop a vamp when short, keep the opening and ending); every edit lands on a downbeat with the reference's crossfade, the splice aligned by waveform within 20 ms. It renders `music_fit.wav`, writes `beats.json` and `sections.json` on the film clock for references-edit `fit.py --beats`, and a cue sheet (edits, hits on the new cuts, risers, silences, mix targets) with COPIED, ADAPTED and DROPPED. Self-check: length within one beat, every edit on a downbeat (30 ms).

## OUTPUT (in the job, never in `llllloc/`)

- `<job>/*_CLAUDE/2_References/SOUND_<name>.md`: the read, in the 22 fields of method.md's checklist: source and grade; MUSIC (songs, grid, shape, cut-down with every edit point, start, end, switches, hit points, genre and mood by ear); SFX (spotting table, families and density, stacks of the hero hits, sync, silences, sweeteners); MIX (loudness against targets, ladder, ducking, tone, space); VO; MIND (each rule with its test, the habits, what follows the material); what makes it land (3 to 5 choices, each with its number); checks; unknowns.
- `<job>/*_CLAUDE/3_Design/SOUND-SPEC_<name>.md`: the rebuild sheet: one row per music edit (`t | bar.beat | kind | crossfade | what hides it`), one row per SFX hit (`t | frame | class | layers with band and level | offset to cut | level vs music`), the level ladder in LUFS and dB, ducking settings, the delivery target, then the program lines from [programs.md](programs.md).
- `timeline/sound_profile_<name>.json` (the rules) and, on a new job, `<job>/*_CLAUDE/3_Design/<name>_sound_fit/` (music_fit.wav, beats.json, sections.json, CUE_<name>.md with the three lists).
- Raw reads stay in `timeline/audio/read/`, stems in `timeline/audio/stems/`, kept for good. Universal lessons go to the SOUND dossier (`llllloc:references`): only what recurs across jobs.

## RESEARCH (with `llllloc:task-research`)

The composer or music supervisor, the sound designer or mix house and their stated process; the song and its original (title, artist, label, licence route); the technique names (button, ring-out, pre-lap, riser into silence, suckback, braam, sub drop, sidechain pump); the delivery target of the medium; durable or trend; what breaks when copied (every cut gets a sound, risers bury the VO). Cache: `llllloc/5_Research cache/jobs/sound/_TOPICS.md`, then the one topic file (`reading-a-reference.md` for tools and accuracy).

## WHAT TRANSFERS, WHAT DOES NOT

Transfers: the edit logic (cut on downbeats, loop the 2-bar vamp under the VO, button on the last hit), the level ladder, the ducking settings, the spotting rule (what gets a hit and how early the whoosh starts), the stack recipe of a hit, the tempo against the cut rate, the tone balance, the loudness target. Does not: an outside track, its melody, its stems, its VO, a signature sound, unless he says so. A client's own music, VO and stems go in as given.

## HAND-OFF

`llllloc:task-sound-design` builds the palette and spots the new film from SOUND-SPEC; `llllloc:tool-soundly` finds each layer by class and band; `llllloc:tool-premiere-pro` places music edits, clip gains, keyframed ducks and crossfades ([programs.md](programs.md)). `llllloc:task-prompt` AUDIO writes music or SFX prompts from tempo, key, sections and stacks as intent, never a track or artist name. The cut is `llllloc:references-edit`; the grade `llllloc:references-color-grading`; the motion `llllloc:references-motion`.

## THE REPLY

Line one in bold: the sound in one sentence with its key numbers (songs, BPM, the VO-over-music dB, the hit count). Then the strongest finding with its number and tool, the edit map in one line, what research added with links, the checks and their numbers, the misses and unknowns, the file cards (`llllloc:task-sending-files`).

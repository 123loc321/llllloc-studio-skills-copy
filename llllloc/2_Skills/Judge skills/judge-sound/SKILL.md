---
name: judge-sound
description: "The sound judge of llllloc: checks SFX, VO, music and mixes before he hears them, the way a re-recording mixer and a dialogue editor would. Measured checks (loudness against the web or broadcast target, true peak, loudness range, clipping, silent stretches, phase and mono fold-down, 48 kHz, sound as long as the picture, and with stems the VO over music gap), his checklist, an open look layer by layer, then an ear pass beside his last approved mix. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on a sound design pass, a VO, a music edit or a mix, before he sees the result."
---

# llllloc:judge-sound (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the rendered mix (or the VO or SFX files), the VO and music stems when there are any, the script, his last approved mix, the delivery target (web or broadcast). The timeline mix cannot be measured without a render: no render, then the MEASURED part is UNKNOWN, named.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-sound/tools/sound_check.py" check <mix or file> [--vo <vo stem> --music <music stem>] [--spec target=web|ebu|atsc|netflix] --json <work folder>/Judge/R<n>_sound.json
```
- Always: SD-04 clipping (10 or more samples at full scale), SD-06 48 kHz (`sr=any` for a library file), SD-07 phase and mono fold-down on stereo (channels cancel on a phone), SD-10 a dead or lopsided channel, SD-08 the sound runs as long as the picture.
- A mix gets `target=`: SD-01 integrated loudness (web -14 +/- 1, EBU R128 -23 +/- 0.5, ATSC -24, Netflix -27, `lufs=` and `tol=` for a job's own number), SD-02 true peak (-1 dBTP, -2 for ATSC and Netflix), SD-03 loudness range (house bars: web 15 LU, broadcast 20 LU), SD-05 digital silences listed for the ear (a FAIL only past `silence=` seconds: his delivered films hold designed silent beats).
- With both stems: SD-09 the VO sits over the music during speech by 12 dB on web, 8 dB on broadcast (task-sound-design LEVELS). `gap=` changes it.
- A VO stem or a library sound: no `target=`. Loudness targets are for the mix. A VO file gets `kind=vo`: SD-11 one level across the lines (the loudest line at most 7 dB over the median line, 8 lines or more; it also runs on any `--vo` stem). His levelled VOs and voice stems measure 0.7 to 4.5 dB, a raw VO sent back as not levelled 10.6 to 13.1 dB.
- A new version of a job sits within 1 LU of his last approved version of that job, unless the music or mix was replaced on purpose: `lufs=<that number> tol=1` (his words on a version that lost his mixer: "I want the same setting to be applied to V2"). His delivered work sits from -11 to -22.5 LUFS by job; the target of a job's first version stays as above until he decides.
- The words: a transcript cannot judge a voice line. Whisper misheard his approved take as badly as the rejected one. `references-sound/tools/vo.py` gives word times as a map for the ear pass only.

## 2. OPEN LOOK (sound)
No fixed list. The parts are the layers (VO, music, SFX families, ambience) and the moments (each VO line, each hero hit, each gap, the last 3 s). For each part note its level against the others and its place against the picture and the beat. Then name what stands out: a line louder or duller than the others, a hit that lands late or early, one whoosh repeated, a sound on a cut with no visible move, music that swells under a word, a silence that feels like a dropout, hiss, hum or clicks under the voice, a level jump at an edit, the logo stacked with more than two hits. With stems, `references-sound/tools/levels.py` measures the ladder and the ducking per phrase.

## 3. EYE PASS (for sound, an ear pass)
On headphones, then on a laptop or phone speaker, then in mono. As a top re-recording mixer, with no checklist: every word clear and said right (brand names and his key words above all), one voice across lines, the music under the voice and back up in the gaps, hits that feel the picture, the biggest moment the loudest, a real drop before it. Then check against his last approved mix or take that nothing he liked is lost.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| loudness, true peak, clipping | `llllloc:task-sound-design` step 7 MIX: the master limiter and the levels |
| VO buried, music fights the voice | `llllloc:task-sound-design` LEVELS and Ducking |
| a word said wrong, the voice changes | regenerate the line from the same voice and settings, the whole sentence in one take |
| too many hits, logo stacked | `llllloc:task-sound-design` SPOTTING, one sound per hero moment |
| wrong file or place in Premiere | `llllloc:task-sound-design` step 5 PLACE, `premiere-mechanics.md` |
| 44.1 kHz, sound shorter than the picture | the export settings, `llllloc:tool-premiere-pro` |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/sound.md`: 17 cases from his past jobs (14 Dec 2026). Measured faults caught: a raw VO sent back as not levelled (SD-11), a new version that lost his mixer chain (SD-01 with the job's `lufs=`), a hot mix he said must not clip (SD-04). Two rejected takes say a word wrong ("nove", a brand name): no measured fault, the ear pass must catch them (SN-01). Run `golden.py sound` after any change here.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

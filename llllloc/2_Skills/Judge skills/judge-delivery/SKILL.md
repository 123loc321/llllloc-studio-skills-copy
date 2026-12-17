---
name: judge-delivery
description: "The delivery judge of llllloc: checks every file sent to him, and every stock or web pull, before he sees it, the way a post-production QC desk would. Measured checks on a file or a whole folder (his house names, MP4 not MOV unless he asked for ProRes or alpha, a codec Premiere and the Finder preview open, faststart, size and frame rate against the brief, AAC 48 kHz from his render preset, nothing over-sized, the file plays to the end, the file in its final Mac folder and never in a temp, Downloads or _DELETE path, no MOV left beside its MP4), his checklist (file card plus path, renders raw, old versions kept, stock 1080p with no watermark), then an eye pass on what the numbers cannot see. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on any job that ships a file to his Mac or pulls stock or web footage, before he sees the result."
---

# llllloc:judge-delivery (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs on every job that ships a file: LIGHT jobs run section 1 themselves, FULL jobs in the fresh judge helper. Inputs: the files or their folder, the brief's spec (size, frame rate, ProRes or alpha asked), and the reply that sends them.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-delivery/tools/delivery_check.py" check <file or folder> [--spec size=1920x1080 fps=25] --json <work folder>/Judge/R<n>_delivery.json
```
A folder: every file in it and below, except `_DELETE` and `OLD VERSIONS`. The kind comes from the folder, or `--spec kind=render|stock|download`.
- DL-01 house name: `4_RENDERS` final `YYMMDD_<Client>_<Project>_<Video>_V<n>` (a `CLIENT DELIVERY` folder keeps the client's names), stock `B<nn>_<what>_<Source>_<id>`. Never final_final, copy, untitled, Sequence 01. The `*From Claude` pattern `Claude_<Client>_<Project>_<KIND>_V<n>` is a note for the open look: half his real exports differ.
- DL-02 MP4, not MOV. MOV passes only with an alpha picture, or `codec=prores` or `alpha=yes` in the spec.
- DL-03 a codec he can import and preview: H.264 8-bit 4:2:0, HEVC tagged hvc1, ProRes when asked. VP9 and AV1 fail.
- DL-04 faststart (moov before mdat) on an H.264 or HEVC render.
- DL-05 size against the spec, even, never 1088, square pixels (`setsar=1` on Claude's exports, 1% slack on downloads). Stock: short side 1080 or more.
- DL-06 frame rate against the spec, always constant.
- DL-07 sound of a render: AAC 48 kHz stereo, his `normal.epr` preset. A WAV stem at 48 kHz. `audio=yes` fails a render with no sound.
- DL-08 place: never a temp, scratchpad, Trash, Downloads, `_DELETE` or `OLD VERSIONS` path. No loose file in `*From Claude` or the `*_CLAUDE` root. `4_RENDERS` holds videos and their stems only.
- DL-09 not over-sized: 60 Mbps per 1080p area (`max_mbps=`). His preset targets 20.
- DL-10 plays to the end: the first and the last second decode with no error.
- DL-11 a folder: no MOV left beside its MP4 copy.
- DL-12 a render ships raw: a name with Trim, Blur or Crop is an edited copy he did not ask for. `edit=yes` when he asked.
- A stock pull (`llllloc:task-stock-sourcing`): `kind=stock` on its STOCK folder, then its `qc.sh` 3-frame sheet goes to the eye pass.

## 2. OPEN LOOK (delivery)
The parts of a delivery are its files, and the reply that sends them. Line them up as a table: name, folder, kind, codec, size, length, rate, bitrate, sound. Name whatever stands apart from the rest of the set: one file at another size or rate, one name that breaks the pattern of its siblings, a version number that skips or goes back, a file much bigger or shorter than its brothers, a file the reply names that is not on disk, a file on disk the reply never names.

## 3. EYE PASS
Open each file the way he will: the card's Show in Finder, the Finder preview, and Premiere import for video. With no checklist, write what a post-production coordinator would name: a watermark or burned-in text, a stock clip with the wrong people or place, a render that was trimmed or blurred when he did not ask, a wrong version sent, a missing file card or path in the reply. Pairwise against his last approved delivery of the job for names pattern, settings and folder only: a floor, not the quality bar (hub GOLDEN SET). Judge twice with the order swapped.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| name, folder, loose file | `llllloc:task-files-organize` (THE RENDER RULE, the from Claude rule) |
| MOV, ProRes, codec, faststart, sound, bitrate | re-export with his preset (`llllloc:tool-premiere-pro` RENDER PRESET) or ffmpeg H.264 crf 14, `-movflags +faststart` |
| a web or stock file that will not open | `task-files-organize/get_video.sh`, `task-stock-sourcing/scripts/dl.sh` |
| stock under 1080p, watermark, wrong people | `llllloc:task-stock-sourcing` steps 5 and 6 |
| no file card, no path | `llllloc:task-sending-files` THE THREE STEPS |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/delivery.md`: his client-confirmed render and the fixed reference download pass, the VP9 download he could not open, a ProRes MOV export he asked to make MP4, and the trimmed and blurred copies of a render he did not ask for fail; five of his posted or kept renders pass. Run `golden.py delivery` after any change here.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

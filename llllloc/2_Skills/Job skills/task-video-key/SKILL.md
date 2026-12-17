---
name: task-video-key
description: Keys the background out of a video clip on Comfy Cloud and gives a transparent ProRes 4444 MOV, a black-and-white matte MP4 and a green check MP4, at the clip's own size, frame rate and frame count. Default is LTX Video AlphaGen, the best of 7 ways tested on 7 Dec 2026, which keeps everything in front; clips over 10 seconds run in parts and are joined. SAM 3.1 + SDMatte is the second mode, for when only the people or things named in words must stay. Use when he says key out, remove or cut out the background of a video, clip, shot or footage, rotoscope, roto, matte, alpha or green screen on a clip. Runs when he types its name, or when /llllloc:router picks it for one of those asks on a video. Not for a still picture (llllloc:task-bg-remove). Never overwrites.
---

# llllloc:task-video-key (V1, 7 Dec 2026)

## TOP RULES

1. LTX FIRST (his pick, 7 Dec 2026: "Yes, build it" after the LTX test). LTX AlphaGen won on all 4 test clips: hair, swing ropes, a CG kart with sparks, a diver's hoses, and it holds steady frame to frame. It keeps EVERYTHING in front of the background, so a crowd, a prop or a second person stays too.
2. SAM 3.1 ONLY TO CHOOSE. When only some people or things must stay ("only the man on the left"), use `--mode sam3 --words "man, swing"`, one word group per part kept. Run `--seed-only` first, look at the seed PNG, then the full run with the same `--name`: it keeps that seed. A wrong seed is a wrong whole clip. Tested 7 Dec 2026: "man" kept the dad and left the girl in front of him out.
3. ONE SCRIPT: `video_key.py` in this folder, run with `~/ComfyUI-Installs/loc/ComfyUI/.venv/bin/python -I`. Its graphs and numbers are the tested ones. Never rebuild them by hand.
4. PAID RUN = AUTO RUN (`llllloc:tool-comfyui` rule 3). Say the price in one line, then run. LTX bills every STARTED second: 30.17 credits a second at 1080x1920, so 1.5 s costs 2 s. The script cuts parts in whole seconds and prints `ltx_billed_seconds`. SAM 3.1 costs about 17 to 25 credits a run. A stopped or timed-out run: never start again, use `--resume <id,id>` with the ids it printed, in order. It reuses those parts and starts only the parts after them.
5. NEVER OVERWRITE. The script refuses a name already in the folder: pick a new `--name` (V2, V3).
6. MatAnyone2 (local, `llllloc/4_Lessons/Programs/ComfyUI/matanyone2-mac.md`) has a non-commercial license (allowed, 14 Dec 2026). It stays a manual third choice, under the tested default, and never in this script.

## STEPS

```
- [ ] 1 Clip found, mode picked
- [ ] 2 Price said, run started
- [ ] 3 Frame count and contact sheet checked
- [ ] 4 Test notes and file card
```

1. Use the biggest original of the clip on the Mac, never a chat copy. LTX takes up to 3840x2160. SAM 3.1 was tested up to 72 frames, and the script refuses more than 300: cut a longer clip into parts first. Outputs go to `<project>/1_VISUAL ASSET/From Comfy UI/Video Keying/<LTX or SAM3>/` (`llllloc:tool-comfyui` RENDERS).
2. Run:
   ```
   ~/ComfyUI-Installs/loc/ComfyUI/.venv/bin/python -I video_key.py "<clip>" --out "<folder>" --name V1 --panel "<Client>/<Job>/Video Keying"
   ```
   Add `--mode sam3 --words "..."` for rule 2. The workflow files land in `<folder>/_workflows/`, and `--panel` puts the first part in his Workflows panel.
3. The last line is JSON. `llllloc:judge-image` checks frames and alpha and opens `_check.jpg`. A miss: LTX keeps too much, switch to SAM 3.1 with words. SAM 3.1 loses a part: add its word, rerun under a new name. Any miss: go back to step 2.
4. Write time, credits and a short read in the job's test notes. Send the alpha MOV as a file card with its Mac path (`llllloc:task-sending-files`).

## OUTPUT

`<clip>_KEY_<name>_<LTX|SAM3>_alpha.mov` (ProRes 4444 with alpha, for Premiere and After Effects), `_matte.mp4` (white = kept), `_green.mp4` (to look at), `_check.jpg`, plus `_seed.png` in SAM 3.1 mode. Same size, frame rate and frame count as the clip, Rec. 709 tags. The clip's sound is not copied.

## SETUP AND TRAPS

- Needs comfy-cli signed in to his PRO Comfy Cloud account (`llllloc:tool-comfyui` rule 5), ffmpeg from Homebrew, and the loc ComfyUI venv with numpy and OpenCV (missing: `~/ComfyUI-Installs/loc/ComfyUI/.venv/bin/pip install numpy opencv-python`). Free check after any change: `video_key.py --self-test`. After a change to this skill, the four prompts in `TESTS.md` must still route here (three) and away (one).
- LTX returns two videos: the input copy and the matte. The script reads only the save node "3", so this never mixes up.
- LTX AlphaGen takes no words and at most 10 s per run (tested 7 Dec 2026). Its API terms were not read: check them before a client delivery that names the method.
- Test record: the four projects' `TEST NOTES.md` and `llllloc/5_Research cache/platforms/comfyui/cloud-and-cli.md`.

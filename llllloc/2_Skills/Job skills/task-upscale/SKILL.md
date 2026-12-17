---
name: task-upscale
description: Upscales a picture to 4K the way he approved on 14 Nov 2026 - SeedVR2 7B enlarge, then a Z-Image tiled refine at 15 percent, run on Comfy Cloud by one script, then a face and logo check against the original. Use when he says upscale, enlarge, make it 4K, more resolution or add real detail on a picture, a frame or a still. It runs when he types its name, or when /llllloc:router picks it because he asks to upscale, enlarge, make 4K or add real detail to a picture, a frame or a still. Not for video, not for a new image generation, and not for a 4K re-render of a Magnific frame he asks for by name (llllloc:tool-magnific RULE 10).
---

# llllloc:task-upscale (V1, 14 Nov 2026)

His words, 14 Nov 2026: "i like this method best, 15%, let's create a skill for this call upscale, so when ever i ask you to upscale any pic, you will do this". He picked it after a test of 10 results on one picture.

## TOP RULES

1. ONE METHOD, ONE SCRIPT. Every upscale runs `upscale.py` in this skill's Mac folder. It enlarges with SeedVR2 7B, cuts the picture in 4 tiles, lets Z-Image Turbo repaint each tile at 15 percent with a caption per tile, blends them, and matches the colour to the input. Never rebuild the graph by hand and never swap a model: the result he approved came from these exact settings.
2. 15 PERCENT IS THE DEFAULT. Another strength only on his word for that picture. Why: at 33 percent the same method changed eye colour, teeth and a logo emblem (his test, 14 Nov 2026).
3. IT SPENDS COMFY CREDITS AND RUNS AT ONCE. About 40 credits per picture (0.20 USD), 1 to 4 minutes. His ask is the yes (`llllloc:tool-comfyui` rule 3). Say the cost in the report line. Nothing is installed.
4. NEVER OVERWRITE. Both scripts refuse an existing output name. The raw upscale is always kept. A fixed text area (step 4b) is a second file beside it.
5. CHECK BEFORE YOU DELIVER (step 4). This method repaints a little, so small text and faces can drift. A drift he was not told about is the failure this skill exists to stop.

## STEPS

Copy into the status checklist and tick:

```
- [ ] 1 Picture found on the Mac, output folder chosen
- [ ] 2 Script run, JSON line read
- [ ] 3 Output exists at the size the script printed
- [ ] 4 Faces, text and logos compared with the input
- [ ] 5 File card, Mac path, one report line
```

1. The picture and the folder.
   - A picture pasted in the chat sits in a temporary folder: copy it into the output folder first, under a clear name. That file is the source: never swap it for a board render with a similar name (28 Nov 2026).
   - A project picture: output goes to `<project>/1_VISUAL ASSET/From Comfy UI/Upscale/Z-Image/` (path from the project map, never guessed).
   - No project: a folder `Upscaled` beside the source picture. A pasted picture with no project: `~/Downloads/Upscaled/`.
   - Ask for the full-size file when he pasted a small chat copy of a client frame and the original is not on the Mac path he gave. One line, then run on what he gave if he says so.
2. Run it (Bash, in the foreground up to 10 minutes, else in the background):
   `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/task-upscale/upscale.py" "<picture>" --out "<folder>"`
   The long side becomes 3840 px. `--long <n>` sets a smaller size. `--denoise 0.15` is the strength (rule 2). `--dry-run` prints the sizes and spends nothing.
   The last line is JSON: `output`, `size`, `seconds`, `credits_spent`. An error line names the cause. "run started: <id>" followed by a failure means a paid run exists: do not start a second one, fetch it with `comfy --where cloud jobs wait <id>` and `comfy --where cloud download <id> -o <folder>`.
3. `ls` the output. Missing: read the error, fix the cause, go back to step 2 once. A second failure: stop and tell him.
4. The check: `llllloc:judge-image` with `--ref <input> --spec mode=upscale`, a `--box` per face and logo, and `--sheet`. A changed face on a client frame: say so first, offer the faithful route (WHEN THIS METHOD IS WRONG).
4b. Text or a logo came out wrong (his word, 14 Nov 2026: mask the correct logo onto the upscaled picture): fix it without asking, with
   `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/task-upscale/fix_area.py" "<original>" "<upscaled>" --box x,y,w,h --rotate <0|90|180|270>`
   `--box` is the label or logo area in pixels of the ORIGINAL. `--rotate` is the turn, clockwise, that makes its text read upright (180 for upside-down text): the enlarger keeps upright text and breaks turned text. It writes `<upscaled>_fixed.png`, costs about 2 credits. Then look at the fixed area at full size: every letter right, no visible edge. Not right: adjust the box or the turn and run again with a new `--out` name. Deliver the fixed file and say what was fixed. Use it only for text and logos, never for a face: a face he wants back is his call.
5. Deliver with `llllloc:task-sending-files`: the file card, the Mac path, then one line: size in and out, strength, seconds, credits, and what the check found.

## WHEN THIS METHOD IS WRONG

- The picture must not change at all (an approved client frame with a logo or small text): use a faithful 2x instead and say why. From his test: Magnific Precision V2 Photo 2x (sharpness 5, grain 8, ultra detail 5) or Topaz Wonder 3.5 low on Comfy Cloud. Never Magnific Skin Enhancer on a frame with a logo: it destroyed one.
- 8K: not built. The largest tested size is 3840 px on the long side. Say so.
- Video: not this skill.

## LIMITS AND FACTS

- Comfy Cloud PRO account needed (the script checks). "NOT SIGNED IN": the sign-in is his. Ask him to sign in (the comfy-mcp `auth_login` link, opened in Ego Lite), then run again. Never start a second paid run to get past it. The reference graph sits in his panel: `llllloc/Upscale/Z-Image/Upscale_ZImage-Refine15_V1`. The script builds the same graph for any picture size.
- Models, all on Comfy Cloud: `seedvr2_ema_7b_fp16`, `z_image_turbo_bf16`, `Z-Image-Turbo-Fun-Controlnet-Union-2.1-2601-8steps`, `Qwen3-VL-8B-Instruct`. A model missing after a Comfy update: the script stops at "workflow not valid" and names it. Do not substitute: tell him.
- The caption instructions are `caption_prompt.txt`, word for word from the workflow he picked. Do not edit them without his word.
- The test behind this skill, with every compared tool: `llllloc/4_Lessons/Programs/ComfyUI/Upscaler test 2026-11-14/RESULTS.md`. A failed run, or Comfy Cloud down: `llllloc/4_Lessons/Programs/ComfyUI/upscale-traps.md`. Research: `llllloc/5_Research cache/platforms/upscalers.md`.

## FILES

| File | What it is | When |
|---|---|---|
| `upscale.py` | The whole method as one command. Run it, do not read it. | Step 2 |
| `fix_area.py` | Puts one area of the original back onto the upscaled picture, enlarged upright, with a soft edge. Run it, do not read it. | Step 4b |
| `caption_prompt.txt` | The caption instructions the script sends | never edited |
| `TESTS.md` | Test prompts for this skill | on a change |
| `NOTES.md` | One line per change to this skill | on a change |

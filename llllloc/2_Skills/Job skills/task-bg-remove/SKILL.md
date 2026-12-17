---
name: task-bg-remove
description: Removes the background of a picture, or cuts one named part out of it (a person, a kid, hair, an object, a prop), as a transparent PNG at the exact frame size of the input picture, with the part in its original place. AlphaAnything on Comfy Cloud makes the soft edges and hair, then the original pixels go back inside, so faces and text do not change. Use when he says bg remove, remove the background, cut out, cutout, isolate, extract this part, or transparent PNG. Runs when he types its name, or when /llllloc:router picks it for one of those asks on a picture, a frame or a still. Not for video, not for a Magnific board node he asks to run there (llllloc:tool-magnific), and not for a Figma cutout with a video placeholder (llllloc:tool-figma). Never crops, never resizes, never overwrites.
---

# llllloc:task-bg-remove (V1, 29 Nov 2026)

## TOP RULES

1. ORIGINAL FRAME SIZE, ALWAYS (his words, 29 Nov 2026: "always cut things in on the original frame size of the input image"). The PNG has the same width and height as the input, and the part sits in the same place. Never trim to the part. Use the biggest original on the Mac, never a small chat copy or a resized upload copy of it.
2. ONE METHOD, ONE SCRIPT: `bg_remove.py` in this folder. Never rebuild the graph by hand or change its settings: they are the ones tested on a client on 29 Nov 2026.
3. ONE RUN PER PART. It spends about $0.09 and runs at once, his ask is the yes (`llllloc:tool-comfyui` rule 3). Never start a second run to get past an error: use `--resume <id>`.
4. NEVER OVERWRITE. The script refuses an existing name. A new try gets a new `--name` (`girl-v2`).
5. A cutout he was not warned about is a failure: step 4 runs before delivery.

## STEPS

```
- [ ] 1 Picture found, output folder chosen, picture opened and looked at
- [ ] 2 The part written in words
- [ ] 3 Script run, JSON line read
- [ ] 4 Cutout checked on a solid color against the original
- [ ] 5 File card, Mac path, one report line
```

1. Output folder. A project picture: `<project>/1_VISUAL ASSET/From Comfy UI/BG Remove/` (project path from the map). No project: `BG Remove` beside the picture. A pasted picture: copy it there first. Make the folder if it is not there.
2. Write the part. He named no part: cut the main subject. Say what it is, where it is, its color and clothes, "every loose thin strand of hair" for people, then "without <the things that touch it>". Name nothing else. A thing named only as a place comes along too (the word "table" pulled the table in).
3. Run it. It can take 10 minutes with a wait in line, so run it in the background:
   `~/ComfyUI-Installs/loc/ComfyUI/.venv/bin/python "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/task-bg-remove/bg_remove.py" "<picture>" "<the part>" --name <short> --out "<folder>"`
   Several parts: start up to 4 at once. The last line is JSON. "run started: <id>" followed by an error means the run is paid: the same command with `--resume <id>`.
   "the cutout is empty": the words missed. Rewrite them, go back to step 2, once.
4. Check: `llllloc:judge-image` with `--ref <picture> --spec mode=cutout` (size, alpha, halo, redrawn share). A wrong part or an extra thing: back to step 2, once. Still wrong: deliver, and say what is wrong.
5. Deliver with `llllloc:task-sending-files`: card, path, then one line: size, seconds, dollars, what the check found.

## WHAT IT IS GOOD AND BAD AT

- Good: people, hair, clothes, props, and rebuilding what is hidden behind something.
- Weak: clear glass and water come out gray and grainy, steam and smoke come out thin. Say it before the run.
- Edges come from a 1 megapixel render, enlarged: on an 8K frame the thinnest hairs are softer and a backlit edge can keep a thin light line. Look for it in step 4.
- Not working: an empty background with the subject removed. It came back empty. Say so, do not run it.

## LIMITS AND FACTS

- Packages (torch, opencv-python, numpy, pillow, safetensors, comfy) come with the `loc` ComfyUI install: run the script with its python, install nothing.
- Needs: Comfy Cloud PRO, the add-on `WLuLi__AlphaAnything__pytorch_lora_weights.safetensors` in his cloud model library, the `loc` ComfyUI install, and on the Mac `~/ComfyUI-Shared/models/vae/qwen_image_vae.safetensors` and `~/ComfyUI-Shared/models/alphaanything/qwen_image_edit_2511_i2rgba/`. One missing: the script names it. Get it from huggingface.co/WLuLi/AlphaAnything or Comfy-Org/Qwen-Image on his yes.
- `comfy workflow validate` says the add-on is unknown. The run works anyway.
- "NOT SIGNED IN": the sign-in is his (`llllloc:tool-comfyui`).
- Licenses: code and Qwen base Apache 2.0. Its FLUX.2 add-on is non-commercial: allowed, used only if it tests better.
- Research: `llllloc/5_Research cache/platforms/alphaanything.md`.

## FILES

| File | What it is | When |
|---|---|---|
| `bg_remove.py` | The whole method. Run it, do not read it. `--self-test` is free. | Step 3 |
| `alpha_branch.py` | Transparency decoder, outside code (Apache 2.0) | never edited |
| `TESTS.md`, `NOTES.md` | Test prompts, one line per change | on a change |

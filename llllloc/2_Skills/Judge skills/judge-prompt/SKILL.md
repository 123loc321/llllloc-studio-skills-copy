---
name: judge-prompt
description: "The prompt judge of llllloc: checks an image or video prompt for an AI model (Magnific, Seedance, Nano Banana, GPT Image, Seedream, Kling and others) before it runs or he sees it, the way a senior AI director and prompt lead would. Measured checks on the prompt text or deck (name, version, model token, length, camera recipe, gear line and effect words, missing teeth, video motion reference, tag shape, filler words, self-contained, drift from his approved prompt, the deck gate), his checklist, then an eye pass against his note, the plates and his last approved prompt. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on a job that writes or revises an AI image or video prompt, before he sees the result."
---

# llllloc:judge-prompt (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the prompts (the chat code blocks saved as a `.txt` or `.md`, a prompt file of the job, or the deck `.html`), his note word for word, the platform, the plates, and his last approved prompt for the same shot.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-prompt/tools/prompt_check.py" check <prompts> [--ref <approved prompt>] [--spec platform=magnific delivery=chat ...] --json <work folder>/Judge/R<n>_prompt.json
```
- PR-01 the name is line 1. PR-02 every name once. PR-03 no count, colour or camera setting in a name. PR-04 the model token is in the name.
- PR-05 a video prompt stays under 5,000 characters. PR-06 chat code-block lines are 72 characters or fewer (`delivery=chat`).
- PR-07 an image prompt carries the camera recipe: body, lens in mm, stop, film stock. PR-08 a video prompt closes with the gear line, then at least 3 effect words (not an edit run, `-EDIT` in the name: it keeps its clip's camera).
- PR-09 no missing teeth asked for. A small natural gap is fine. `teeth=allow` only on his word in this job.
- PR-10 no past render or other clip as a motion reference. `video_ref=blockout` or `video_ref=same-shot-draft` only on his word.
- PR-11 one tag shape for the platform, and no "reference image 2" prose. PR-12 no filler: epic, masterpiece, 8k, cinematic. PR-13 self-contained, never "same as V2". PR-14 the unwanted text is named.
- PR-15 two models with the same body fail. PR-16 with `--ref`: the name is kept, the version goes up, and at least half of the approved sentences stay (`keep=0.5`).
- A deck: DK-01 runs the task-prompt deck gate, `Job skills/task-prompt/scripts/test-deck.py`, through playwright 1.66.0. UNKNOWN when playwright or its browser is missing: then look at the deck in the browser pane. DK-02 every card class sits in the shell CSS or the starter.
- `kind=image|video` when a name has no model token. `mode=edit` for an image edit (no recipe needed). `date=YYYY-MM-DD` skips rules newer than an old prompt.

## 2. OPEN LOOK (prompt)
The parts are the prompt's own blocks: each plate line (which tag, what to take, what not to take), the subject, the action beats in order, the geometry, the light, the camera block, the negatives. Do this for each model's version and each shot of a shotlist. Measure each part against the rest and against his note. Name any part that stands out:
- a block written twice, or a plate described in words (the section 5 count)
- a beat with no order or time, a side named from the screen, a vague count
- one model's prompt that drifted from the content locked for all models
- a shot that breaks continuity with the shots beside it
- a line his note did not ask for, in a revision

## 3. EYE PASS
Read the prompt beside his note, the plates at full size and his last approved prompt. With no checklist, write every fault a top AI director would name. Does it ask for what his note asked, and only that? Will the model read each plate the right way? Will a known weak spot of this model (hands, teeth, text, scale, speed) be hit? Does every number in a deck SPEC (a VO, a scene, a line) come from the project's current list? Then: does it do what his note asked, and keep what he liked in his last approved prompt? The rendered picture or clip goes to `llllloc:judge-image`.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| name, version, model token | task-prompt section 7 NAMES |
| camera recipe, camera block, filler | task-prompt section 3 WRITE |
| missing teeth, motion reference | rewrite the person line, or drop the video input (his memory rules) |
| tag shape, plate described in words | task-prompt sections 5 and 6 (`references/attached-references-and-tags.md`) |
| same body on two models | section 3 ONE MODEL, ONE PROMPT |
| drift from the approved prompt | start again from the approved prompt and change only his note |
| deck gate, unknown class | task-prompt `references/deck.md` steps 3 and 4 |
| no research line this turn | task-prompt section 0 |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/prompt.md`: his camera word tests (the image pair and the four video arms, he picked D), his preferred tunnel frame, a missing-tooth sheet prompt he turned down, a video run fed a past render as motion reference, a revision that drifted from his v1, one prompt shared by three models, and his approved Seedance prompts. Run `golden.py prompt` after any change here or to `prompt_check.py`.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

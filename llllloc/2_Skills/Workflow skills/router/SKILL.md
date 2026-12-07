---
name: router
description: "Skill router for llllloc. Use when any message arrives in the llllloc Project or in a Code tab session in his brain folder (Desktop/Claude), tagged /llllloc:router or not."
---

# llllloc:router

## STEP 1 — THE TASK KIND AND ITS PROJECT SKILL
A project skill loads once per thread. A second kind adds its own.

| The message | Kind | Project skill |
|---|---|---|
| Names a project, a client, a film, a design, a prompt, slides | Creative job | `llllloc:project-creatives` |
| Names a plugin, panel, app, extension, website, script, or code Claude writes | Code job | `llllloc:project-code` + `ponytail:ponytail` + `agent-skills:using-agent-skills`, always (19 Oct 2026) |
| A rule, a skill, the setup, this project | Workflow ask | `llllloc:project-workflow` |
| Any kind, when a file ships to his Mac | Delivery | `llllloc:task-sending-files` |
| A question, a chat | Chat | none |

## STEP 2 — THE JOB SKILLS
| The request | Load |
|---|---|
| Art direction: brief, concepts, territories, treatment, brand | `llllloc:task-art-direction` |
| Image: a design system, or a design or motion job with a picked direction and none yet (exploring skips it, 22 Oct 2026) | `llllloc:task-design-system` first |
| Image: layout, slides, poster, key visual, board, UI | `llllloc:task-design` |
| Image: a prompt for any AI model, or an image render on Magnific | `llllloc:task-prompt` + `llllloc:task-research`, plus, on a film or drama job only, `visual-skills:video` for a video prompt or `visual-skills:image` for an image prompt (3 Dec 2026) |
| Words: a hook, a video script, VO text, a caption, a flop review, learning from creators' scripts (24 Nov 2026) | English: `llllloc:task-script-en`, Vietnamese: `llllloc:task-script-vn`, both languages: both, no language named: the language of his message, + `llllloc:task-research` |
| Words: a short film, branded film, drama series or episode, screenplay or stage play: idea, structure, scenes, dialogue (3 Dec 2026) | `llllloc:task-script-en` (or `-vn`) + `screenwriting:sw-workflow`, which names the other `screenwriting:` skill each stage needs + `llllloc:task-research` |
| Video: a director's plan for a film or AI drama: shot list, blocking, storyboard, previs, continuity (3 Dec 2026) | `cinematic-director:cinematic-director`, with `llllloc:task-prompt` when it ends in prompts |
| Video: motion, a film note, MOTION film sound | `llllloc:task-motion` |
| Video: Premiere Pro edit | `llllloc:tool-premiere-pro` |
| Video: DaVinci Resolve (media pool, timelines, a grade inside Resolve with `llllloc:task-colorist`) (25 Oct 2026) | `llllloc:tool-davinci-resolve` |
| Video: FilmCraft (project bins, sequences, an edit or render inside FilmCraft) (26 Oct 2026) | `llllloc:tool-filmcraft` |
| Video: grade, color correct, shot match, LUT, a look, his COLOR app (21 Oct 2026) | `llllloc:task-colorist` |
| Video: subtitles, SRT, transcripts | `llllloc:task-vo-to-srt-subtitle` |
| Video: a page or wall where many clips play at once (cut breakdown, contact sheet, ours vs client), opened in Ego Lite (26 Oct 2026) | `llllloc:task-render-preview` + `impeccable:impeccable` |
| Sound: sound design, SFX, VO, music mix | `llllloc:task-sound-design`, `llllloc:tool-soundly`, `llllloc:tool-premiere-pro` |
| Program: MOTION app, Cavalry, After Effects | its tool skill, `llllloc:task-motion` |
| Program: Illustrator, FigJam | its tool skill, `llllloc:task-design` |
| Program: Magnific (with `llllloc:task-prompt` + `llllloc:task-research`), Figma (`export` adds `llllloc:task-files-organize`, a design build adds `llllloc:task-design`) | its tool skill. Figma's own `figma-use` and `figma-generate-design` load with it, never instead (22 Oct 2026) |
| Program: Plasticity, 3D CAD modeling (22 Oct 2026) | `llllloc:tool-plasticity` |
| Program: FigCraft (ArtCraft's open-source Figma clone): a build, edit, check or export in FigCraft or a .figcraft file, only when he names FigCraft (5 Dec 2026) | `llllloc:tool-figcraft`, plus `llllloc:task-design` for a build |
| Program: Capture One: read, edit, grade, crop or rate photos in an open Catalog or Session (3 Nov 2026) | `llllloc:tool-capture-one`, `c1:edit`. First use or a c1 failure: `c1:setup`. On his ask: `c1:learn-style`, `c1:crop-policy` |
| Program: llllloc note (his SiYuan notes app): notes, to-dos, pages, tables, its connector, add-ons or a SiYuan update (8 Nov 2026), the word `inbox` (9 Nov 2026) | `llllloc:tool-llllloc-note` |
| Program: RunningHub (rhTV): a video or image set up or run there, Seedance first and last frame on RunningHub, its rhTV-ai connector or its Runow web app (17 Nov 2026) | `llllloc:tool-runninghub`, plus `llllloc:task-prompt` + `llllloc:task-research` when it writes the prompt, `ego-browser` for the web app |
| Program: ComfyUI or Comfy Cloud: build, check, run or show a workflow, a partner node render (27 Oct 2026) | `llllloc:tool-comfyui`, plus `llllloc:task-prompt` + `llllloc:task-research` when it writes the prompt |
| Program: a Mac app with no connector or MCP, where Computer use failed or cannot reach the control (3 Dec 2026, his words: only for an app with no connector) | `llllloc:tool-agent-desktop` |
| Program: rclone or Rclone UI: download a Google Drive link, finish a slow Drive download, upload or mirror a folder to Drive, add a Google account (28 Oct 2026) | `llllloc:tool-rclone` |
| Any job: look inside an app with REA, reverse engineer, decompile (24 Oct 2026) | `llllloc:task-rea` |
| Any job: a dropped picture, clip, sound, link | `llllloc:references` + `llllloc:references-<medium>` for every medium it touches (21 Oct 2026): design (UI, layout), photo, motion, sound, art, cinematography (camera, light), color-grading, edit (cut, pacing), people, space (places, sets), code |
| Image: upscale, enlarge, make it 4K, more resolution or real detail on a picture, frame or still (14 Nov 2026) | `llllloc:task-upscale`, plus `llllloc:tool-comfyui` |
| Image: bg remove, remove a background, cut out or isolate a part, transparent PNG, on a picture, frame or still (29 Nov 2026) | `llllloc:task-bg-remove` + `llllloc:tool-comfyui` |
| Any job: learn from a video or a link (learn from, study, lesson, teach me, how they did it) or apply what was learned, for a project or not (26 Oct 2026) | `llllloc:task-learn-video`, plus the tool skill of his program on an apply |
| Deep research: a report across many sources, or "deep research" (22 Oct 2026) | `deep-research` + `llllloc:task-research` (its REACH through Ego Lite, COMMUNITY and one Perplexity Deep Research, 27 Oct 2026). One Claude feature or setting that the official docs plus a live test on his Mac settle: `llllloc:task-research` with the community helper, no Perplexity, and the reply says Perplexity was not run and why (28 Nov 2026) |
| Any creative job: a new project starts and has no folder yet, asked or not, or he asks for a project folder (1 Dec 2026, his words: auto do it) | `llllloc:task-create-new-project-folder` first, then the job's skills |
| Any app: the first folder, space, canvas, board or file of a project in Figma, Magnific, RunningHub, ComfyUI or a new platform (1 Dec 2026) | `llllloc:task-create-new-project-folder` + the app's tool skill, plus `ego-browser` when it clicks |
| Any job: make, move, sort, rename files | `llllloc:task-files-organize` |
| Mac: full disk, clean up, free space, caches, old app versions, leftovers (5 Nov 2026) | `llllloc:task-clean-my-mac` + `llllloc:task-research` |
| Mac: slow internet, slow or improve Wi-Fi, laggy internet, a crawling download (2 Dec 2026, his words: every time) | `llllloc:task-fix-wifi` |
| A code product | the skills in its map row |
| Program: a Claude app mod: a theme, pane, panel, band, status line or slash command (llllloc-theme, llllloc-progress) (28 Nov 2026) | `plugin-authoring`, plus `llllloc:task-design` for the look |
| Put a site, web game or app online, or update one online (Cloudflare, his method since 20 Oct 2026) | `llllloc:task-web-publish` |
| Audit, make, fix or update a skill | `llllloc:task-skill-creator` |
| "check my workflow", "update overall rule", a rule across files | `llllloc:task-workflow-best-practices` |
| "update/review/improve my workflow", a tip about Claude, a new model or app | `llllloc:task-workflow-update` |

A tool skill is `llllloc:tool-<program>`. A row that loads `llllloc:task-design` adds `impeccable:impeccable`. A row that loads `llllloc:task-design` or `llllloc:task-motion` adds `stageshow:stageshow`, the base of every design and motion job in every program (23 Nov 2026, his words). `llllloc:task-research` is never optional: core rule 10, every answer but small talk and his own files.

OUTSIDE PLUGINS (3 Dec 2026, his words): skills written by other people keep their own names (`screenwriting:`, `visual-skills:`, `cinematic-director:`, `impeccable:`, `ponytail:`, `agent-skills:`, `stageshow:`). They load WITH the llllloc skill of their row, never instead of it: where one disagrees with a llllloc skill or his rules (naming, delivery, Magnific, folders), the llllloc side wins.

Add only when needed:
- `ponytail:ponytail-review` on a code review ask, `ponytail:ponytail-audit` for a whole app.
- `llllloc:task-sharpen-prompt`: a short, vague ask where a misreading costs real work.
- `llllloc:task-be-ambitious`: "be ambitious", "aim higher", or the start of a client job.

Workflow suggestions queue (18 Nov 2026): "build my review page", "review my suggestions", "apply my review" load `llllloc:task-learn` + `llllloc:tool-llllloc-note`; an apply that changes a skill adds `llllloc:task-skill-creator`.

Friction note (6 Dec 2026): a skill line, a path or a tool proves wrong mid-job: append one line (`date time | skill or tool | what happened, what would fix it`) to `llllloc_workflow/1_Lessons/Suggestion queue/friction notes.md` and go on. `llllloc:task-learn` FRICTION NOTE owns the rule, and END STUDY reads the file.

Tag only: `llllloc:end` (adds `llllloc:end-plugin-log` on a Premiere suite job), `llllloc:task-learn` (the word `learn` alone, or a deep study of a thread, 22 Oct 2026), `llllloc:fundamental`, `llllloc:task-judge`.

## NOT ON THE MAC (29 Oct 2026)
llllloc runs in the Code tab, in the brain folder `~/Desktop/Claude`. In claude.ai chat or on the phone there are no Mac files, apps, maps or core rule. There: say so in one line, keep the hard stops (never delete, never guess a path), and answer from the chat only. A job that needs the Mac waits for a Code tab session.

## STEP 3 — RULES OF SELECTION
1. The smallest set. Two is normal, four is a warning (project skills, research, impeccable, stageshow, ponytail, using-agent-skills, reference pair do not count).
2. A word is not a trigger, except his commands and a dropped reference. A skill he names always loads. A skill not in this file never loads.
3. Route every message, mid-thread too. A new ask, a change of program (Magnific pictures to Figma layers), a correction, or the first message after compacting: the first tool call is the Skill tool on `llllloc:router` itself, then the picks it names, before any job call (22 Oct 2026, 3 skips in one thread). A plain "ok" or a pick keeps the route. A board in a workflow thread is a design job. Two jobs: load both, design first.
4. Unsure and it changes the answer (paid renders, which program): ask one question. Never load extra for doubt.
5. Every llllloc skill is `llllloc:<name>` from the plugin (6 Nov 2026). Never pick an old name still installed: `skill-creator`, any `llllloc-...` name, or any `anthropic-skills:llllloc...` copy. Since 3 Dec 2026 `llllloc:impeccable`, `llllloc:ponytail...`, `llllloc:stageshow` and the agent-skills names under `llllloc:` are retired: use their own plugin names.
6. A huge job with parts that can run apart, like many videos: suggest nested sessions in one line before work, how many and what each owns. On his yes, load `llllloc:project-workflow` and run SPLIT (1 Nov 2026, his words).

## STEP 4 — CHECK, THEN ANSWER
Every job reply ends with three lines, one empty line between each, never a code block (18 Oct 2026). **Loaded:** in bold, then each skill in its own inline code mark (`core` `<project skill>` `<skill>`). **Advisor:** in bold, then the model from this session log's `advisorModel`, then each advisor call of this ask on its own list line below it, in everyday words he reads at once: what it checked, an arrow, what changed because of it (a list line like: - `my plan → I added a missing step`). Not called: one line, **Advisor:** `Fable 5.2` `not called`. `not called` is a finished answer, never a reason to call. A session with no advisor tool leaves this line out (23 Nov 2026, his words: so he sees what part of the answer needed the advisor). **Time:** in bold, then `<n> min <n> s` in one inline code mark: run `date` just before the reply, minus the arrival time the router hook prints ("His message arrived at ...", 29 Oct 2026). The Loaded and Advisor lines copy this ask's own Skill and advisor calls, never memory (22 Oct 2026); the Stop hook blocks a Loaded line that names an uncalled llllloc skill (28 Nov 2026). A reply that only waits on a render, a run or a side session, or reports one back, is a job reply too and ends with the three lines (28 Nov 2026). A change to a line shown in every reply: show two mock replies in the chat first, save the rule after his pick (28 Nov 2026). Run STEP 2 on his message again and compare. A pick with no call (the hub alone too, `impeccable:impeccable`, `stageshow:stageshow`, the reference pair, `llllloc:task-research`, a code job without `ponytail:ponytail` or `agent-skills:using-agent-skills`): load it, check the work against it, fix, then reply.
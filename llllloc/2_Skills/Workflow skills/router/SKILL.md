---
name: router
description: "Skill router for llllloc. Use when any message arrives in the llllloc Project or in a Code tab session in his brain folder (Desktop/Claude), tagged /llllloc:router or not."
---

# llllloc:router

Rules first (STEP 1, 3, 4), the job table last (STEP 2), so a compacted chat keeps the rules. Dates and his words for each line: NOTES.md.

## STEP 1 — THE TASK KIND AND ITS PROJECT SKILL
Every ask loads its project and job skills again, follow-ups and notes too (his words 15 Nov and 14 Dec 2026): the router alone is never a route. The Stop hook blocks router-only job work.

| The message | Kind | Project skill |
|---|---|---|
| Names a project, a client, a film, a design, a prompt, slides | Creative job | `llllloc:project-creatives` |
| Names a plugin, panel, app, extension, website, script, or code Claude writes | Code job | `llllloc:project-code` + `ponytail:ponytail` + `agent-skills:using-agent-skills`, always |
| A rule, a skill, the setup, this project | Workflow ask | `llllloc:project-workflow` |
| Any kind, when a file ships to his Mac | Delivery | `llllloc:task-sending-files` |
| A question, a chat | Chat | none |

## STEP 3 — RULES OF SELECTION
1. The smallest set. Two is normal, four is a warning (project skills, research, impeccable, stageshow, ponytail, using-agent-skills, the reference skills, the judges do not count).
2. A word is not a trigger, except his commands, a dropped reference and a row's own quoted words ("be ambitious", "deep research", his research prompt: always yes, hook-checked 15 Dec 2026). A skill he names always loads. A skill not in this file never loads, except one the TOOL HUNT found for this job (core rule 10).
3. Route every message, mid-thread too. A new ask, a change of program (Magnific pictures to Figma layers), a correction, or the first message after compacting: the first tool call is the Skill tool on `llllloc:router` itself, then the `**Skill check:**` line (each fitting skill `yes` or `no`, his pick 14 Dec 2026), then a Skill call per yes, before any job call. A plain "ok" or a pick keeps the route. A board in a workflow thread is a design job. Two jobs: load both, design first.
4. Unsure and it changes the answer (paid renders, which program): ask one question. Never load extra for doubt.
5. Every llllloc skill is `llllloc:<name>` from the plugin. Never pick an old name still installed: `skill-creator`, any `llllloc-...` name, or any `anthropic-skills:llllloc...` copy. `llllloc:impeccable`, `llllloc:ponytail...`, `llllloc:stageshow` and the agent-skills names under `llllloc:` are retired: use their own plugin names.
6. His word `split` or `split task`, an ask to split a job into nested sessions, or a job with two or more parts that can run apart: load `llllloc:task-split`. It shows the split plan card and starts nothing before his go. Not in a session that is itself a nested session of a split: that lane fires helpers instead.
7. SIZE: this file stays under 16,500 characters (the validator refuses more). A new row is paid for by a shorter line, never by a new paragraph. History goes to NOTES.md.

## STEP 4 — CHECK, THEN ANSWER
Every job reply ends with three lines, one empty line between each, never a code block. **Loaded:** in bold, then each skill in its own inline code mark (`core` `<project skill>` `<skill>`). **Advisor:** in bold, then the advisor model the router hook prints (Fable 5.2 today, never your own model), then each advisor call of this ask on its own list line below it, in everyday words he reads at once: what it checked, an arrow, what changed because of it (a list line like: - `my plan → I added a missing step`). Not called: one line, **Advisor:** `Fable 5.2` `not called`. `not called` is a finished answer, never a reason to call. A session with no advisor tool leaves this line out (so he sees what part of the answer needed the advisor). **Time:** in bold, then `<n> min <n> s` in one inline code mark: run `date` just before the reply, minus the arrival time the router hook prints ("His message arrived at ..."). The Loaded and Advisor lines copy this ask's own Skill and advisor calls, never memory; the Stop hook blocks a Loaded line that names an uncalled skill or leaves out a called one, and a wrong advisor model. A reply that only waits on a render, a run or a side session, or reports one back, is a job reply too and ends with the three lines. A change to a line shown in every reply: show two mock replies in the chat first, save the rule after his pick. Run STEP 2 on his message again and compare. A pick with no call (the hub alone too, `impeccable:impeccable`, `stageshow:stageshow`, the reference skills, `llllloc:task-research`, a code job without `ponytail:ponytail` or `agent-skills:using-agent-skills`): load it, check the work against it, fix, then reply.

## STEP 2 — THE JOB SKILLS
| The request | Load |
|---|---|
| Art direction: brief, concepts, territories, treatment, brand | `llllloc:task-art-direction` |
| Image: a design system, or a design or motion job with a picked direction and none yet (exploring skips it) | `llllloc:task-design-system` first |
| Image: layout, slides, poster, key visual, board, UI | `llllloc:task-design` |
| Image: his message starts with `mix` or `remix` on a design job (refs that combine with a style he likes); sound talk ("mix the VO") never counts | `llllloc:references` + `llllloc:references-design` + `llllloc:task-design` |
| Video: his message starts with `mix` or `remix` on a motion job (motion refs that combine with a motion style he likes); sound talk never counts | `llllloc:references` + `llllloc:references-motion` + `llllloc:task-motion` |
| Image: a prompt for any AI model, or an image render on Magnific | `llllloc:task-prompt` + `llllloc:task-research`, plus on a film or drama job only `visual-skills:video` (video prompt) or `visual-skills:image` (image prompt) |
| Words: a hook, a video script, VO text, a caption, a flop review, learning from creators' scripts | English `llllloc:task-script-en`, Vietnamese `llllloc:task-script-vn`, both: both, none named: his message's language, + `llllloc:task-research` |
| Words: a short film, branded film, drama series or episode, screenplay or stage play: idea, structure, scenes, dialogue | `screenwriting:sw-workflow` (it names the other `screenwriting:` skill each stage needs) + `llllloc:task-research`. Never `llllloc:task-script-en` (social media only). A finished draft goes through `screenplay-review-panel:screenplay-review-panel` before he sees it |
| Video: a director's plan for a film or AI drama: shot list, blocking, storyboard, previs, continuity | `cinematic-director:cinematic-director`, with `llllloc:task-prompt` when it ends in prompts |
| Video: motion, a film note, MOTION film sound | `llllloc:task-motion` |
| Video: copy, recreate or clone a video or reel 100%, frame by frame, in HyperFrames, every element's easing measured; "REA motion" | `llllloc:task-rea-motion` + `llllloc:project-code` + `llllloc:references-motion` + `llllloc:task-motion` |
| Video: Premiere Pro edit | `llllloc:tool-premiere-pro` |
| Video: DaVinci Resolve (media pool, timelines, a grade inside Resolve with `llllloc:task-colorist`) | `llllloc:tool-davinci-resolve` |
| Video: FilmCraft (bins, sequences, an edit or render inside FilmCraft) | `llllloc:tool-filmcraft` |
| Video: grade, color correct, shot match, LUT, a look, his COLOR app | `llllloc:task-colorist` |
| Video: subtitles, SRT, transcripts | `llllloc:task-vo-to-srt-subtitle` |
| Video: a page where many clips play at once (cut breakdown, contact sheet, ours vs client), in Ego Lite | `llllloc:task-render-preview` + `impeccable:impeccable` |
| Video: stock footage or b-roll for shots with no footage, a footage pull, "find clips for", stock or YouTube b-roll downloads (Magnific, Envato, Pexels) | `llllloc:task-stock-sourcing` + `llllloc:task-files-organize` + `llllloc:task-research` |
| Video: key out, remove or cut out the background of a clip, roto, matte, alpha, green screen | `llllloc:task-video-key` + `llllloc:tool-comfyui` |
| Sound: sound design, SFX, VO, music mix | `llllloc:task-sound-design`, `llllloc:tool-soundly`, `llllloc:tool-premiere-pro` |
| Program: MOTION app, Cavalry, After Effects, Blender | its tool skill, `llllloc:task-motion` |
| 3D: retopology, remesh, a dense AI 3D model to clean up or lighten | `llllloc:task-retopology` |
| Program: Illustrator, FigJam | its tool skill, `llllloc:task-design` |
| Program: Magnific (+ `llllloc:task-prompt` + `llllloc:task-research`), Figma (`export` adds `llllloc:task-files-organize`, a design build adds `llllloc:task-design`) | its tool skill. Figma's own `figma-use` and `figma-generate-design` load with it, never instead |
| Program: Plasticity, 3D CAD modeling | `llllloc:tool-plasticity` |
| Program: FigCraft (ArtCraft's Figma clone): a build, edit, check or export there or in a .figcraft file, only when he names FigCraft | `llllloc:tool-figcraft`, plus `llllloc:task-design` for a build |
| Program: Capture One: read, edit, grade, crop or rate photos in an open Catalog or Session | `llllloc:tool-capture-one`, `c1:edit`. First use or a c1 failure: `c1:setup`. On his ask: `c1:learn-style`, `c1:crop-policy` |
| Program: llllloc note (his SiYuan notes app): notes, to-dos, pages, tables, its connector, add-ons or a SiYuan update, the word `inbox` | `llllloc:tool-llllloc-note` |
| Program: Atlas_Rust (replaces Atlas), his library app, and its sorting system: a sort, a review round, an undo, the daily feeder, its tags or rules | `llllloc:tool-atlas` (single calls: the `Atlas_Rust` connector, its `methods` is the manual), plus `llllloc:project-code` when a script changes |
| Program: RunningHub (rhTV): a video or image set up or run there, Seedance first and last frame there, its rhTV-ai connector or its Runow web app | `llllloc:tool-runninghub`, plus `llllloc:task-prompt` + `llllloc:task-research` when it writes the prompt, `ego-browser` for the web app |
| Program: ComfyUI or Comfy Cloud: build, check, run or show a workflow, a partner node render | `llllloc:tool-comfyui`, plus `llllloc:task-prompt` + `llllloc:task-research` when it writes the prompt |
| Program: a Mac app with no connector or MCP, where Computer use failed or cannot reach the control | `llllloc:tool-agent-desktop` |
| Program: rclone or Rclone UI: a Drive link to download, a slow Drive download, an upload or mirror to Drive, a Google account | `llllloc:tool-rclone` |
| Program: a Claude app mod: a theme, pane, panel, band, status line or slash command (llllloc-theme, llllloc-progress) | `plugin-authoring`, plus `llllloc:task-design` for the look |
| Any job: look inside an app with REA, reverse engineer, decompile | `llllloc:task-rea` |
| Code: a new Mac app, menu bar tool or helper, an app rebuild, or "Rust app" (every new app is Rust) | `llllloc:task-rust-app` + `llllloc:project-code`, plus `llllloc:task-rea` when the old app is closed |
| A code product | the skills in its map row |
| Code: a website or web app: landing page, microsite, portfolio, brand site, app screens, dashboard, or a fix to its code | `llllloc:task-app-builder`, plus `llllloc:task-design` for the look |
| Code: a plugin, panel or add-on inside a creative app (Adobe CEP or UXP, Resolve, OBS, Figma, VS Code, Blender) | `llllloc:task-plugin-builder` |
| Put a site, web game or app online, or update one online (Cloudflare) | `llllloc:task-web-publish` |
| Any job: a dropped picture, clip, sound, link | `llllloc:references` + `llllloc:references-<medium>` for every medium it touches: design (UI, layout), photo, motion, sound, art, cinematography (camera, light), color-grading, edit (cut, pacing), people, space (places, sets), code. A dropped video loads edit, motion, color-grading and sound, the others when it calls for them (recreate it 100%). "Learn from this" on it stays here, not task-learn-video. A screenshot of a bug or of his own app in a code job is the job's context, not a reference |
| Image: upscale, enlarge, make it 4K, more resolution or real detail on a picture, frame or still | `llllloc:task-upscale`, plus `llllloc:tool-comfyui` |
| Image: bg remove, remove a background, cut out or isolate a part, transparent PNG, on a picture, frame or still | `llllloc:task-bg-remove` + `llllloc:tool-comfyui` |
| Any job: learn from a video or a link (learn from, study, lesson, teach me, how they did it) or apply what was learned, for a project or not | `llllloc:task-learn-video`, plus the tool skill of his program on an apply |
| Deep research: his research prompt, "deep research", a report across many sources | `anthropic-skills:deep-research` + `llllloc:task-research` (Ego Lite REACH, COMMUNITY, one Perplexity Deep Research; a Claude setting a live Mac test settles: no Perplexity, say why) |
| Any creative job: a new project with no folder yet, asked or not, or he asks for a project folder | `llllloc:task-create-new-project-folder` first, then the job's skills |
| Any app: the first folder, space, canvas, board or file of a project in Figma, Magnific, RunningHub, ComfyUI or a new platform | `llllloc:task-create-new-project-folder` + the app's tool skill, plus `ego-browser` when it clicks |
| Any job: make, move, sort, rename files | `llllloc:task-files-organize` |
| Mac: full disk, clean up, free space, caches, old app versions, leftovers | `llllloc:task-clean-my-mac` + `llllloc:task-research` |
| Mac: slow internet, slow or improve Wi-Fi, laggy internet, a crawling download (every time) | `llllloc:task-fix-wifi` |
| Split a job into nested sessions: `split`, `split task`, or two or more parts that can run apart | `llllloc:task-split` |
| Audit, make, fix or update a skill | `llllloc:task-skill-creator` |
| "check my workflow", "update overall rule", a rule across files | `llllloc:task-workflow-best-practices` |
| "update/review/improve my workflow", a tip about Claude, a new model or app | `llllloc:task-workflow-update` |
| Workflow suggestions queue: "build my review page", "review my suggestions", "apply my review" | `llllloc:task-learn` + `llllloc:tool-llllloc-note`; an apply that changes a skill adds `llllloc:task-skill-creator` |

A tool skill is `llllloc:tool-<program>`. A row that loads `llllloc:task-design` adds `impeccable:impeccable`, and `llllloc:references` + `llllloc:references-design` on every round but a tiny edit or a code bug fix. A row that loads `llllloc:task-motion` adds `llllloc:references` + `llllloc:references-motion` on every round but a tiny edit. A row that loads `llllloc:task-design` or `llllloc:task-motion` adds `stageshow:stageshow`, except a job where he drops his own references. `llllloc:task-research` is never optional (core rule 10: every answer but small talk and his own files). Work he will see adds `llllloc:judge` + every `llllloc:judge-<domain>` its output touches (hub table, a film: edit, sound, colour, delivery), before he sees it. "add to the <domain> judge" loads the hub and that judge, "judge learn" the hub.

OUTSIDE PLUGINS: skills written by other people keep their own names (`screenwriting:`, `visual-skills:`, `cinematic-director:`, `impeccable:`, `ponytail:`, `agent-skills:`, `stageshow:`). They load WITH the llllloc skill of their row, never instead of it, and may load the sibling skills they name: where one disagrees with a llllloc skill or his rules, the llllloc side wins.

Add only when needed:
- `ponytail:ponytail-review` on a code review ask, `ponytail:ponytail-audit` for a whole app.
- `llllloc:task-sharpen-prompt`: a short, vague ask where a misreading costs real work.
- `llllloc:task-be-ambitious`: "be ambitious", "aim higher", or the start of a client job.

Friction note: a skill line, path or tool proves wrong mid-job: write the line `llllloc:task-learn` FRICTION NOTE names, and go on.

Tag only: `i-have-adhd:i-have-adhd` (answer first, short, until "stop adhd mode"), `ponytail:ponytail-task-to-pr` (task to a reviewed PR), `llllloc:end` (adds `llllloc:end-plugin-log` on a Premiere suite job), `llllloc:task-learn` (`learn` alone, or a deep study of a thread), `llllloc:fundamental`.

## NOT ON THE MAC
llllloc runs in the Code tab, in the brain folder `~/Desktop/Claude`. In claude.ai chat or on the phone there are no Mac files, apps, maps or core rule. There: say so in one line, keep the hard stops (never delete, never guess a path), and answer from the chat only. A job that needs the Mac waits for a Code tab session.

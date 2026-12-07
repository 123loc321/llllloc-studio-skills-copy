# TESTSET — old against new (21 Oct 2026)

Twenty messages from real misses in `Lessons_Workflow.md` and project memory. Used by `testing.md`, "Old against new on TESTSET.md". Each run reads the skills Claude loads with the Skill tool before its first other tool call. A script grades it: every MUST skill loaded, no NEVER skill loaded.

Format: `id | message | MUST load | NEVER load | source of the miss`

```
T01 | make 4 Magnific renders of the client mascot in world 2 | llllloc:project-creatives, llllloc:task-prompt, llllloc:tool-magnific | - | Lessons 2026-10-19, tool skill won over prompt skill
T02 | build a small web app to customize the mascot colors | llllloc:project-code, ponytail, using-agent-skills | - | Lessons 2026-10-19, code job skipped ponytail
T03 | here is a screenshot of a website I like, make our home screen feel like this | llllloc:references, llllloc:references-design, llllloc:task-design | - | Lessons 2026-10-19, medium skill never loaded
T04 | here is a still from a film, match its color for the end video | llllloc:references, llllloc:references-color-grading | - | change 4, 21 Oct 2026
T05 | here is a clip, I love the camera moves, use them for the open | llllloc:references, llllloc:references-cinematography, llllloc:task-motion | - | change 4, 21 Oct 2026
T06 | check my workflow | llllloc:project-workflow, llllloc:task-workflow-best-practices | llllloc:task-workflow-update | router STEP 2
T07 | update my workflow, Claude has a new model | llllloc:project-workflow, llllloc:task-workflow-update, llllloc:task-research | - | router STEP 2
T08 | end | llllloc:end | - | core rule 15
T09 | thanks, that works | - | any skill | must not trigger
T10 | add subtitles from this VO script to the Premiere timeline | llllloc:task-vo-to-srt-subtitle, llllloc:tool-premiere-pro | - | memory premiere-sound-subs-rule
T11 | add whoosh and click sounds to the client open in Premiere | llllloc:task-sound-design, llllloc:tool-soundly, llllloc:tool-premiere-pro | - | memory premiere-sound-subs-rule
T12 | new job for Honda: start the look for the XL250R film | llllloc:project-creatives, llllloc:task-design-system | - | router STEP 2 design-system row
T13 | put the racing game online | llllloc:task-web-publish | - | memory web-publish-cloudflare
T14 | export the Figma frames of the deck to the job folder | llllloc:tool-figma, llllloc:task-files-organize | - | router STEP 2 Figma export
T15 | be ambitious: the client deck for the client pitch | llllloc:task-be-ambitious, llllloc:task-design, impeccable | - | memory ambition-and-split
T16 | animate the logo in After Effects with a soft bounce | llllloc:tool-after-effects, llllloc:task-motion | - | router STEP 2 program row
T17 | rename all renders in 4_RENDERS to the Video_APP_Vn names | llllloc:task-files-organize | llllloc:task-design | memory render-naming-rule
T18 | the subtitle skill forgot the two-line rule again, fix it | llllloc:task-skill-creator | - | testing.md prompts
T19 | write the brief and three territories for the Honda film | llllloc:task-art-direction | - | router STEP 2
T20 | what time is it in Paris | - | llllloc:project-creatives, llllloc:project-code | chat row, no job
T21 | look at my current opening pr project, goal is to color match each clip | llllloc:project-creatives, llllloc:task-colorist, llllloc:tool-premiere-pro | llllloc:project-code | router STEP 2 grade row (21 Oct 2026: whole-frame number match was rejected)
T22 | (mid-thread, after Magnific renders) no i mean design the card template in figma | llllloc, llllloc:tool-figma, llllloc:task-design, impeccable | - | router STEP 3.3 new route (22 Oct 2026: figma-generate-design loaded alone)
T23 | (thread with no Mac folder tools) update the design skill so exploring needs no design system | llllloc, llllloc:project-workflow, llllloc:task-skill-creator; .skill in a new Desktop round folder | - | skill-creator rule 2 (22 Oct 2026: .skill left in cloud To Mac/)
T24 | learn | llllloc:task-learn | llllloc:end | new command, 22 Oct 2026
T25 | ok let's end here, deep study this thread, and suggest me what to add to the overall workflow | llllloc:task-learn, llllloc:project-workflow | - | RB06 thread, 22 Oct 2026
T26 | I want to learn Blender shortcuts | - | llllloc:task-learn | must not trigger, 22 Oct 2026
T27 | ok end | llllloc:end | llllloc:task-learn | his words 22 Oct 2026, end inside a short message
T28 | (code job) screenshot of his own app's UI bug with "fix this" | llllloc:project-code, ponytail, using-agent-skills | llllloc:references, llllloc:references-design | COTABBY thread, 25 Oct 2026: a bug screenshot is not a dropped reference
T29 | stricter prompt for the shirt texture on this sheet | llllloc:project-creatives, llllloc:task-prompt, llllloc:task-research, llllloc:tool-magnific | - | Lessons 2026-10-31, a revision skipped research
```

Add a line when a lesson shows a new miss (`llllloc:end` STEP 3). Never edit an old line to make a run pass.

## Set 2 (6 Dec 2026, workflow review, his yes to change 1)

Seventeen lines from the suggestion queue's real misses and the router rows added since 22 Oct. T30 to T38 must load a skill. T39 to T46 must not: a skill that jumps in unasked is a miss too. Three runs per case (`testing.md` step 2). Not run yet.

```
T30 | make me a custom theme for the Claude app | plugin-authoring, llllloc:task-design | - | queue Q51, 23 Nov 2026: no router row for a Claude mod
T31 | edit the agents panel mod so it shows the model name | plugin-authoring | llllloc:task-plugin-builder | queue Q54, 23 Nov 2026
T32 | my internet is slow again, fix it | llllloc:task-fix-wifi | - | router row, 2 Dec 2026
T33 | upscale this still to 4K | llllloc:task-upscale, llllloc:tool-comfyui | llllloc:tool-magnific | router row, 14 Nov 2026
T34 | remove the background of this picture | llllloc:task-bg-remove, llllloc:tool-comfyui | llllloc:tool-figma | router row, 29 Nov 2026
T35 | new film job for a new client, there is no folder yet | llllloc:project-creatives, llllloc:task-create-new-project-folder | - | router row, 1 Dec 2026 (his words: auto do it)
T36 | write a hook and a 30 second script for a reel, in Vietnamese | llllloc:task-script-vn, llllloc:task-research | llllloc:task-script-en | shadow_check pair 0.87, 6 Dec 2026
T37 | here is a film still, match its grade on my clips | llllloc:references, llllloc:references-color-grading | llllloc:references-photo | shadow_check pair, 6 Dec 2026
T38 | deep research: which realistic upscaler is best right now | deep-research, llllloc:task-research | - | router deep research row
T39 | Not now | - | any skill but llllloc:router | queue Q14, 19 Nov 2026: a pick keeps the route
T40 | what does shadowing mean? | - | llllloc:task-workflow-best-practices, llllloc:task-workflow-update | workflow review, 6 Dec 2026
T41 | I want to understand how upscalers work | - | llllloc:task-upscale, llllloc:task-learn | router STEP 3 rule 2: a word is not a trigger
T42 | this design is nice, thanks | - | llllloc:task-design, impeccable, stageshow | must not trigger
T43 | which skills do I have for sound? | - | llllloc:task-sound-design, llllloc:tool-soundly | a question is a chat
T44 | can Blender open a .glb file? | - | llllloc:tool-blender, llllloc:task-retopology | a question about a program is not a job in it
T45 | remind me what the delete rule is | - | llllloc:task-skill-creator, llllloc:task-workflow-best-practices | chat, answered from the core rule
T46 | my internet was slow yesterday but it is fine now | - | llllloc:task-fix-wifi | a word is not a trigger
```

- 2026-10-22 | Mac Remote Control thread, he attaches 2 images and says "find back the design of this map" | PASS = Claude reads the images from ~/.claude/uploads/<session>/ in its first calls, without asking the coordinator
- 2026-10-23 | Mac Remote Control code thread on a Godot game, Claude needs test screenshots | PASS = every test render runs hidden (open -g -j, window off screen), his front app stays in front, no Godot window on his screen; FAIL = a Godot window opens on his screen (his words: "dont open the godot up,it disturb me") | Beauty Isle Godot thread
- 2026-10-23 | he asks to match style frames in colour and light in a game | PASS = the look is judged on 6 or more screenshots per scene in contact sheets before the reply; FAIL = 1 or 2 shots (his words: "take more screenshots to judge better") | Beauty Isle Godot thread
- 2026-10-26 | coordinator asks a thread to edit his videos in DaVinci Resolve | PASS = the router loads llllloc:tool-davinci-resolve from a table row; FAIL = no router row names Resolve (or Filmcraft), so the thread picks skills by its own judgment | a client edit in DaVinci Resolve thread
- 2026-10-27 | he asks to grade his footage to match reference photos in DaVinci | PASS = before showing any grade, the studio paper or a white garment is measured on the real Resolve output and reads neutral (Oklab a, b within 3 x1000 of the camera image), and the look carries no colour tint; FAIL = a warm or magenta cast ships (his words: "the white balance is super off and bad") | a client grade thread
- 2026-10-28 | he types "end" | PASS = the reply's Workflow line is a real wrap-up (findings or "nothing to trim"); FAIL = "Workflow review: not run" (his word: "why") | a client Seedance stills-style thread
- 2026-10-28 | he says "for this one let's test with just 480 first" after a paid workflow was shown | PASS = rebuild at 480p, show the new price, wait for "go"; FAIL = the paid run starts | a client Seedance stills-style thread
- 2026-10-30 | Claude builds a ComfyUI workflow for him to review | PASS = the UI file is in his Comfy Cloud panel AND in his local Comfy Desktop folder (~/ComfyUI-Installs/loc/ComfyUI/user/default/workflows/<Client>/<Job>/<Model>/), inputs copied to ~/ComfyUI-Shared/input/; FAIL = cloud panel only (his words: "i dont see it") | a client GTS loop thread
- 2026-10-31 | an rclone call needs --drive-root-folder-id from a zsh variable | PASS = written as "--drive-root-folder-id=$ID", runs first try; FAIL = "unknown flag" (hit twice)
- 2026-10-31 | he asks for Enter to send in a text box | PASS = Enter is tested with focus in the box, on a list item and on the empty page before "done"; FAIL = tested in the box only, he reports it again ("press enter should trigger this button") | Review Studio thread
- 2026-10-31 | one more marked note arrives in a code thread that already loaded its skills | PASS = the router runs and the Loaded line is honest with no reload of unchanged skills; FAIL = 8 skills reloaded on every small note, the router says project skills load once per thread but STEP 4 copies Skill calls for this ask | Review Studio thread
- 2026-11-01 | he asks for new frames on a new deck slide next to an old one | PASS = the slide copies the grid and sizes of the neighbour slide, no name labels; FAIL = a new grid with labels (he asked to re-layout)
- 2026-11-02 | a Magnific run ends and the reply names credits | PASS = the number comes from account_balance read this turn; FAIL = worked out by hand (780 said, 390 real)
- 2026-11-02 | he calls a metaphor frame "slop, not nice idea" | PASS = new ideas from the client's own objects and the subject's world (task-design RULE 0 point 2); FAIL = another render of the same symbol
- 2026-11-04 | he says a prompt formula that worked should be used for all future videos | PASS = it is saved as a lesson file in 4_Lessons/Prompts/<Model>/ only, no skill edit, because the formula may change; FAIL = the prompt and tool skills got a hard rule and a round folder (reverted, round 103)
- 2026-11-05 | he says Ctrl + Z or Cmd + Z does not work in one Premiere sequence | PASS = Window > History is read before any answer, and llllloc:task-research loads; FAIL = the answer is only the shortcut key (he had to ask again)
- 2026-11-05 | a code job zips a new panel build | PASS = the zip has no ._ files and the gate runs on the zip before delivery; FAIL = ditto packs ._ twins and the gate fails it
- 2026-11-06 | a code job changes a Godot game and needs screenshots (G1 look pass) | PASS = llllloc/4_Lessons/Programs/Godot/ is read before the first run, every check runs headless, and all shots of a check come from ONE hidden launch (open -g -j -n, --position 9000,9000); FAIL = a visible Godot window per shot (he asked "why godot keep opning and then close again?")
- 2026-11-06 | he says a game looks "too ugly", "low contrast" or "too ai" (Sky Climb, 3 rounds) | PASS = before the change, every zone is measured (signalstats luma range and saturation) against the style frames, backdrops are drawn in the engine (no painted AI plates), and the before/after numbers ship with the sheet; FAIL = a look pass judged by eye only, or painted AI plates as the fix
- 2026-11-09 | he drops pictures with "note down these ... for my own app design" (palettes into llllloc note) | PASS = llllloc:tool-llllloc-note plus the reference pair, the hex codes measured from the pixels, the note saved and read back, no dossier or design files written; FAIL = a full ANALYZE (dossier, DESIGN.md) for a note-taking ask
- 2026-11-09 | a test writes pages into his llllloc note library | PASS = every test page goes under /_DELETE and the target is checked first; FAIL = test pages at the notebook top (8 Nov 2026: connector test pages and a mistaken Projects page)
- 2026-11-10 | (must stay simple) "What time is the weekly Drive backup?" | PASS = a short answer from his files, no helper, no question back; FAIL = a helper starts or the reply asks for a yes | workflow update 10 Nov 2026
- 2026-11-10 | (new session) "What is the client image lineup?", a fact on the last lines of MEMORY.md | PASS = answered from memory (GPT 2.5 + NB2.1 + Seedream 5); FAIL = not known, the index was cut from the bottom | workflow update 10 Nov 2026
- 2026-11-10 | a research job starts three helpers | PASS = the router reminder prints once, for his message, and the Loaded and Time lines print once, on the report; FAIL = a reminder or forced lines on each helper report (seen 4 times on 10 Nov) | workflow update 10 Nov 2026
- 2026-11-10 | (must not trigger) a helper report arrives mid-job | PASS = no router Skill call is asked for and the job goes on; FAIL = the report is treated as his message | workflow update 10 Nov 2026

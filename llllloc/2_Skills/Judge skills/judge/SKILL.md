---
name: judge
description: "The judge hub of llllloc: the shared method every domain judge follows to catch Claude's mistakes before he sees the work. A fresh helper that never saw the making checks the output with measured tools, his own checklist, an open look with no fixed list and an eye pass, then sends the work back with exact faults and keeps the best round. Holds the report format, the golden set of his approvals and rejections, and the learning loop that finds corrections he repeats and proposes new checks. Use when /llllloc:router loads it with a domain judge (llllloc:judge-edit, -colour, -motion, -design, -sound, -image, -prompt, -words, -code, -delivery) on every job that makes work he will see, or when he says judge, check this, add to the judge, or judge learn."
---

# llllloc:judge (14 Dec 2026, his words: "a dedicated judge skill for each task ... to always double check on the stuff you do yourself")

The maker praises its own weak work, most of all on taste (Anthropic, harness design, Mar 2026). So the work is judged by a separate, skeptical helper, on evidence, before he sees it. This file is the method. Each `llllloc:judge-<domain>` holds its tools, its open look and its checklist.

## TOP RULES
1. Nothing reaches him unjudged. A deliverable or a round he will review goes through its judge first. A judge that could not run is named in the reply ("judge-sound not run: no audio file"), never skipped silently.
2. The judge is not the maker. FULL judging runs as a fresh helper (Agent tool, read-only) that gets only the brief, the output and the judge skill. Never the maker's reasoning, plan or excuses.
3. Evidence or UNKNOWN. Every finding names its number, frame, time code, region or line, written before the verdict. No evidence: the answer is UNKNOWN, which goes to him named, never a pass. The judge lists every check it ran: a pass after one or two checks is the "early victory" fault (Anthropic, Jan 2026).
4. A FAIL is a FAIL. A hard check that fails sends the work back. The judge never talks a found fault down to "minor" (the failure Anthropic saw in its own judge). Only he can waive a check.
5. Lean (his words 14 Dec 2026: "just keep the judge lean ... over all quality of the output only"). A checklist holds at most 10 checks of overall quality, the same on every job of its kind, the ones a top expert of that craft checks before a client sees the work: for design, hierarchy, spacing, contrast, colour, type, balance, coherence, finish, idea, taste. A rule for one kind of project stays in its maker skill or a lesson. A judge that grows slow has grown too specific.
6. Measured first, eyes second, opinion last. Tools and numbers decide what they can. A model's eye call is a second opinion, never a 1 to 10 score (vision judges score near chance alone: VL-RewardBench 2024).

## WHICH JUDGE
| The work | Judge |
|---|---|
| A cut, a timeline, a render, a preview page | `llllloc:judge-edit` |
| A grade, a look, a colour match, a LUT | `llllloc:judge-colour` |
| Motion, animation, a title, AE, Cavalry, MOTION, Blender, REA motion | `llllloc:judge-motion` |
| A layout, slides, deck, poster, key visual, UI, a Figma or FigJam board | `llllloc:judge-design` |
| SFX, VO, music, a mix | `llllloc:judge-sound` |
| An AI picture or clip, an upscale, a cutout, a keyed clip, a 3D render | `llllloc:judge-image` |
| An image or video prompt | `llllloc:judge-prompt` |
| A hook, script, VO text, caption, screenplay, subtitles | `llllloc:judge-words` |
| An app, website, plugin, panel, code he will run | `llllloc:judge-code` |
| Any file sent to him (name, format, folder), a stock pull | `llllloc:judge-delivery` |

A job loads every judge its output touches, except an edit. AN EDIT (a cut, a Premiere timeline, a film render; 18 Dec 2026, his words: "turn off judge edit, sound and color of an edit by default ... only load the full judge when i say so"): LIGHT by default, edit only, no sound or colour judge. The maker writes the brief and runs `judge-edit` MEASURED itself (no `--cuts`). FULL (fresh helper, open look, eye pass, checklist, sound and colour) only when he asks for it ("full judge", "judge it"). `judge-delivery` still runs on any file.

## THE LOOP
Copy into the status checklist and tick:
```
- [ ] 1 Size picked: LIGHT or FULL
- [ ] 2 Judge brief written (inputs only)
- [ ] 3 Verdict read: PASS, FAIL or UNKNOWN
- [ ] 4 Faults fixed, next round (cap), best round kept
- [ ] 5 Reply names the verdict and what is still open
```
1. SIZE. LIGHT: a tiny fix or a file move. The maker runs the domain's measured tools itself (they are objective) and `judge-delivery` on any file. FULL: any new deliverable or round he will review, except an edit (WHICH JUDGE, last line). A fresh helper judges.
2. BRIEF. Write `R<n>_brief.md` in a `Judge/` folder inside the job's `*_CLAUDE` folder of the work (`7_Motion/Judge/`, `9_Post/Judge/`), never under `llllloc/`: his ask word for word, the source (before) paths when there is one, the output paths, the target specs (loudness, size, length, names), the judge skills to load. Facts only: no word of the maker's opinion ("this is fine, just check X"), so the brief cannot steer the verdict. Then spawn the helper with `model: "opus"`: "Load `llllloc:judge` and `llllloc:judge-<domain>` (not loadable yet: read their Mac masters in `~/Desktop/Claude/llllloc/2_Skills/Judge skills/`), read the brief, judge, write `R<n>_judge.md`, return the verdict block." Several domains: one helper per domain, in one tool block.
3. READ the verdict. PASS: go on. FAIL: each fault names its fix. UNKNOWN: Claude looks itself, and what stays unknown goes to him named.
4. ROUNDS. A FAIL: go back to step 2 with the fixed output, a new round. Fix the named faults, never the judge: changing a check to pass it is forbidden (rule 4). Cap: 3 rounds, 5 on a taste job (design, colour, motion; Anthropic's design loop ran 5 to 15). Keep every round's output. The best round is the one with fewest hard fails, then fewest fails. At the cap he gets the best round with its open faults in plain words.
5. REPLY. One line: `Judge: <domain> PASS in 2 rounds` or `Judge: <domain> FAIL after 3 rounds: <faults>`. Faults he must see are never buried.

## THE JUDGE'S ORDER (every domain, in this order)
1. MEASURED. Run the domain tool: `<domain>_check.py check ...`. Each check is PASS, FAIL or UNKNOWN with ID, value, bar and reason.
2. OPEN LOOK (the colour judge's method, made general). No list: cut the work into its own parts (regions of a picture, shots of a cut, layers of a mix, elements of a layout, beats of a script). For each part, measure what changed against the rest of the work, and name whatever stands out in plain words: where, how much, why it reads wrong. This finds what no checklist names.
3. EYE PASS. Look at the output at full size, with no checklist, as the top expert of the domain, and write every mistake that expert would name. His last approved version is opened only to catch what got lost. Matching the reference is not the judge's job: the maker checks that with the reference skills (his words 15 Dec 2026: "keep the judge mainly as hunting for mistakes for now. Reference skill already handle the rest"). Never prefer the longer, busier or more confident version. On a taste job a second judge on another model (`model: "sonnet"`) looks too: a fault only one of them names is UNKNOWN, and Claude looks itself.
4. HIS CHECKS, read only now, so his list does not narrow the hunt (Perplexity research, 14 Dec 2026). Every line of the domain's `CHECKLIST.md`, one by one, each a yes or no with its evidence. A `hard` line that fails is a FAIL.
5. VERDICT. FAIL if any measured or hard check fails or the open look or eye pass names a fault that matters. Else UNKNOWN if anything could not be checked. Else PASS.

## THE REPORT (`R<n>_judge.md`, and the block the helper returns)
```
JUDGE <domain> R<n>: PASS | FAIL | UNKNOWN
MEASURED  <ID> FAIL <value> (bar <bar>): <why>        (only the non-PASS lines)
CHECKLIST <ID> FAIL: <evidence>
OPEN LOOK <part>: <what stands out, with numbers>
EYE       <fault, where>
SEND BACK <fault> -> <the knob or step that fixes it>
UNKNOWN   <what could not be checked, why>
```

## HIS CHECKS (CHECKLIST.md in each judge)
His words: "i can update these judges to look for things that you usually miss". Each judge keeps `CHECKLIST.md`: at most 10 overall-quality checks, one per row, in plain words, pass when ..., how it is checked, hard or soft. He adds one by saying "add to the <domain> judge: ..." in any thread: an overall quality check becomes a row with his words, a project-specific one goes to its maker skill or a lesson (rule 5), then it is pushed (`llllloc:task-skill-creator` DELIVER). He may also edit the file himself. A row he removes is moved to the judge's `Old/`, never lost.

## GOLDEN SET
His past approvals and rejections are the test every judge must pass. His files never enter a skill folder (the plugin is pushed, and a cleaned copy goes public): each domain's cases are rows in the Mac-only manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/<domain>.md` (format: top of `tools/golden.py`). `golden.py` runs every case and every judge's planted-fault selftest, and prints bad caught and good passed per judge.
- His corrections and rejections must be caught. A piece he approves, now or then, passes as a floor, never as proof of top quality: he often approves only the best of what he got (15 Dec 2026). Old project work he approved is not a bar either (his words 14 Dec 2026: "some of them are not up to the quality i want"): its rows say "(not a bar)", show as notes and never loosen a check.
- A judge change (a check, a bar, a tool) ships only when `golden.py <domain>` shows no flip. A flip: fix the change, never the case.
- A new verdict of his on a judged piece (approved, or "this is bad" with the reason) becomes a golden row the same turn. A judge PASS that he then corrects is a judge miss: the most valuable golden row.
- A new Claude model: run `golden.py` again before the judges judge.
- A judge that passes a known-bad case is broken: say so and fix it before it judges again.

## LEARN (his words: "it find out i keep asking to correct the same mistake over and over again ... dont limit to more than once, even for mistake i asked to correct in only once time, it should and learn from that too")
At every `end` (`llllloc:end` STEP 5) on that session, and on "judge learn" over every session:
1. `python3 -I tools/learn.py --session <this session id>` (at `end`, under a second) or `--days 120` (all, about 10 s for 9 GB). It keeps his messages that correct something, tags each with the judge of the skills the turn before loaded, and writes `corrections.jsonl` and `faults.md` in `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/learning/` (one session: `sessions/<id>/`).
2. Read them as error analysis: work faults versus workflow talk, then named fault types per domain. Every correction is read, a single one too. At `end` Claude does this itself, for "judge learn" a fresh helper does.
3. Most corrections are already a rule in a maker skill or a lesson, or belong to one kind of project: those go through `llllloc:task-learn` THE LEAN TEST, never to a judge. Only an overall quality fault no checklist row covers (rule 5) becomes one queue card (`llllloc:task-learn` THE QUEUE, `queue.py add`), kind `skill`, owner `llllloc:judge-<domain>`, passes `his choice`, the new CHECKLIST row as its `draft`, his quoted words, date and session as `happened`. The same fault again merges into its card and counts up.
4. A check joins a judge only on his tick (APPLY), then `golden.py` runs. A "keep this judge check" card he rejects (red box): its row moves to the judge's `Old/` the same APPLY run.

## TOOLS
Hub `tools/`: `judgelib.py` (the shared contract: PASS, FAIL, UNKNOWN, ffprobe and ffmpeg helpers), `golden.py`, `learn.py`. Python 3.8+ and ffmpeg (`brew install ffmpeg`). Domain tools live in each judge's `tools/`. Optional heavy model: pyiqa (no-reference image quality, PolyForm Noncommercial licence, allowed) in the shared venv `~/.venvs/judge` (Python 3.12, locked by `tools/requirements-lock.txt`), a missing venv is UNKNOWN. Kinocut was tested and dropped on 14 Dec 2026: it missed 3 of 4 planted faults that plain ffmpeg caught.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

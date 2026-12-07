---
name: task-learn
description: "Deep-studies one finished llllloc thread and turns what went wrong, and what worked, into numbered changes to the workflow he can accept line by line. Measures the thread from its own transcript, finds the root cause of each correction (often a wrong rule inside a skill), names the one file that owns each fix, then applies only the lines he answers ok. Use when he sends only the word learn, types llllloc:task-learn, or asks to deep study a thread and suggest what to add to the workflow. Also runs a light study at every end that writes into the suggestions queue (from llllloc:end), and owns the queue's review page in llllloc note: 'build my review page' and 'apply my review'. Never runs on its own, never on a sentence that only contains the word learn, and never changes a file before his ok or tick."
---

# llllloc:task-learn (22 Oct 2026)

A thread that taught something pays for itself only when the lesson reaches the file that owns it. This skill finds those lessons, proves each with numbers from the thread, and hands them to him as short lines he answers with `ok`, `skip` or his own words.

## TOP RULES

1. Nothing changes before his answer. The study ends with `Nothing is changed. Reply to each line: ok, skip, or your words.` Why: a rule change alters every later thread, and that call is his.
2. Root cause before fix. Every finding names WHY it happened and quotes the line that caused it. Why: in the RB06 thread two of his corrections came from a wrong rule inside a skill. A new rule on top would have fought the wrong one.
3. Evidence is a tool result. A count, a time, a quote of his words, a file and line. "Felt slow" is not a finding. Never write a finding for something that did not happen.
4. Fix the old line before adding a new one. A rule that existed and was missed gets a check step with a go-back line, never more words (house rule). A wrong rule gets rewritten. Only a gap gets a new line, paid for by a cut.
5. Better, never bigger. At most 9 lines in the chat. The rest go to the study file under "Also seen" and to the queue, never dropped.

## STEPS

Copy this checklist into your notes and tick it:

```
- [ ] 1 Evidence gathered in one tool block
- [ ] 2 Moments listed: corrections, repeats, undos, waste, skips, wins
- [ ] 3 Root cause and owner file for each
- [ ] 4 Each fix checked against the files and the learn log
- [ ] 5 Study file written, reply sent. STOP.
- [ ] 6 His ok lines applied, each through its channel
- [ ] 7 Logged
```

### 1. Gather the evidence (one tool block, core rule 17)

- Run `python3 -I thread_scan.py` in this skill's Base directory. It reads this session's transcript, `~/.claude/projects/<folder key>/$CLAUDE_CODE_SESSION_ID.jsonl` (29 Oct 2026), which keeps every turn, also the ones a compacted chat forgot. It prints his messages with correction marks, every Skill call, the rule 9 and Loaded line checks, tool cost, errors, results over 20,000 characters, repeated calls and compactions.
- His exact words: a message the scan cut at 300 characters is read in full in the transcript.
- The learn log `llllloc_workflow/1_Lessons/Learn log.tsv`.
- Another session named: pass its id to the scan (find it with `mcp__ccd_session_mgmt__list_sessions`, untested, Mac test list).

No transcript: work from this session's context and say so in the study.

### 2. List the moments

Read the thread as a cost sheet. One line per moment, with its time:

| Kind | The sign |
|---|---|
| CORRECTION | He said no, wrong, again, I said, you skipped |
| REPEAT | He asked for the same thing twice |
| UNDO | He rejected or reverted something made |
| WASTE | A result over 20,000 characters, a call made twice, a compaction, a round trip that bought nothing |
| SKIP | A rule 9 or Loaded line failure from the scan, research or a check that did not run |
| WIN | A method that worked first time, a measured result he approved |

Wins count. A method that worked is worth keeping as much as a mistake is worth fixing.

### 3. Root cause and owner

For each moment ask why, up to three times, until the answer is a file, a missing file, or a program fact. Then put it in one class:

| Class | Meaning | The fix goes |
|---|---|---|
| WRONG RULE | A skill or file told Claude the wrong thing | Rewrite that line. Quote file and line (`grep -n`) |
| MISSED RULE | The rule exists and was skipped | A check step with a go-back line, or a TESTSET line |
| MISSING RULE | No file covers it | One dated line in the owner, paid for by a cut |
| TOOL TRAP | A program behaves in a way Claude did not know | `4_Lessons/Programs/<Program>/` (THE LEAN TEST) |
| METHOD | A craft method that worked better | The job's method file, or `4_Lessons/Craft/` or `Prompts/` |
| COST | Time or tokens spent for nothing | The step or tool skill that caused it |

THE LEAN TEST picks skill or lesson, then `llllloc:task-workflow-best-practices` UPDATE step 1 the file: one home per rule. Every finding ends in one of three ways: a file fix, a TESTSET line (`llllloc:task-skill-creator` kit), or no change.

### 4. Check each fix before it is shown

1. `grep` the key words across the skills (`llllloc/2_Skills/`, the master of the plugin), the core rule and the method files. Found: it is a MISSED or WRONG rule, not a missing one.
2. Read the learn log. A fix applied before whose fault came back means the fix did not work: propose a check step or a test, never the same words again. A line he skipped before is not offered again unless the fault grew.
3. A fix with no clear answer gets research (`llllloc:task-research`) and a label: DOCS, PRACTITIONER or HYPOTHESIS. A HYPOTHESIS names the test that settles it.
4. Rank by effect: times it happened, multiplied by what it cost him (a round of his notes beats a wasted call).

### 5. Write the study, reply, stop

The study file is `LEARN_<thread title>_<YYMMDD>.md`, written straight to `llllloc_workflow/5_Old reports/` and sent with `llllloc:task-sending-files`. It holds, in this order:

1. What went wrong, and why: one table, moment, times, class, root cause.
2. Suggestions that pass THE LEAN TEST, biggest effect first, grouped by `passes`; the lessons it filed, one line each. Each: the change in one line, the owner file, the new text drafted in full, what it buys with a number, its label.
3. What worked and why: the wins worth keeping.
4. Also seen: findings that did not make the top 9.
5. Only he can decide: choices that change his goal.
6. `Nothing is changed. Reply to each line: ok, skip, or your words.`

The chat reply: the main finding in two sentences, then the top suggestions as numbered lines of 15 words or fewer, each line able to stand alone, so he can reply to each one. Then the rule 1 closing line. Stop and wait.

### 6. Apply what he answers

- `ok` or his words: apply through the channel `llllloc:task-workflow-best-practices` names for that part. A skill change goes through `llllloc:task-skill-creator` DELIVER. A method file is edited in place, its old copy in `Old/`. A core rule change: the full draft in the chat, then that skill's core rule row on his yes.
- `skip`: change nothing.
- A line he does not answer goes to the queue (`queue.py add`, THE QUEUE), so nothing found is lost.
- Every answered line, ok or skip, gets one row in the learn log.
- Check: count the ok lines against the changes made. One is missing: go back to step 6.

### 7. Log

1. Append to `llllloc_workflow/1_Lessons/Learn log.tsv` (queue lines get their row from `queue.py` itself), one row per suggestion: `date | thread | finding | class | owner file | ok or skip`. No file yet: start it with that header.
2. Append one dated section to `Lessons_Workflow.md`: what the study found, what changed.
3. His exact words go to `Your words.md`.

## THE QUEUE (18 Nov 2026, his words: learn at every end, queue the suggestions, "review and tick them later")

Every workflow suggestion waits in one queue on the Mac until he ticks it on his review page. A change he orders in words in a chat is still done at once. Data, Mac only: `llllloc_workflow/1_Lessons/Suggestion queue/` (`queue.jsonl` the queue, `ledger.jsonl` every event, `QUEUE.md` a readable view). Tool: `queue.py` beside this file, always run from the Mac master:

```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Workflow skills/task-learn/queue.py" <add FILE.json | page | approved | mark Q<n> applied <hash> | list | count | test>
```

Scope is every part of the workflow, one kind tag each: `core` `router` `skill` `hook` `folders` `connector` `schedule` `memory` `note`. A suggestion that installs an outside skill, plugin or MCP says its SkillSpector scan comes first (`llllloc:project-workflow` section 3).

| Mode | When | Does |
|---|---|---|
| END STUDY | `llllloc:end` STEP 5, every end | First read `friction notes.md` (FRICTION NOTE below). Then steps 1 to 4 above, light: `thread_scan.py --brief` (a quarter second, about 6,000 characters on a 94 MB chat) and the six WRAP-UP questions of `llllloc:task-workflow-best-practices`. Every real finding passes THE LEAN TEST: a lesson is written now, a rule becomes a card, one per root cause, no cap (his words 18 Nov 2026), through a scratch JSON and `queue.py add`. Never applies. Target: about 2 minutes |
| REVIEW PAGE | "build my review page", "review my suggestions" | `queue.py page`: reads his ticks first, then refreshes the llllloc note page `0_Claude/Workflow update/Review`, grouped by `passes`, biggest score first. Reply: the open count |
| APPLY | "apply my review" | The steps below |

FRICTION NOTE, MID-JOB (6 Dec 2026, his yes; Uber's agents file their own bug reports, uber.com/blog/optimizing-ubers-agent-skills). The moment a skill line, a path or a tool proves wrong during a job, append one line and go on with the job: `printf '%s\n' "<date time> | <skill or tool> | <what was tried, what happened, what would fix it>" >> "$HOME/Desktop/Claude/llllloc_workflow/1_Lessons/Suggestion queue/friction notes.md"`. No card, no fix and no reply line at that moment. END STUDY turns each line into a card or a lesson through THE LEAN TEST, then moves the read lines to `Suggestion queue/Old/friction notes_<YYYY-MM-DD>.md`. The router carries the pointer, because this skill is not loaded mid-job.

THE LEAN TEST (29 Nov 2026, his words: "in the skill i prefer keeping only the rules that's matter a lot for every job and the rest can go to lessons or experience file and get pulled out only when needed to"). Its one home is here. It runs on every new rule or suggestion, wherever it comes from: an end study, `learn`, a workflow review, a health check, an outside update, his correction in a chat. In this order:
1. `grep` the skills and lessons. Already there and nothing contradicts it: no card.
2. A wrong line in a skill: a card, `passes: wrong line`. A fault in a script or hook: `passes: fault`.
3. It matters on every job that loads that skill: a card, `passes: every job`. Both name in `replaces` the old line they cut or rewrite.
4. A setup, connector, schedule or memory change only he can decide: `passes: his choice`.
5. Anything else: one line in the lesson file (`llllloc:end` STEP 3 table; side sessions: `llllloc_workflow/1_Lessons/Side sessions.md`), no tick. Check: a skill lists that folder. None does: the card is the pointer line only.
Exception: he says in words to put it in a skill.
Before a card: `queue.py list`. The same fault is open in other words: reuse its `key`, so it merges. `queue.py add` refuses a card without `passes`, and the page groups by it.

A suggestion is a card he reads before he ticks (18 Nov 2026, his words: "explain it more in detail ... what happened? why ... what problem does it fix? how does it fix it?"). Simple words, short sentences, real times and numbers, every tech word explained once; code words only in `draft`. The JSON list fields: `passes`, `replaces` (THE LEAN TEST), `kind`, `owner` (the file or skill), `title` (a plain headline: what changes for him), `happened` (the moment, with its time and numbers), `cause` (why it happened), `problem` (what it costs him if left), `fix` (how the fix works), `after` (what he will notice), `risk` (what could go wrong, how to undo), `label` (TESTED, DOCS, PRACTITIONER or HYPOTHESIS, with `test`: what would prove a guess), `draft` (the exact new text), `impact` (1 small, 2 medium, 3 big: a round of his notes is 3), `key` (a short slug: the same fault gets the same key). `queue.py edit` rewrites a card already queued.

On the page (29 Nov 2026, his words): the green box = yes, the red box = rejected, never offered again (typed `no` still works). His other words on a line are read too and win over the draft. Untouched, or both boxes on = waits. The boxes are `review_boxes.js`, a SiYuan JS snippet that `queue.py page` installs and refreshes.

APPLY:
1. `queue.py approved` (it reads the page first) lists the ticked lines.
2. Apply each through its channel in `llllloc:task-workflow-best-practices` THE PARTS: a skill through `llllloc:task-skill-creator` DELIVER (commit and push), the core rule as its full new text in the chat and only on his yes to that text, an outside install only after its scan and his yes.
3. `queue.py mark Q<n> applied <short hash>` writes the result on his page line, moves the line at once to today's Done page and writes the Learn log row. A ticked line that proves wrong while applying: `mark Q<n> rejected "<why>"` and tell him.
4. Check: every ticked line is marked. One is not: go back to step 2.
5. `queue.py page`. The script does the tidy work itself, so nothing rests on memory (his words 18 Nov 2026: "so you can always remember"): decided lines live on day pages `Review/Done/<YYYY-MM-DD>`, every page that holds sub pages shows each as a card, an empty group heading goes to `_DELETE`. Never deleted. Check: its `cards:` line printed; missing: run `page` again.

`queue.py test` proves the round trip on the real page (tick, `no`, red box, both, rewrite, all put back): run it after any change to `queue.py` and after a SiYuan update.

## WITH END

`learn` comes before `end`. When `end` runs after `learn`, its END STUDY and workflow lesson are already done: `llllloc:end` writes `Workflow: see learn` and moves on.

## THE REPLY

The two-sentence finding, the numbered lines, the closing line, then the router STEP 4 Loaded and Time lines.

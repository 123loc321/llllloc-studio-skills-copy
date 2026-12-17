---
name: task-split
description: "Split task mode. Makes the first session of a job its lead: it breaks the job into parts, maps which parts run together and which wait for another part (a reference read before the build), shows him the plan as waves, starts nothing before his go, then starts each wave as nested sessions on Opus 5.5 medium (another model only on his word). Each nested session fires background helpers for every step that can run apart. The lead keeps the plan file, merges the reports and runs the final check. The goal: the fastest, most effective finish with no loss of quality. Use when he types split or split task, when he asks to split a job into nested sessions, or when /llllloc:router sees a job with two or more parts that can run apart. Owns the SPLIT rules. Not for a small job of one part, which the lead does itself with helpers. Never starts a nested session without his go."
---

# llllloc:task-split (11 Dec 2026)

Words: the LEAD is the first session of a job; a LANE is one nested session it starts. His words, 11 Dec 2026: the lead session is the first thread of a project, it does not do the work, it divides the task into nested sessions, they report back, and it is the orchestrator. He confirms the order first. This skill holds the SPLIT rules that lived in `llllloc:project-workflow` section 4 until 11 Dec 2026.

## TOP RULES

0. **THE GOAL OF EVERY SPLIT (11 Dec 2026, his words: "help me finish any given task, or answer me in the fastest and most effective way possible, without hurting the quality of the output").** Every choice below serves it. There is no fixed pattern: split however gives the most speed, efficiency, quality and creativity (11 Dec 2026, his words: "no need to come up with a fixed patterns ... split what ever you want"). A split that is slower, costs more for no gain, or lowers quality is not made: say so in one line and do it the faster way.
1. **Nothing starts before his `go`.** The plan card comes first. A change he types ("merge B and C", "C on high") gives a new card, then his `go`. Why: he decides the order, and a wrong split spends a whole session of his plan limit.
2. **The lead plans, briefs, starts, relays, merges and checks. It does not do the job's work.** Exception, the SMALL job: one part, or one chain of steps on one file, about 10 minutes or less. Say `Small job: I do it here.` in one line and do it, with helpers. His word `split` on a small job still gets a plan card. Why: a nested session costs a full session of setup. Pilot, 11 Dec 2026: a 76-skill size audit took about 6 minutes plus his click as 3 nested sessions, and 3 min 36 s as one helper alone, with the same result.
3. **Speed comes from the critical path, not from more sessions.** Start the longest chain of waiting parts first. At most 5 working nested sessions at once and 10 per message (app limit, 10 Dec 2026). A new kind of job starts with 2 or 3. Extra lanes wait as `BRIEF.md` until a lane is idle.
4. **One owner per file.** Lanes share no file. One `.aep`, `.prproj`, Figma page or deck section has one owner at a time; the others work in their own copy, comp, section or output folder, and the lead merges. File rules per job: `llllloc:project-creatives` LANES, `llllloc:project-code` rule 5. A code lane gets its own worktree (`use_worktree: true`).
5. **Lock upstream, then fan out.** Shared choices (the `DesignSystem_<Name>_V<N>.md`, the reference sheet, the spec, a method every lane uses) are built by one lane, approved by him at real size and speed, and only then sent to the lanes that use them. Why: spreading numbers he had not seen cost two extra rounds (1 Nov 2026).
6. **The lead runs at high effort, every lane on Opus 5.5 medium (11 Dec 2026, his ok).** Pass `model` and `effort: "medium"` in every `start_session`, `context: "fresh"`, with a brief and a `background`. Another model or effort only on his word. A child can never run above the lead's own model or effort.
7. **Helpers fire on their own (11 Dec 2026, his words: "auto fire up sub agents if possible too").** Every nested session, and the lead on a small job, sends each step that can run apart (reading, research, frame or reference analysis, batch files, checks) to background helpers (Agent tool) in one block, without asking. Helpers run on the session's own model unless he names another. A step that writes a shared file stays with the session itself.
8. **A lane never becomes a lead.** A session started as a lane splits its own parts with helpers. When it truly needs more sessions, it sends the lead the plan (parts, owners, briefs) and the lead starts them. Why: only the lead holds the plan, and the app refuses a start on a turn it began itself (pilot, 11 Dec 2026).
9. **He is asked at four points only:** the plan, the upstream lock, a paid or irreversible step, the final pick. Everything else runs without asking.

## STEPS

Copy this checklist into the status list and tick it:

```
- [ ] 1 State read
- [ ] 2 Parts listed
- [ ] 3 Waves built
- [ ] 4 Plan card shown, LEAD-PLAN.md written. STOP for go.
- [ ] 5 Wave 1 started
- [ ] 6 Reports read, next waves started
- [ ] 7 Merged and checked
- [ ] 8 His pick
```

1. Read `*_CLAUDE/STATE.md`, the newest handoff and `llllloc_workflow/1_Lessons/Side sessions.md`. Never state where a job stands from your own summary.
2. List the parts as deliverables. Together they cover the whole ask with no overlap. For each: what it needs from another part, the files it owns, its skills, its done test, its time.
3. Build the waves. Wave 1: parts that need nothing unfinished. Wave 2: parts whose needs wave 1 meets. And so on. THE SPLIT TEST: a part gets its own session only when he wants to OK what comes before it, when it would flood the lead with reading, when it needs fresh eyes, or when it is independent and longer than about 10 minutes. Otherwise it stays in the lane before it as a next step: sequential steps of the same work lose context at every handoff (Anthropic, 23 Jan 2026). An app only one session can drive at a time (After Effects, Premiere, the render queue) is a LOCK: lanes that need it go one after another.
4. Check the waves: every part of the ask sits in one lane, no file has two owners, no LOCK is in two lanes of one wave. A miss: go back to step 2. Then show THE PLAN CARD. Put each lane in the status list as its own step (`update_plan`, with its `session` name once started). Write `*_CLAUDE/LEAD-PLAN.md`. Stop until his `go`.
5. On `go`: check that every app a lane needs answers and has this job's own file open (11 Nov 2026: a wrong open `.aep` stops every lane). Write each brief to the lane's own folder: `*_CLAUDE/lanes/<name>/BRIEF.md`, or a motion part's `**_MOTION/P<n>/_STATE/`. Start wave 1 in one message, `initiation: "user_asked"`.
6. A lane ends its turn and the app wakes the lead. A wake is not a done: a lane's turn ends while its helpers still run ("waiting for the helpers", pilot 11 Dec 2026). Act only on its `REPORT.md` on disk, never on the chat note (5 of 13 notes came back cut, 11 Dec 2026). Add one progress line to `LEAD-PLAN.md`: done, stuck or next. A lane stuck twice: replan and tell him. Then start the next wave whose needs are met, in this order: (a) on his own message (his OK at a gate) the lead starts it, no click; (b) on a turn the app started (a lane's report), send the next brief by message to an idle lane that already holds the right context: no click, and its reading carries over; (c) no lane fits: post the wave as cards and tell him in one line to click Start. A start on a turn the app began is refused (pilot, 11 Dec 2026). A lane that fails its check goes back with the exact faults, twice at most, then he is asked.
7. Merge and check. The lead alone writes the shared files: STATE, DECISIONS, FEEDBACK-LOG on a creative job or HIS-WORDS on a code job (each lane's part 11 lines, after a repeat check; decision numbers renumbered after the file's real last number). Then the judges of every domain the output touches, against his goal: `llllloc:judge` THE LOOP (a fresh helper, measured checks, a list of every check it ran).
8. Show the result for his pick. The family ends with `llllloc:end` NESTED SESSIONS.

While lanes run:
- A correction from him goes the same turn to project memory and to every lane it touches (`SendMessage` to its `local_` id), and the reply names each lane it went to.
- A message cannot reach a lane until its first turn ends (pilot, 11 Dec 2026: "still starting"). So the brief is complete at the start. A plan change: message the lane at once, then read its next report against every change and resend what it does not mention.
- A lane's idea that breaks a locked rule stays in that lane until he decides.

## THE PLAN CARD

Strict shape. Simple words, no tool names.

```
**Split plan: <job> · <n> nested sessions in <w> waves · about <t> (one session alone: about <t1>, best possible speed-up <x> times)**
Wave 1, together:
- A <name>: <what it makes> → <output file> · done when <check>
- B <name>: ...
Wave 2, after A:
- C <name>: uses A's <file> → <output> · done when <check>
Not split, and why: <the steps that stay in one lane>.
Last, me: merge, <the check>, then your pick.
You decide at: this plan, <the lock>, <a paid step>, the final pick.
Reply go, or change it.
```

The speed-up is the total work divided by the longest chain of waiting parts, never a guess. Every lane and its helpers run on Opus 5.5 medium unless the card says another model he asked for. A start on his own message needs no click from him; a wave started by card needs one click (pilot, 11 Dec 2026).

## THE BRIEF

Every lane, in this order. History does not carry over, so the brief holds everything.

1. Mission in one line. Intent: why, and what good looks like for him.
2. Locked choices, quoted word for word with their file path, each marked checked or suggested. Open `DECISIONS.md` itself just before writing (never from memory or a compact summary) and copy every active line the lane touches. Every name the lane will make (sequence, render, export, frame) is written in the brief from `llllloc:task-files-organize` THE VERSION COUNT: work from client feedback is the next whole number (V1.9 to V2), never V1.10. Why: a brief written from memory after compacting named a client round V1.10 (14 Dec 2026).
3. Inputs: exact paths from a listing, and the upstream lane's `REPORT.md`. A "not possible" line is a claim to test once, never a fact.
4. You own: these files or folders. Never touch: the rest.
5. Load these skills, and his research prompt word for word (`llllloc:task-research` research-prompt.md). The one route: program, connector, model.
6. Fire background helpers (Agent tool) on your own for every step that can run apart, sent in one block. Do not start nested sessions, unless he asks you there.
7. Done test: the tool check that proves it.
8. Ask him only before a paid or irreversible step, or when this brief conflicts with a file: then stop and say so. Everything else: go.
9. Report: write `REPORT.md` in your lane folder: status (done, blocked or partial), files made, check numbers and the frames to open, decisions you made that the brief did not, open questions, part 11 lines for shared files. Then stop. Your end-of-turn report reaches the lead by itself.

## LEAD-PLAN.md

One file in `*_CLAUDE/`, the lead's only memory of the run:
- Ledger: goal in his words, locked files, known facts, open questions.
- Table: `ID | lane | needs | owns | output | model | done test | status`.
- Progress log: one line per report, `time | lane | done, stuck or next | what changed`.

## WHAT HE CAN EXPECT

Said once, in the first plan card of a thread, in one line: the waiting parts (his OKs, the reference read, the merge, renders) cap the gain, and every nested session uses his plan limit like a full session (multi-agent work uses 3 to 10 times the tokens, Anthropic, 23 Jan 2026). Real times go in `LEAD-PLAN.md` so later cards estimate from measured runs.

---
name: task-script-en
description: "Writes English video hooks and full scripts that stop the scroll and hold viewers to the end, for Reels, TikTok, Shorts and long YouTube, for any kind of work: brand ads, creator posts, studio showreels, tutorials, stories. Designs the opening as a shot (frame 0, text on screen, first spoken words, sound), writes the body line by line, gates it with a hook check, a critique rubric and an English anti-AI pass, reviews flops, and on every job studies top creators of the niche by itself when no recent style sheet fits. Use when he asks for an English hook, video script, VO, caption, a why-did-this-flop review, or to learn from English-language creators. Runs on its name, or when /llllloc:router picks it. Never copies a creator's words, never invents a number or proof, and never promises views. Vietnamese scripts belong to llllloc:task-script-vn. AI model prompts and shotlists belong to llllloc:task-prompt."
---

# llllloc:task-script-en (24 Nov 2026, split from task-script)

Writes the words and the opening shot of an English video so the right viewer stays to the end. Vietnamese is its own skill, `llllloc:task-script-vn` (his words 24 Nov 2026: one for EN, one for VN, so they do not pile up or clash). Research: `llllloc/5_Research cache/deep research/reports/Hook and retention writing skills.md`. Credits and licenses: [CREDITS.md](CREDITS.md). Test prompts, read when this skill changes: [TESTS.md](TESTS.md).

## TOP RULES

1. **Think from the viewer, never from a formula.** Why: Claude copies the steps of hook videos (bold claim, numbered list, call to action) and loses the thinking behind them. Check: if the script still works with the subject swapped for another, start again from the viewer.
2. **The opening is a shot, not a sentence.** Frame 0, the text on screen, the first spoken words and the sound say one thing. Why: viewers read the picture and the text before they process speech, and many watch on mute.
3. **Each line earns the next.** Line 1 sells line 2, line 2 sells line 3. Why: short form is judged one line at a time, and nobody hears a payoff behind a flat line. A line that sells nothing is cut.
4. **Never invent proof.** Every number, result, name, quote and before and after comes from the brief, his material or a source. Missing: write `[NEED: ...]` in the script. Why: a fake number gets caught, kills trust and can break a client's legal rules.
5. **Earn the watch, never force it.** No fake "wait till the end", no promise the body does not pay, no open question left unanswered. Why: bait raises the first seconds and kills satisfaction, and no evidence supports forcing.
6. **Learn from top creators on every job, copy methods never words** (his words 24 Nov 2026: auto do it every time). Step 3 reuses a fitting style sheet or studies by itself. Quotes in a sheet stay under 15 words. Why: their words are theirs, and a copied hook sounds like everyone who copied it.
7. **Never promise views or a retention number.** Say what tends to work and how to test it.

## PICK THE JOB

| Job | Read |
|---|---|
| Hooks only: a batch of openings | [hooks.md](hooks.md) |
| A short script, up to 3 minutes (Reels, TikTok, Shorts) | [hooks.md](hooks.md), then [body.md](body.md) |
| A long YouTube script | [body.md](body.md) LONG, then [hooks.md](hooks.md) for the first 30 seconds |
| Review a script, a hook or a video that flopped | [critique.md](critique.md) |
| Learn from creators: AUTO inside every job, FULL when he names creators | [creator-study.md](creator-study.md) |
| The last pass on every script | [slop.md](slop.md) |

## STEPS

Copy this checklist into the work and tick it.

```
- [ ] 1 Brief
- [ ] 2 Idea test
- [ ] 3 Style sheet: reuse, or study by itself
- [ ] 4 Openings
- [ ] 5 Hook gate
- [ ] 6 Body
- [ ] 7 Judge
- [ ] 8 Anti-AI pass and timing
- [ ] 9 Deliver
```

1. **Brief.** One viewer (who, what they already know, what they want), one promise, platform, length, niche, goal (reach, saves, sends, a sale), and the proof and footage that really exist. A missing piece that would change the opening: ask one question. Otherwise state the assumptions in one line and go. A shot the script needs does not exist yet: write its spec as a `[NEED]` and give a fallback opening that uses only what exists.
2. **Idea test.** Write the promise in 10 words or fewer. Write A (what the viewer expects) and B (what the video shows). Neither comes: the idea is weak, so say so and offer two sharper angles. Go back to step 1 with his pick.
3. **Style sheet.** Look in `llllloc/4_Lessons/Craft/Scripts/Creators/EN/`, and, in a client job, in its `*_CLAUDE/2_References/`. A sheet that fits (creator-study.md WHEN AUTO RUNS): use it. None fits: run AUTO in [creator-study.md](creator-study.md) now, then use the new sheet. AUTO fails soft: write from the principles alone and say so. A script for his own voice also reads `llllloc/4_Lessons/Craft/Scripts/Working with his own notes.md`.
4. **Openings.** Write 3 to 6 openings, each a different hook type, each as a frame timeline ([hooks.md](hooks.md)).
5. **Hook gate.** Run the 8-point check in [hooks.md](hooks.md) on each opening. A miss: rewrite that opening and check it again. Pick the strongest and give one line on why.
6. **Body.** Write it with [body.md](body.md): every spoken line has its own visual.
7. **Judge.** `llllloc:judge-words` checks the script ([critique.md](critique.md) is its eye pass).
8. **Anti-AI pass and timing.** Run [slop.md](slop.md). Time the voice-over: count the words at the sheet's talk rate, or at about 3.5 words per second for fast creator talk (School of Motion Shorts measured 3.6 to 3.7, 24 Nov 2026) and 2.5 for a calm brand voice. Add every silent beat in the script and about 10% for breaths. Mark the time as counted, not read aloud. Over the target length: cut lines, never speed up the read. Well under it: never pad with words. Fill with motion beats that show proof, or offer a shorter cut.
9. **Deliver.** OUTPUT below.

## OUTPUT

The script is a table. A sensible default: adapt the columns to the job.

```
<TITLE> | <platform> | English | <runtime> | hook type: <type>
Viewer: <one line>   Promise: <10 words or fewer>   A -> B: <expect> -> <show>
Style sheet: <path, reused or studied now> | studied: <creators>

| Time | Voice | On screen (picture and motion) | Text on screen | Sound |
|------|-------|--------------------------------|----------------|-------|
| 0.0  |       |                                |                |       |

Viewer question after the hook: <one question>
Gate: <8 of 8 per opening>   Critique: <the score line from critique.md>
Timing: <seconds of voice>, counted or read aloud
[NEED]: <every missing proof, number or shot>
Test card: opening A vs opening B on the same body. Read <the number for this platform> after <48 hours for short, 7 days for long YouTube>.
```

- The best opening sits in the script. The other openings that passed the gate follow it as short frame timelines.
- Where it goes: in the chat as copy blocks. In a client job, also saved as `*_CLAUDE/4_Story/Script_<Name>_V<N>.md` (`llllloc:project-creatives`). A new version is a new file.
- He wants the same video in Vietnamese too: `llllloc:task-script-vn` writes it from the brief, never by translating this script.
- A shotlist or AI video prompts made from the script: hand off to `llllloc:task-prompt`.

## PLATFORMS

Start here, then adapt. These are habits that tend to work, not platform rules. Read the numbers at the same age for every video: 48 hours for short, 7 days for long YouTube, a starting default.

| Platform | Start length | Hook window | The number to read after posting |
|---|---|---|---|
| Instagram Reels | 15 to 45 s | first 1 to 3 s | Reels skip rate (skips in the first 3 s), sends per reach, average watch time |
| TikTok | 15 to 60 s | first 1 to 3 s | the 2 to 3 s point of the retention curve, watched full video |
| YouTube Shorts | 15 to 60 s, up to 3 min | first 1 s | Stayed to watch, engaged views |
| Long YouTube | 6 to 20 min | title, thumbnail and the first 30 s | click rate, intro retention at 30 s, average view duration |

## THE LEARNING LOOP

When he shares how a video did, add one line to `llllloc/4_Lessons/Craft/Scripts/Hook bank.md`: date, platform, language, hook type, what frame 0 showed, the number he read, the link. Why: our own results beat any outside rule, and step 3 reads the bank beside the sheets. Save the mechanism, never the client's private numbers in a universal file: a client result goes in that job's `*_CLAUDE/FEEDBACK-LOG.md`, with one line in the bank that names no client.

---
name: task-script-vn
description: "Writes Vietnamese video hooks and full scripts (kịch bản video) that stop the scroll and hold viewers to the end, for TikTok, Reels, Shorts and long YouTube, for any kind of work: brand ads, shop and creator posts, studio showreels, tutorials, stories. Writes natively in Vietnamese in one chosen voice (north or south), designs the opening as a shot (frame 0, text on screen, first spoken words, sound), writes the body line by line, gates it with a hook check, a critique rubric and a Vietnamese anti-AI pass, times it in syllables, reviews flops, and on every job studies top Vietnamese creators of the niche by itself when no recent style sheet fits. Use when he asks for a Vietnamese hook, script, VO, caption, a flop review, or to learn from Vietnamese creators. Runs on its name, or when /llllloc:router picks it. Never translates from English, never copies a creator's words, never invents a number or proof, and never promises views. English scripts belong to llllloc:task-script-en."
---

# llllloc:task-script-vn (24 Nov 2026, split from task-script)

Writes the words and the opening shot of a Vietnamese video so the right viewer stays to the end. English is its own skill, `llllloc:task-script-en` (his words 24 Nov 2026: one for EN, one for VN, so they do not pile up or clash). Research: `llllloc/5_Research cache/deep research/reports/Hook and retention writing skills.md`. Credits and licenses: [CREDITS.md](CREDITS.md). Test prompts, read when this skill changes: [TESTS.md](TESTS.md).

## TOP RULES

1. **Write natively in Vietnamese.** Write from the brief in Vietnamese, never from an English draft. Why: translated frames are a top sign of AI in Vietnamese (the sourced list is in slop.md). Check: no English script exists behind it.
2. **One voice, one set of particles.** North or south, and an age, named in the header ([voice.md](voice.md)). Why: a listener hears mixed particles at once as fake.
3. **Think from the viewer, never from a formula.** Why: Claude copies the steps of hook videos and loses the thinking behind them. Check: if the script still works with the subject swapped for another, start again from the viewer.
4. **The opening is a shot, not a sentence.** Frame 0, the text on screen, the first spoken words and the sound say one thing. Why: viewers read the picture and the text first, and many watch on mute.
5. **Each line earns the next.** Why: short form is judged one line at a time. A line that sells nothing is cut.
6. **Never invent proof.** Every number, result, name, quote and before and after comes from the brief, his material or a source. Missing: `[NEED: ...]`. Why: a fake number gets caught and can break a client's legal rules.
7. **Earn the watch, never force it.** No bait opener (slop.md lists them), no promise the body does not pay. Why: bait kills satisfaction, and no evidence supports forcing.
8. **Learn from top Vietnamese creators on every job, copy methods never words** (his words 24 Nov 2026: auto do it every time). Step 3 reuses a fitting style sheet or studies by itself. Quotes in a sheet stay under 15 words.
9. **Never promise views or a retention number.**

## PICK THE JOB

| Job | Read |
|---|---|
| Hooks only: a batch of openings | [hooks.md](hooks.md) |
| A short script, up to 3 minutes (TikTok, Reels, Shorts) | [hooks.md](hooks.md), then [body.md](body.md) |
| A long YouTube script | [body.md](body.md) LONG, then [hooks.md](hooks.md) for the first 30 seconds |
| Review a script, a hook or a video that flopped | [critique.md](critique.md) |
| Learn from creators: AUTO inside every job, FULL when he names creators | [creator-study.md](creator-study.md) |
| The voice: north or south, particles, everyday words, speed, text on screen | [voice.md](voice.md) |
| The last pass on every script | [slop.md](slop.md) |

## STEPS

Copy this checklist into the work and tick it.

```
- [ ] 1 Brief and voice
- [ ] 2 Idea test
- [ ] 3 Style sheet: reuse, or study by itself
- [ ] 4 Openings
- [ ] 5 Hook gate
- [ ] 6 Body
- [ ] 7 Judge
- [ ] 8 Vietnamese anti-AI pass and timing
- [ ] 9 Deliver
```

1. **Brief and voice.** One viewer (who, what they already know, what they want), one promise, platform, length, niche, goal (reach, saves, sends, a sale), and the proof and footage that really exist. Pick the voice with [voice.md](voice.md). A missing piece that would change the opening: ask one question. Otherwise state the assumptions in one line and go. A shot the script needs does not exist yet: write its spec as a `[NEED]` and give a fallback opening.
2. **Idea test.** Write the promise in 10 words or fewer, in Vietnamese. Write A (what the viewer expects) and B (what the video shows). Neither comes: the idea is weak, so say so and offer two sharper angles.
3. **Style sheet.** Look in `llllloc/4_Lessons/Craft/Scripts/Creators/VN/`, and, in a client job, in its `*_CLAUDE/2_References/`. A sheet that fits (creator-study.md WHEN AUTO RUNS): use it, its measured speed too. None fits: run AUTO in [creator-study.md](creator-study.md) on Vietnamese creators of the niche, with `--lang vi`. AUTO fails soft: write from the principles alone and say so.
4. **Openings.** Write 3 to 6 openings, each a different hook type, each as a frame timeline ([hooks.md](hooks.md)).
5. **Hook gate.** Run the 8-point check in [hooks.md](hooks.md) on each opening. A miss: rewrite and check again. Pick the strongest and give one line on why.
6. **Body.** Write it with [body.md](body.md): every spoken line has its own visual. Split long written sentences into short spoken clauses.
7. **Judge.** `llllloc:judge-words` checks the script ([critique.md](critique.md) is its eye pass).
8. **Vietnamese anti-AI pass and timing.** Run [slop.md](slop.md). Count the syllables (tiếng) at the speed in [voice.md](voice.md), or at the sheet's measured speed, and mark the time as counted, not read aloud. Over the target length: cut lines, never speed up the read. Well under it: never pad with words. Fill with motion beats that show proof, or offer a shorter cut.
9. **Deliver.** OUTPUT below.

## OUTPUT

The script is a table. A sensible default: adapt the columns to the job.

```
<TÊN> | <platform> | Tiếng Việt, giọng <Bắc or Nam>, <age> | <runtime> | hook type: <type>
Viewer: <one line>   Promise: <10 words or fewer>   A -> B: <expect> -> <show>
Style sheet: <path, reused or studied now> | studied: <creators>

| Time | Voice | On screen (picture and motion) | Text on screen | Sound |
|------|-------|--------------------------------|----------------|-------|
| 0.0  |       |                                |                |       |

Viewer question after the hook: <one question, in Vietnamese>
Gate: <8 of 8 per opening>   Critique: <the score line from critique.md>
Timing: <syllables> tiếng, <seconds>, counted or read aloud
[NEED]: <every missing proof, number or shot>
Test card: opening A vs opening B on the same body. Read <the number for this platform> after <48 hours for short, 7 days for long YouTube>.
```

- The script lines are in Vietnamese. The notes around them may be in English for him.
- The best opening sits in the script. The other openings that passed the gate follow it as short frame timelines.
- Where it goes: in the chat as copy blocks. In a client job, also saved as `*_CLAUDE/4_Story/Script_<Name>_VN_V<N>.md` (`llllloc:project-creatives`). A new version is a new file.
- A shotlist or AI video prompts made from the script: hand off to `llllloc:task-prompt`.

## PLATFORMS

Start here, then adapt. These are habits that tend to work, not platform rules. Read the numbers at the same age for every video: 48 hours for short, 7 days for long YouTube, a starting default.

| Platform | Start length | Hook window | The number to read after posting |
|---|---|---|---|
| TikTok | 15 to 60 s | first 1 to 3 s | the 2 to 3 s point of the retention curve, watched full video |
| Instagram Reels | 15 to 45 s | first 1 to 3 s | Reels skip rate (skips in the first 3 s), sends per reach, average watch time |
| YouTube Shorts | 15 to 60 s, up to 3 min | first 1 s | Stayed to watch, engaged views |
| Long YouTube | 6 to 20 min | title, thumbnail and the first 30 s | click rate, intro retention at 30 s, average view duration |

## THE LEARNING LOOP

When he shares how a video did, add one line to `llllloc/4_Lessons/Craft/Scripts/Hook bank.md`: date, platform, language, hook type, what frame 0 showed, the number he read, the link. Save the mechanism, never the client's private numbers in a universal file: a client result goes in that job's `*_CLAUDE/FEEDBACK-LOG.md`, with one line in the bank that names no client.

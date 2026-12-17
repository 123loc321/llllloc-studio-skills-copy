# llllloc:task-vo-to-srt-subtitle — 261008_v1
- SKILL.md unchanged.
- Rebuilt the five files the skill names and did not have: `scripts/build_srt.py`, `references/pipeline.md`, `vocabulary.md`, `caption-rules.md`, `glossary.md`. The first copies were lost when the skill was renamed.
- The script was tested on made-up Whisper files only, not on a real film.
- The fixes file has a new shape (caption-rules.md, THE FIXES FILE). An older fixes file must be rewritten.
- 16 Oct 2026, his pick "Words and lead-ins": 5 capital lead-ins and 1 lines with shouting words turned into plain case. Headers kept. Only letter case changed. Previous version in Old/261016_before_caps.
- 29 Oct 2026: Mac-first for the Code tab (round 76). Cloud paths, device tools, the To Mac pipeline and save cards replaced by Mac paths, file cards and the Desktop round folder. His yes in the migration session.
- 14 Dec 2026 tool lock: openai-whisper fallback pinned to 20250625 in references/pipeline.md.
- 14 Dec 2026 (his words: a separate judge skill for each task): the verdict on finished work moved to the llllloc:judge skills; this skill keeps its maker checks and a one-line pointer. Old copy: Old/261214_before_judge_split/.
- 14 Dec 2026 (his words: "2 frame gap is ok"): build_srt ends every caption 2 frames before the next (--fps, default 25), so judge-words SB-07 passes.

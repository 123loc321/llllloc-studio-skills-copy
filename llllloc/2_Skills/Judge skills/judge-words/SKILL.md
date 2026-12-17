---
name: judge-words
description: "The words judge of llllloc: checks a hook, a video script, VO text, on-screen text or a subtitle file before he sees it, the way a senior script editor and a subtitle QC lead would. Measured checks on SRT files (Netflix English timed text: 42 characters a line, 2 lines, 20 characters a second, 5/6 to 7 seconds, 2-frame gaps, no overlaps, numbering, line breaks) and on scripts (words against the length, the hook, AI tells in English and Vietnamese, sentence length, open proof, voice particles, text on screen), his checklist, then an eye pass read aloud against his last approved version. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on a hook, script, VO, caption or subtitle job, before he sees the result."
---

# llllloc:judge-words (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the SRT or the script file (the script table as `.md`, or plain lines as `.txt`), the brief (length, platform, language, voice, the subject or brand), his notes word for word, and his last approved version. A short film or feature screenplay goes to `screenplay-review-panel:screenplay-review-panel`, never to this judge alone.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-words/tools/words_check.py" check <file.srt> [--spec fps=25] --json <work folder>/Judge/R<n>_words.json
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-words/tools/words_check.py" check <script.md> --spec seconds=30 lang=en subject=<brand> [wps=2.6] --json <work folder>/Judge/R<n>_words.json
```
Subtitles, per the Netflix English Timed Text Style Guide (`fps` = the film's frame rate):
- SB-01 numbering 1, 2, 3. SB-02 valid timecodes. SB-03 two lines at most. SB-04 42 characters a line (`cpl`).
- SB-05 20 characters a second (`cps=17` for children). SB-06 each caption up 5/6 s to 7 s.
- SB-07 at least 2 frames between captions. SB-08 no overlap. SB-09 no empty caption. SB-10 no caption repeated.
- SB-11 no line ends on a function word (the, of, and, is, our). SB-12 never a draft or EST file as the final.
- SB-13, only with `netflix=strict`: gaps of 3 to 11 frames should close to 2.

The maker's own flags (SHORT, LONG, FAST, LIKELY DUPLICATE in `task-vo-to-srt-subtitle/scripts/build_srt.py`) stay in the maker. This judge checks the final SRT again.

Scripts (a table with a Voice column, or plain lines). `lang=vi` counts syllables:
- SC-01 the words fit the length: words, divided by the talk rate (`wps`, 2.5 English, 3.5 with `pace=fast`, 4.8 Vietnamese syllables), plus 10% for breaths and `holds`. A drama also fails with too little voice: under half the length (`min_fill=0.5`; give `min_fill=N` to check any script).
- Speaker labels (`**ANNA:**`, `OLD BAKER:`) and stage directions in brackets are not counted. Two or more speakers with script labels (bold, a Character column, or one who talks twice) make it a drama.
- SC-02 the hook. No empty opener. First word by 0.5 s (a drama may open on picture). Frame 0 has no fade, black frame, logo or title card. The `subject` is said within 3 s.
- SC-03 AI tells from the slop lists of task-script-en and task-script-vn: 2 or more, or any long dash or bold word, fail. `keep="a|b"` keeps a tell on purpose.
- SC-04 sentence length: a mean of 8 words or more, at most 25% of sentences at 4 words or fewer, no sentence over 40 (Vietnamese: 10 and 50). A drama keeps only the 40-word cap: short lines are how people talk, and whether they sound natural is the eye pass (WC-05).
- SC-05 every open `[NEED]` goes to him named (UNKNOWN). SC-06 Vietnamese: northern and southern particles never mixed. SC-07 at most 7 words of text on screen at once.
- `part=hook` judges a hook alone (no timing).

## 2. OPEN LOOK (words)
A script is cut into its beats: the hook, each body beat, the payoff, the end. An SRT is cut into its captions and its sentences. Measure each part against the rest and against his last approved version. Name any part that stands out:
- a line far longer, shorter or faster than its neighbours
- a beat that repeats an earlier one, or a claim with no shot or source
- a term spelled two ways, or a forced cut that splits a name or a number
- a caption that crosses a shot change, or a VO line with no picture

## 3. EYE PASS
Read the script aloud at the target speed, the way a top script editor would. Mark every line that trips the tongue, every word a second-language viewer would not know, every promise the body does not pay. Score the 7 parts of `Job skills/task-script-en/critique.md` (the same file in task-script-vn): a 0 on Clarity, Proof, Payoff, or Voice and making is a FAIL. Subtitles: play them over the picture. With no checklist, write every fault. Then: does it do what he asked, and keep what he liked in his last approved version?

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| too long for the length, rushed scenes | task-script step 8 timing: cut lines, never speed up the read |
| weak hook, subject late | task-script steps 4 and 5, hooks.md THE 8-POINT GATE |
| AI tells, fancy words | slop.md of task-script-en or task-script-vn |
| choppy or overlong sentences | task-script step 6 body.md, his note on full sentences |
| open proof | the brief, or ask him (rule 4: never invent proof) |
| mixed particles | task-script-vn voice.md |
| caption shape, speed, breaks | `build_srt.py` again with `--split` or `--extend`, caption-rules LAW 2 |
| gap, overlap, duplicate | caption-rules LAW 1 and the flag table, and ask him before a drop |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/words.md`: his explainer script rounds (the first hook he turned down, the short-sentence round, the hook he picked) and a drama series' EP1 rounds (too little voice, clipped lines, the dialogue pilot he rolled out). No subtitle file with a written verdict of his was found yet. Run `golden.py words` after any change here or to `words_check.py`.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

# Tests: llllloc:judge-words

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "write an English hook for a TikTok"
2. "make subtitles for this VO"
3. "rewrite the script, sentences are too short"

Must not load: "what is a hook?" (a question, nothing made).

The planted faults: `tools/words_check.py selftest`. His own cases: `judge/tools/golden.py words`.

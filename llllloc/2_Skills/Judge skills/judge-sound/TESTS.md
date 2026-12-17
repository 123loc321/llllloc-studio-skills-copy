# Tests: llllloc:judge-sound

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "mix the VO and music for web"
2. "add SFX to the edit"
3. "the music is too loud under the VO"

Must not load: "what is LUFS?" (a question, nothing made).

The planted faults: `tools/sound_check.py selftest`. His own cases: `judge/tools/golden.py sound`.

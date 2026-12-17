# Tests: llllloc:judge-prompt

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "write a Seedance prompt for shot 4"
2. "write the image prompt for the hero frame"
3. "keep V1 but make the camera slower"

Must not load: "what is Seedance?" (a question, nothing made).

The planted faults: `tools/prompt_check.py selftest`. His own cases: `judge/tools/golden.py prompt`.

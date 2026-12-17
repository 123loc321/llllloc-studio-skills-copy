# Tests: llllloc:judge-edit

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "export the cut and check it before you send it"
2. "the render has 1 s of black in the middle"
3. "make the timeline cut tighter on the beat"

Must not load: "what is a J-cut?" (a question, nothing made).

The planted faults: `tools/edit_check.py selftest`. His own cases: `judge/tools/golden.py edit`.

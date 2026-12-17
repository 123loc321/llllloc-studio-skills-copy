# Tests: llllloc:judge-motion

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "animate the logo sting"
2. "render the title card animation"
3. "the text moves too fast, slow it down"

Must not load: "what is an ease-in?" (a question, nothing made).

The planted faults: `tools/motion_check.py selftest`. His own cases: `judge/tools/golden.py motion`.

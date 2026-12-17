# Tests: llllloc:judge-code

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "build a landing page for the reel"
2. "fix the panel crash"
3. "the bug is still there"

Must not load: "what is React?" (a question, nothing made).

The planted faults: `tools/code_check.py selftest`. His own cases: `judge/tools/golden.py code`.

# Tests: llllloc:judge-design

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "make 3 slides for the pitch"
2. "design a poster for the launch"
3. "fix the text hierarchy on this layout"

Must not load: "what font is this?" (a question, nothing made).

The planted faults: `tools/design_check.py selftest`. His own cases: `judge/tools/golden.py design`.

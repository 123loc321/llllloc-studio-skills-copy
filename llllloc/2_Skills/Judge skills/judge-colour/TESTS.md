# Tests: llllloc:judge-colour

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "grade this clip like the reference"
2. "match shot 3 to shot 1"
3. "make the skin warmer on her"

Must not load: "what does a LUT do?" (a question, nothing made).

The planted faults: `tools/colour_check.py selftest`. His own cases: `judge/tools/golden.py colour`.

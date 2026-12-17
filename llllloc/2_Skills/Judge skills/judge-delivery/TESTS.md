# Tests: llllloc:judge-delivery

Should load (with `llllloc:judge`), and judge before he sees the work:
1. "export the final cut as MP4 and send it"
2. "download the stock clips for shot 5"
3. "rename the renders to my naming"

Must not load: "where is my Downloads folder?" (a question, nothing made).

The planted faults: `tools/delivery_check.py selftest`. His own cases: `judge/tools/golden.py delivery`.

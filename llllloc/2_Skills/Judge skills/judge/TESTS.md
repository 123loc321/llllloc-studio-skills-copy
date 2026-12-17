# Tests: llllloc:judge (hub)

Routing (the router must load the hub with the right domain judges):
1. "grade this clip like the reference" -> `llllloc:judge` + `llllloc:judge-colour` (+ `judge-delivery` when a file ships)
2. "make 3 slides for the pitch" -> `llllloc:judge` + `llllloc:judge-design`
3. "add to the sound judge: VO must sit 10 LU over music" -> `llllloc:judge` + `llllloc:judge-sound`, a CHECKLIST row, pushed
4. "judge learn" -> `llllloc:judge`, learn.py, cards in the queue
Must not trigger: "what is a LUT?" (a chat, nothing made).

Method checks:
- `python3 -I tools/golden.py` ends with `GOLDEN PASS` (every manifest case and every judge selftest).
- `python3 -I tools/learn.py --days 120` prints transcripts, corrections and repeats in under a minute.
- A judge helper that passes a known-bad golden case is a failed test, never a pass.

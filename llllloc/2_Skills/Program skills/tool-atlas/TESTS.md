# TESTS: llllloc:tool-atlas (9 Dec 2026)

Should trigger (router row "Program: Atlas"):
1. "check if the atlas feeder ran this morning" -> runs feeder_health.py --full, reads feeder_log.txt, says one line.
2. "make a review page of the big sort, 5 per board" -> review_round.py build bigsort_undo.jsonl --per-strip 5, opens the page, changes nothing in Atlas.
3. "i marked round 7, fix the rules" -> review_round.py read 7, shows score, his notes and suggested rules.json edits, applies only after his yes, runs prove_rules_equal.py.

Must not trigger:
4. "find my saved pictures of red cars in atlas" -> the Atlas_Rust connector alone (a single search, no sorting system; 12 Dec 2026).

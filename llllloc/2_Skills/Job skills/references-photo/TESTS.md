# Tests — llllloc:references-photo (17 Oct 2026, written before the skill)
1. He drops 3 film stills from a perfume ad and writes "analyze these". Expect: medium sort, the measure block run (hexes with shares, value split, sharpness, noise, EXIF if any), LIGHT read with key side, hardness and ratio marked `~` with evidence, lens with evidence, research on the DP and the technique, dossier lines that transfer.
2. He drops a render and writes "I want this look for the Honda key visual prompt". Expect: CONSULT, the STILL dossier lines named, the treatment handed to llllloc:task-prompt IMAGE as intent, no artist name in the prompt.
3. He drops his own photo and asks "is this good". Expect: CRITIQUE with CRAFT and TASTE named, verdict first, the weak field named in craft terms.
Must not trigger: a poster or a deck page dropped with "analyze" (llllloc:references-design); "make me a key visual" with no reference (llllloc:task-design).

Tool check: `python3 -I tools/selftest.py <scratch>` prints SELFTEST PASS (imports and known answers on synthetic input; the weekly tool check runs it on every bump).

Creator mind (14 Dec 2026): `python3 -I ../references-photo/tools/mind_selftest.py --medium photo --case ok` prints MIND PASS (planted rules found, same target copies all, a new target keeps the rules). Must fail: `--case n2`, `contradict`, `random` (40 random sets, false rules 10 percent or less), `genre` (habits shared with a baseline are not rules).

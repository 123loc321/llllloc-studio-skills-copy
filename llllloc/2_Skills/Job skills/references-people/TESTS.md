# Tests — llllloc:references-people (17 Oct 2026, written before the skill)
1. He drops a fashion editorial photo: "I want this pose and outfit for the shoot". Expect: pose angles, tilts and weight share from landmarks, hands and gaze named, each garment with silhouette, fit, fabric and construction, the proportion split, prompt lines in geometry, light and lens sent to llllloc:references-photo.
2. He drops a haircut picture: "give me this hair for the model". Expect: type, length by landmark, cut name, part, finish, colour technique, and the maker from the credits.
3. He drops three pictures: pose from one, hair from another, outfit from the third. Expect: one sheet that says which reference gives which attribute, never blended.
Must not trigger: a room with no person (llllloc:references-space); a question about how the photo was lit (llllloc:references-photo alone).

Tool check: `python3 -I tools/selftest.py <scratch>` prints SELFTEST PASS (imports and known answers on synthetic input; the weekly tool check runs it on every bump).

Creator mind (14 Dec 2026): `python3 -I ../references-photo/tools/mind_selftest.py --medium people --case ok` prints MIND PASS (planted rules found, same target copies all, a new target keeps the rules). Must fail: `--case n2`, `contradict`, `random` (40 random sets, false rules 10 percent or less), `genre` (habits shared with a baseline are not rules).

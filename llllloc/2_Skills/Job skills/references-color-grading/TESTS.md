# Tests: llllloc:references-color-grading (rebuilt 12 Dec 2026)

1. He drops a graded ad or a clip from Atlas: "this grade". Expect: setup_read (shots from timeline/cuts.json if references-edit ran, else its own grade_cuts.json), read_all on every shot, contact sheet checked by eye, scene looks with drift, family as measured tells (stock only past the 2.0 margin), GRADE_<name>.md with TONE, ZONES, SATURATION, SKIN (angle against 123 from a face), LIGHT, TEXTURE, ACROSS SHOTS, the honest limit and TARGETS, GRADE-NODES per look. Tested on his Atlas clip CBB6CEA9 (33 shots, 84 s).
2. He drops a before and after of his own footage: "make me this LUT". Expect: pair.py, the CDL, luma curve and saturation map, a .cube with held-out delta E 2000 mean and p95, applied back for proof.
3. One graded still alone: "give me the LUT". Expect: TARGETS and the plain line that one graded picture cannot give the exact grade; an estimate cube only on a neutral frame of his footage and only if apply.py shows it beats untouched.
4. An HDR file (PQ or HLG): expect HDR named from the probe, MaxCLL when present, no SDR nits claimed.
5. A film with a warm and a cold scene: expect two looks as time ranges, an insert that returns to a look keeps its id, a hot shot flagged with exposure on skin L.
6. He drops an iPhone photo (HEIC, Display P3) or a Lightroom export: "this colour". Expect: setup_read converts the profile to sRGB and records lens, ISO and white balance, read with --transfer srgb, numbers for Photoshop, Camera Raw and Lightroom, Capture One, Affinity and the cube.
7. "give me this grade in Resolve" after a pair: expect Lift, Gamma, Gain from resolve_primaries.py (fit error under 0.02) and a grade file, else the cube.
8. "grade my clip like this ref" after a read: expect grade_profile.py (rules with p values, FIXED and per-shot keys, scene habits), then adapt.py on his frame with the relation table and COPIED, ADAPTED, DROPPED, and the local step as mask numbers per app.
9. "show me the light map, skin map, saturation map of this ref" or "does ours match": expect maps.py: the sheet of 16 maps with their numbers, and with --compare a MATCH, CLOSE or MISS per map, scene-led maps marked.
10. "put this photo's look on my photo" (two stills): expect setup_read on both (profiles converted), grade_profile --frames --transfer srgb, adapt --transfer srgb with skin on the reference's angle, grain added as its own node, maps compare on the colour-only picture, a reference / before / after sheet.
Tool check: `python3 -I tools/selftest.py <scratch>` (reruns itself in the locked venv) prints SELFTEST PASS (25 checks).

Must NOT trigger:
- "grade my footage like this" once the reference is read (llllloc:task-colorist does the grading; this skill loads only for the read).
- "what lens and light is this photo" (llllloc:references-photo). "how fast are the cuts" (llllloc:references-edit).

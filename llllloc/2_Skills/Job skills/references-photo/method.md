# references-photo — CREATOR MIND method (14 Dec 2026)
Read when a photo read must end in the maker's rules, or a reference must go onto a new subject, place or format. SKILL.md CREATOR MIND points here.

Contents: 1 THE RULE · 2 WHAT THE PHOTOGRAPHER DECIDES · 3 TRAITS · 4 PROFILE · 5 ADAPT · 6 CHECKS · 7 LIMITS · 8 SOURCES

## 1. THE RULE (hub, locked 14 Dec 2026)
CREATOR MIND, THEN COPY OR ADAPT. Read the rules behind each choice. Copy 100% by default. Adapt only when the target differs (aspect, subject, facing, source colour, scale) or an exact copy measurably hurts flow, composition or colour: then apply the rules, not the pixels, and keep the style and spirit. Every use reports three lists: copied exactly, adapted (rule kept and why), dropped (why).
A rule is a choice that beats chance. Style is patterning that comes from choices, and only the maker's own strategies count, not the laws of the genre (Meyer, Style and Music). So a rule is tested against the genre when a baseline exists.

## 2. WHAT THE PHOTOGRAPHER DECIDES (research 14 Dec 2026)
- Light policy: where light comes from and whether it is added (Leibovitz lets the window lead, added light only copies it; Lubezki on The Revenant: natural light only). Trait: key_side, hardness, key_ratio.
- Colour mode and value key as meaning (Lindbergh chose black and white). Trait: value_key, contrast, saturation, warmth, hue_deg.
- Lens, distance and camera height habit (a wide lens close and low is a stance, not an accident). Trait: lens_class, dof, camera_height.
- Where the subject sits and how much world is kept. Trait: subject_x, subject_y.
- Texture and finish ceiling (Lindbergh banned retouching). Trait: grain.

## 3. TRAITS (names, classes and breaks-when live in `creator_mind.py` MEDIA; tool cut points in `still_traits.py`)
| trait | how | classes | breaks when | transfer unit |
|---|---|---|---|---|
| value_key, contrast | tool | low/mid/high, flat/medium/hard | - | class |
| saturation, warmth, hue_deg | tool | muted/medium/vivid, cool/neutral/warm, degrees | source_hue | class, degrees rotated with the source colour |
| subject_x, subject_y | tool | fraction | aspect | fraction of the new frame |
| key_side | tool~ (brightness centroid of the subject) or eye | left/right/top/front/back | facing | side relative to subject facing (mirrored when facing flips) |
| key_ratio, hardness | eye | 1:1, 2:1, 4:1, 8:1; hard/soft | - | stops |
| lens_class, dof | eye (EXIF, GeoCalib when present) | ultra wide/wide/normal/long; deep/medium/shallow | scale | class |
| horizon_y | tool~ (strongest full-width brightness step) | fraction | aspect | fraction of the new frame |
| grain | eye + noise sigma | clean/fine/heavy | - | class |
| camera_height | eye | low/eye/high | subject_kind | relative to the subject's eye line |

## 4. PROFILE (`creator_mind.py profile`)
1. Take a SET by one maker: 3 or more stills from one shoot, series or campaign. One picture gives choices, never rules: with under 3 items the sheet says "choices observed, no rule claimed" and research widens the set (same series, same shoot, same film, same editorial).
1b. Style check first (14 Dec 2026, his yes to adopt CSD): `~/.venvs/csd/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-art/tools/csd_style.py" coherence <set> --baseline <other makers>` scores how alike the set is in style (CSD vectors ignore the subject) against random sets of other makers. p < 0.05: the set holds one style, read its rules. Else: the set is a mix or the genre itself, so say so and expect no rules. It reads shared taste, not one author: his own saved illustrations by many artists also passed (0.38 against 0.24), while the one-maker sets scored about 0.50. Install lines in the tool's header; about 13 s a set after the first load.
2. Measure: `~/.venvs/references-photo/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/still_traits.py" photo <name> <files or folder> --merge eye.json --context '{"facing":"right","source_hue":30,"subject_kind":"..."}' --out <job>/*_CLAUDE/2_References/_batches/<ref>/photo_obs.json`. Tool traits: value key, contrast, saturation, warmth, hue, subject position, key side `~`, horizon `~`. The by-eye traits go in `eye.json` as {"<file stem>": {trait: value}}, one value from the class list in section 3, and are marked `~`.
3. Genre baseline (strongly advised): the same command on 5 to 40 pieces by OTHER makers of the same genre (his Atlas_Rust library by tag, or a search pull), `--out .../photo_base.json`.
4. `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" profile <obs.json> --baseline <base.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` writes `photo_profile_<name>.json` (the file name contract) and prints the rules.
Tests (the null is written in each rule): a class trait = one-sided binomial of the most common value against 1/k, or against its rate in the baseline; an angle (hue) = Rayleigh test, or the share within 45 deg against the baseline; a position (subject, horizon) = the share inside a ±0.06 band around a thirds or centre line against the band's share of the usable frame 0.15 to 0.85, or of the baseline, times the 3 lines tried; "when A then B" = binomial against B's base rate (or the baseline's rate when A). The most common class is picked after seeing the data, so its p is multiplied by the number of classes (a position by the 3 lines, a "when A then B" by B's classes). Holm correction over every test of one profile (40 random sets: 0 to 2 false rules; an outside check on 400 random people sets: 3 percent). Status: RULE = Holm p < 0.05 AND the choice holds in two thirds of the set or more; MIX = beats chance but no single choice holds two thirds (the shares are the habit, as in a DP's 33/25/15 move mix); LEAN = raw p < 0.05 and two thirds, not after Holm (shown, never drives a fit); follows the material (everything else); observed (n < 3). Every trait has a test, so the locked "3 consistent cases" fallback is not used. Counter-cases are named by id. Each plain line says `vs genre` or `vs uniform` and `by eye ~`.
5. Write MIND in the sheet: each RULE, MIX and LEAN as one plain sentence in the maker's terms ("normal lens at eye height, fine grain, about 2:1 in 8 of 10 frames"), its count, its p, its counter-cases, then "follows the material:" with the rest. Then the hero values (the one picture he gave, or the first).

## 5. ADAPT (`creator_mind.py fit`)
`python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" fit <profile.json> <target.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` with `target.json` = {"name", "context": {"aspect", "subject_kind", "facing", "source_hue", "scale"}, "fixed": {trait: value the client imposes}, "items": [optional]}.
- Same context as the reference: every trait is COPIED with the hero value (proved: 0 adapted, 0 dropped). This is the default.
- A context key changes: each trait has the keys that break it (section 3). A RULE hit by a change is ADAPTED in its transfer unit (class, fraction of frame, side relative to facing, degrees rotated by the source colour change). A trait that is not a RULE (mix, lean, material) and is hit by a change is DROPPED: the new material decides it. A context key the reference does not have is listed as unknown, never as a change; aspect may be 0.8 or "4:5" and matches within 2 percent. A client constraint in `fixed` is DROPPED with its reason.
- The hero value differs from the maker's rule: the line says so ("switch to it if the hero is the exception"): decide by eye and say which.
- Output for a prompt: one line per kept rule as intent ("soft top light, about 2:1, normal lens at eye height, fine grain"), the new subject and colour from the target.
- Then write the output this skill already makes (the PROMPT LINES for `llllloc:task-prompt` IMAGE, or a shoot plan for `llllloc:task-art-direction`) from the plan, with the three lists at its head. Never a pixel copy: a recipe line names a mechanism a new subject can take.

## 6. CHECKS
- `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/mind_selftest.py" --medium photo --case ok|n2|contradict|random|genre` (also inside `tools/selftest.py`). ok: planted rules found, the random trait not a rule, a counter-case named, a same-target fit copies all, a 9:16 fit with a new colour and mirrored facing is rendered and RE-MEASURED: subject on the kept third, value key kept, key side mirrored, hue rotated. n2, contradict: no rule. random: 40 random sets, false-rule rate 10% or less. genre: the planted habits also fill a baseline, and with it they are no longer rules.
- Real check before trusting a profile: the counter-cases look like exceptions by eye, and the baseline is really other makers of the same genre.

## 7. LIMITS
- By-eye traits have no baseline unless the baseline is read by eye too, so a genre default (normal lens, eye height in street fashion) can pass as a rule: write it as "genre default" in MIND when you know it is one.
- A curator account (a mood board, a "best of" page) is many makers: its "rules" are the collector's taste. Real case 14 Dec 2026: his own saved illustration set (23 pieces, many artists) gave 4 rules before the class correction and the two-thirds floor, and 2 MIX lines after (centred 13 of 23, hue 340 11 of 23): the collector's taste. Use one maker's work, or say whose taste it is.
- Small sets: a 2-class trait needs about 9 of 10, or 5 of 5 with few other traits. Leans and mixes are honest, not proof.
- key_side from the tool reads the subject's brightness centroid: right on clear subjects, weak on busy frames. Check by eye and overwrite in eye.json.

## 8. SOURCES
Research 14 Dec 2026 (helper, 22 searches): Meyer on style (theory.esm.rochester.edu/integral/wp-content/uploads/2019/06/INTEGRAL_6_dempster-and-brown.pdf); Leibovitz natural light (masterclass.com/articles/annie-leibovitzs-photography-tips-for-using-natural-light); Lindbergh (en.wikipedia.org/wiki/Peter_Lindbergh); Lubezki, The Revenant (thedailybeast.com/the-making-of-the-revenant-meet-emmanuel-lubezki-the-man-who-makes-movies-beautiful); photo style guides as written rules with images (squareshot.com/post/how-to-create-a-photography-style-guide-expert-guide); reframing for vertical (tvtechnology.com/features/going-vertical-resistance-is-futile). Statistics: Zar's Rayleigh approximation (docs.astropy.org/en/stable/api/astropy.stats.rayleightest.html).
Tool hunt 14 Dec 2026: CSD style descriptor (github.com/learn2phoenix/CSD, arxiv.org/abs/2404.01292) KEPT as the style check (one-maker sets p 0.0005, a random set p 0.26). smartcrop.py DROPPED (no better than a centre crop on 46 crops). DPR, pyiqa, DiffusionLight, StyleShot: dropped (licence or GPU).

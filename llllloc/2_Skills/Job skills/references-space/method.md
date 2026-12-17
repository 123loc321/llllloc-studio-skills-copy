# references-space — CREATOR MIND method (14 Dec 2026)
Read when a space read must end in the maker's rules, or a reference must go onto a new room, place or format. SKILL.md CREATOR MIND points here.

Contents: 1 THE RULE · 2 WHAT THE PRODUCTION DESIGNER AND LOCATION SCOUT DECIDES · 3 TRAITS · 4 PROFILE · 5 ADAPT · 6 CHECKS · 7 LIMITS · 8 SOURCES

## 1. THE RULE (hub, locked 14 Dec 2026)
CREATOR MIND, THEN COPY OR ADAPT. Read the rules behind each choice. Copy 100% by default. Adapt only when the target differs (aspect, place kind, scale) or an exact copy measurably hurts flow, composition or colour: then apply the rules, not the pixels, and keep the style and spirit. Every use reports three lists: copied exactly, adapted (rule kept and why), dropped (why).
A rule is a choice that beats chance. Style is patterning that comes from choices, and only the maker's own strategies count, not the laws of the genre (Meyer, Style and Music). So a rule is tested against the genre when a baseline exists.

## 2. WHAT THE PRODUCTION DESIGNER AND LOCATION SCOUT DECIDES (research 14 Dec 2026)
- One big colour idea per film and a scheme per zone (Stockhausen found the yellow for The French Dispatch from painted samples; Beachler's Wakanda bible gave each zone its scheme).
- Where the camera stands: height, lens, symmetry (Yeoman centres on the building with a tape measure, yet actors sit near the edges in wide frames).
- Materials, age and dressing density: how lived-in the world is.
- The light plan: which sources, which Kelvin.
- Hero priority: the set gives way to the subject (a corridor repainted so the dress kept the eye).

## 3. TRAITS (names, classes and breaks-when live in `creator_mind.py` MEDIA; tool cut points in `still_traits.py`)
| trait | how | classes | breaks when | transfer unit |
|---|---|---|---|---|
| camera_height, lens_class | eye (vanishing points, GeoCalib) | low/eye/high; lens classes | scale (lens) | metres band, class |
| horizon_y | tool~ (strongest full-width brightness step) or vanishing points | fraction | aspect | fraction of the new frame |
| symmetry, rhythm | eye | symmetric/asymmetric; regular/broken/none | - | class |
| material_family | eye | concrete/timber/stone/plaster/metal/glass/brick/fabric | subject_kind | class |
| light_kelvin, source_count | eye | warm/neutral/cool/mixed; 1, 2-3, 4+ | scale (count) | Kelvin band |
| dressing, age | eye | sparse/layered/cluttered; new/used/worn/derelict | - | class |
| value_key, hue_deg | tool | classes, degrees | (hue: source_hue) | class, degrees |

## 4. PROFILE (`creator_mind.py profile`)
1. Take a SET by one maker: 3 or more pictures of one film's sets, one architect's buildings, one campaign's locations. One picture gives choices, never rules: with under 3 items the sheet says "choices observed, no rule claimed" and research widens the set (same series, same shoot, same film, same editorial).
1b. Style check first (14 Dec 2026, his yes to adopt CSD): `~/.venvs/csd/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-art/tools/csd_style.py" coherence <set> --baseline <other makers>` scores how alike the set is in style (CSD vectors ignore the subject) against random sets of other makers. p < 0.05: the set holds one style, read its rules. Else: the set is a mix or the genre itself, so say so and expect no rules. It reads shared taste, not one author: his own saved illustrations by many artists also passed (0.38 against 0.24), while the one-maker sets scored about 0.50. Install lines in the tool's header; about 13 s a set after the first load.
2. Measure: `~/.venvs/references-space/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/still_traits.py" space <name> <files or folder> --merge eye.json --context '{"facing":"right","source_hue":30,"subject_kind":"..."}' --out <job>/*_CLAUDE/2_References/_batches/<ref>/space_obs.json`. Tool traits: value key, hue, horizon `~`; the rest by eye with the vanishing points and depth bands as evidence. The by-eye traits go in `eye.json` as {"<file stem>": {trait: value}}, one value from the class list in section 3, and are marked `~`.
3. Genre baseline (strongly advised): the same command on 5 to 40 pieces by OTHER makers of the same genre (his Atlas_Rust library by tag, or a search pull), `--out .../space_base.json`.
4. `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" profile <obs.json> --baseline <base.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` writes `space_profile_<name>.json` (the file name contract) and prints the rules.
Tests (the null is written in each rule): a class trait = one-sided binomial of the most common value against 1/k, or against its rate in the baseline; an angle (hue) = Rayleigh test, or the share within 45 deg against the baseline; a position (subject, horizon) = the share inside a ±0.06 band around a thirds or centre line against the band's share of the usable frame 0.15 to 0.85, or of the baseline, times the 3 lines tried; "when A then B" = binomial against B's base rate (or the baseline's rate when A). The most common class is picked after seeing the data, so its p is multiplied by the number of classes (a position by the 3 lines, a "when A then B" by B's classes). Holm correction over every test of one profile (40 random sets: 0 to 2 false rules; an outside check on 400 random people sets: 3 percent). Status: RULE = Holm p < 0.05 AND the choice holds in two thirds of the set or more; MIX = beats chance but no single choice holds two thirds (the shares are the habit, as in a DP's 33/25/15 move mix); LEAN = raw p < 0.05 and two thirds, not after Holm (shown, never drives a fit); follows the material (everything else); observed (n < 3). Every trait has a test, so the locked "3 consistent cases" fallback is not used. Counter-cases are named by id. Each plain line says `vs genre` or `vs uniform` and `by eye ~`.
5. Write MIND in the sheet: each RULE, MIX and LEAN as one plain sentence in the maker's terms ("real streets kept sparse and used, camera at eye height on a normal lens, never symmetric"), its count, its p, its counter-cases, then "follows the material:" with the rest. Then the hero values (the one picture he gave, or the first).

## 5. ADAPT (`creator_mind.py fit`)
`python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" fit <profile.json> <target.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` with `target.json` = {"name", "context": {"aspect", "subject_kind", "scale"}, "fixed": {trait: value the client imposes}, "items": [optional: one per location]}.
- Same context as the reference: every trait is COPIED with the hero value (proved: 0 adapted, 0 dropped). This is the default.
- A context key changes: each trait has the keys that break it (section 3). A RULE hit by a change is ADAPTED in its transfer unit (class, fraction of frame, Kelvin band, metres band). A trait that is not a RULE (mix, lean, material) and is hit by a change is DROPPED: the new material decides it. A context key the reference does not have is listed as unknown, never as a change; aspect may be 0.8 or "4:5" and matches within 2 percent. A client constraint in `fixed` is DROPPED with its reason.
- The hero value differs from the maker's rule: the line says so ("switch to it if the hero is the exception"): decide by eye and say which.
- A new place keeps the camera, light, dressing and age rules and takes its own materials: the set or location brief names which local material plays the reference's role.
- Then write the output this skill already makes (the SPACE sheet's PROMPT LINES, a set brief or a location brief) from the plan, with the three lists at its head. Never a pixel copy: a recipe line names a mechanism a new subject can take.

## 6. CHECKS
- `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/mind_selftest.py" --medium space --case ok|n2|contradict|random|genre` (also inside `tools/selftest.py`). ok: planted rules found, the random trait not a rule, a counter-case named, a same-target fit copies all, a 9:16 fit is rendered and RE-MEASURED: horizon on the kept line, value key kept. n2, contradict: no rule. random: 40 random sets, false-rule rate 10% or less. genre: the planted habits also fill a baseline, and with it they are no longer rules.
- Real check before trusting a profile: the counter-cases look like exceptions by eye, and the baseline is really other makers of the same genre.

## 7. LIMITS
- By-eye traits have no baseline unless the baseline is read by eye too, so a genre default (eye-height camera in street photos) can pass as a rule: write it as "genre default" in MIND when you know it is one.
- A curator account (a mood board, a "best of" page) is many makers: its "rules" are the collector's taste. Real case 14 Dec 2026: his own saved illustration set (23 pieces, many artists) gave 4 rules before the class correction and the two-thirds floor, and 2 MIX lines after (centred 13 of 23, hue 340 11 of 23): the collector's taste. Use one maker's work, or say whose taste it is.
- Small sets: a 2-class trait needs about 9 of 10, or 5 of 5 with few other traits. Leans and mixes are honest, not proof.
- horizon_y from the tool fails on frames with no full-width step (an interior wall, a close object): overwrite by eye.

## 8. SOURCES
Research 14 Dec 2026: Stockhausen colour from painted samples (dezeen.com/2023/07/21/asteroid-city-adam-stockhausen-wes-anderson-production-set-design-interview/; pastemagazine.com/movies/wes-anderson/the-french-dispatch-adam-stockhausen-interview); Beachler's Wakanda bible (npr.org/2019/02/22/696687965/she-designed-wakanda-and-might-win-an-oscar-for-it); Yeoman centring (nofilmschool.com/2015/10/cinematography-wes-andersons-go-to-dp-robert-yeoman); colour script (slashfilm.com/503975/cool-stuff-lou-romanos-color-script-for-pixars-up/).
Tool hunt 14 Dec 2026: CSD style descriptor (github.com/learn2phoenix/CSD, arxiv.org/abs/2404.01292) KEPT as the style check (one-maker sets p 0.0005, a random set p 0.26). smartcrop.py DROPPED (no better than a centre crop on 46 crops). DPR, pyiqa, DiffusionLight, StyleShot: dropped (licence or GPU).

# references-cinematography — CREATOR MIND method (14 Dec 2026)
Read when a cinematography read must end in the maker's rules, or a reference must go onto a new cut, story or format. SKILL.md CREATOR MIND points here.

Contents: 1 THE RULE · 2 WHAT THE DP AND VFX LEAD DECIDES · 3 TRAITS · 4 PROFILE · 5 ADAPT · 6 CHECKS · 7 LIMITS · 8 SOURCES

## 1. THE RULE (hub, locked 14 Dec 2026)
CREATOR MIND, THEN COPY OR ADAPT. Read the rules behind each choice. Copy 100% by default. Adapt only when the target differs (shot list, story beats, length, aspect) or an exact copy measurably hurts flow, composition or colour: then apply the rules, not the pixels, and keep the style and spirit. Every use reports three lists: copied exactly, adapted (rule kept and why), dropped (why).
A rule is a choice that beats chance. Style is patterning that comes from choices, and only the maker's own strategies count, not the laws of the genre (Meyer, Style and Music). So a rule is tested against the genre when a baseline exists.

## 2. WHAT THE DP AND VFX LEAD DECIDES (research 14 Dec 2026)
- A lighting rule per film (The Revenant: story order, natural light only, unbroken shots; one exception, bulbs at a campfire).
- The lens follows from it (no added light meant wide lenses that keep the world). Lens chosen by how much the background falls off (Deakins on The Goldfinch picked the 50mm).
- Shot size as a moral rule (Cuaron avoided close-ups in Children of Men so no one is cut from the world).
- Camera move per story beat: what a push, a hold or a handheld move answers to.
- Every light has a reason in the scene (Deakins shapes with windows).

## 3. TRAITS (names, classes and breaks-when live in `creator_mind.py` MEDIA; tool cut points in `still_traits.py`)
| trait | how | classes | breaks when | transfer unit |
|---|---|---|---|---|
| move | tool (optical flow per shot, or references-edit shots_read) | static/pan/tilt/push/pull/truck/handheld/orbit/crane/zoom | - | class |
| rig | tool~ (jitter) or eye | tripod/slider/dolly/crane/steadicam/gimbal/handheld/drone/mocon | - | class |
| shot_size, lens_class | tool~ (face share) or eye | ECU..ELS; lens classes | - | class |
| light_motivation, shutter, vfx | eye | see creator_mind.py MEDIA cinematography | - | class |
| beat | eye: the story input of each shot | setup/reveal/action/emotion/detail/transition/payoff | - | never a rule: the condition |
Conditional rules: move when beat, shot_size when beat, lens_class when shot_size, rig when move.

## 4. PROFILE (`creator_mind.py profile`)
1. Take a SET by one maker: the shots of one film (ids from `timeline/cuts.json`, never re-measured), or shots of one DP across films. One picture gives choices, never rules: with under 3 items the sheet says "choices observed, no rule claimed" and research widens the set (same series, same shoot, same film, same editorial).
1b. Style check first (14 Dec 2026, his yes to adopt CSD): `~/.venvs/csd/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-art/tools/csd_style.py" coherence <one key frame per shot> --baseline <other makers>` scores how alike the set is in style (CSD vectors ignore the subject) against random sets of other makers. p < 0.05: the set holds one style, read its rules. Else: the set is a mix or the genre itself, so say so and expect no rules. It reads shared taste, not one author: his own saved illustrations by many artists also passed (0.38 against 0.24), while the one-maker sets scored about 0.50. Install lines in the tool's header; about 13 s a set after the first load.
2. Measure: the shots come from the SHOT TABLE or from references-edit's `shots_read.json`, never re-measured: `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-cinematography/tools/shots_to_obs.py" <shots_read.json> --profile <editor_profile_<name>.json> --name <ref> --eye eye.json --out <job>/*_CLAUDE/2_References/_batches/<ref>/cinematography_obs.json`. Its mapping is stated in its header (push or pull at 15 percent scale change, pan or tilt at 2 px/f, rig from the shake class, beat from the editor's section place). `eye.json` = {"<shot id>": {trait: value}} adds lens_class, light_motivation, shutter, vfx and corrects any read.
3. Genre baseline (when one exists): the same mapping on another film of the genre by other DPs, `--out .../cinematography_base.json`.
4. `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" profile <obs.json> --baseline <base.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` writes `cinematography_profile_<name>.json` (the file name contract) and prints the rules.
Tests (the null is written in each rule): a class trait = one-sided binomial of the most common value against 1/k, or against its rate in the baseline; an angle (hue) = Rayleigh test, or the share within 45 deg against the baseline; a position (subject, horizon) = the share inside a ±0.06 band around a thirds or centre line against the band's share of the usable frame 0.15 to 0.85, or of the baseline, times the 3 lines tried; "when A then B" = binomial against B's base rate (or the baseline's rate when A). The most common class is picked after seeing the data, so its p is multiplied by the number of classes (a position by the 3 lines, a "when A then B" by B's classes). Holm correction over every test of one profile (40 random sets: 0 to 2 false rules; an outside check on 400 random people sets: 3 percent). Status: RULE = Holm p < 0.05 AND the choice holds in two thirds of the set or more; MIX = beats chance but no single choice holds two thirds (the shares are the habit, as in a DP's 33/25/15 move mix); LEAN = raw p < 0.05 and two thirds, not after Holm (shown, never drives a fit); follows the material (everything else); observed (n < 3). Every trait has a test, so the locked "3 consistent cases" fallback is not used. Counter-cases are named by id. Each plain line says `vs genre` or `vs uniform` and `by eye ~`.
5. Write MIND in the sheet: each RULE, MIX and LEAN as one plain sentence in the maker's terms ("moves mixed static 33, push 25, tilt, pull and pan about 15 each; mostly mid shots"), its count, its p, its counter-cases, then "follows the material:" with the rest. Then the hero values (the one picture he gave, or the first).

## 5. ADAPT (`creator_mind.py fit`)
`python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" fit <profile.json> <target.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` with `target.json` = {"name", "context": {"aspect"}, "fixed": {trait: value the client imposes}, "items": [{"id": 1, "traits": {"beat": "reveal"}}, ... the new shot list with its beats]}.
- Same context as the reference: every trait is COPIED with the hero value (proved: 0 adapted, 0 dropped). This is the default.
- A context key changes: each trait has the keys that break it (section 3). A RULE hit by a change is ADAPTED in its transfer unit (class per shot). A trait that is not a RULE (mix, lean, material) and is hit by a change is DROPPED: the new material decides it. A context key the reference does not have is listed as unknown, never as a change; aspect may be 0.8 or "4:5" and matches within 2 percent. A client constraint in `fixed` is DROPPED with its reason.
- The hero value differs from the maker's rule: the line says so ("switch to it if the hero is the exception"): decide by eye and say which.
- A new shot list: each shot takes the conditional rule its beat or size triggers, else the maker's MIX of that trait (shares kept with a smooth round robin, so a 60/25/15 move mix stays 60/25/15 and no run repeats), else the hero value. The three lists then cover every field the shots carry, per source: a conditional rule or the mix is ADAPTED, a marginal rule or the hero value is COPIED, a field nothing sets is DROPPED; "changed" names the shot list.
- Then write the output this skill already makes (the SHOT SHEET's PROMPT LINES and SHOOT LINES) from the plan, with the three lists at its head. Never a pixel copy: a recipe line names a mechanism a new subject can take.

## 6. CHECKS
- `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/mind_selftest.py" --medium cinematography --case ok|n2|contradict|random|genre` (also inside `tools/selftest.py`). ok: planted rules found, the random trait not a rule, a counter-case named, a same-target fit copies all, a new shot list of beats takes the planted beat rules (reveal = push, emotion = CU). n2, contradict: no rule. random: 40 random sets, false-rule rate 10% or less. genre: the planted habits also fill a baseline, and with it they are no longer rules.
- Real check before trusting a profile: the counter-cases look like exceptions by eye, and the baseline is really other makers of the same genre.

## 7. LIMITS
- By-eye traits have no baseline unless the baseline is read by eye too, so a genre default (push-ins in creator vlogs) can pass as a rule: write it as "genre default" in MIND when you know it is one.
- A curator account (a mood board, a "best of" page) is many makers: its "rules" are the collector's taste. Real case 14 Dec 2026: his own saved illustration set (23 pieces, many artists) gave 4 rules before the class correction and the two-thirds floor, and 2 MIX lines after (centred 13 of 23, hue 340 11 of 23): the collector's taste. Use one maker's work, or say whose taste it is.
- Small sets: a 2-class trait needs about 9 of 10, or 5 of 5 with few other traits. Leans and mixes are honest, not proof.
- A move class read by flow cannot tell a dolly from a zoom without parallax: `~`.

## 8. SOURCES
Research 14 Dec 2026: The Revenant rules (thedailybeast.com/the-making-of-the-revenant-meet-emmanuel-lubezki-the-man-who-makes-movies-beautiful; videomaker.com/videonews/2015/12/epic-western-the-revenant-shot-using-only-natural-light/); Children of Men (dga.org/craft/dgaq/issues/1303-summer-2013/alfonso-cuaron; theasc.com/articles/children-of-men-humanitys-last-hope); Deakins lenses (ymcinema.com/2021/08/06/roger-deakins-talks-about-lenses-spherical-primes-preferred); Sicario windows (theasc.com/blog/the-film-book/sicario-interview-with-roger-deakins-asc-bsc). Shot grammar as a chain: references-edit method EDITOR MIND.
Tool hunt 14 Dec 2026: CSD style descriptor (github.com/learn2phoenix/CSD, arxiv.org/abs/2404.01292) KEPT as the style check (one-maker sets p 0.0005, a random set p 0.26). smartcrop.py DROPPED (no better than a centre crop on 46 crops). DPR, pyiqa, DiffusionLight, StyleShot: dropped (licence or GPU).

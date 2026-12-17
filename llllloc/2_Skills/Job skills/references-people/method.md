# references-people — CREATOR MIND method (14 Dec 2026)
Read when a people read must end in the maker's rules, or a reference must go onto a new person, body or format. SKILL.md CREATOR MIND points here.

Contents: 1 THE RULE · 2 WHAT THE STYLIST, CASTING AND MOVEMENT DIRECTOR DECIDES · 3 TRAITS · 4 PROFILE · 5 ADAPT · 6 CHECKS · 7 LIMITS · 8 SOURCES

## 1. THE RULE (hub, locked 14 Dec 2026)
CREATOR MIND, THEN COPY OR ADAPT. Read the rules behind each choice. Copy 100% by default. Adapt only when the target differs (subject kind, facing, aspect, source colour) or an exact copy measurably hurts flow, composition or colour: then apply the rules, not the pixels, and keep the style and spirit. Every use reports three lists: copied exactly, adapted (rule kept and why), dropped (why).
A rule is a choice that beats chance. Style is patterning that comes from choices, and only the maker's own strategies count, not the laws of the genre (Meyer, Style and Music). So a rule is tested against the genre when a baseline exists.

## 2. WHAT THE STYLIST, CASTING AND MOVEMENT DIRECTOR DECIDES (research 14 Dec 2026)
- Who appears and how they hold themselves: stance, weight, contrapposto, head turn, gaze, chin (brand guides set types and pose bans, such as no looking down at the camera).
- What the face does: expression, makeup finish.
- What the hands do (hidden, pocket, face, free).
- The styling system: silhouette, proportion split, hair finish.
- A movement vocabulary per character, built from research (Polly Bennett on Freddie Mercury).

## 3. TRAITS (names, classes and breaks-when live in `creator_mind.py` MEDIA; tool cut points in `still_traits.py`)
| trait | how | classes | breaks when | transfer unit |
|---|---|---|---|---|
| stance, contrapposto, head_turn, gaze, chin, hands, expression | eye, MediaPipe and py-feat numbers as evidence | see creator_mind.py MEDIA people | - | class |
| weight | eye (MediaPipe ankles to hip) | left/right/even | facing | side relative to the subject |
| silhouette | eye (Fashion-CLIP as evidence) | column/A-line/oversized/tailored/boxy | subject_kind | class |
| proportion_split, hair_finish, makeup_finish | eye | thirds/halves, sleek..., matte... | - | class |
| hue_deg | tool | degrees | source_hue | degrees |
| subject_x, subject_y | tool | fraction | aspect | fraction of the new frame |
| key_side | tool~ or eye | left/right/top/front/back | facing | side relative to subject facing |

## 4. PROFILE (`creator_mind.py profile`)
1. Take a SET by one maker: 3 or more pictures from one editorial, campaign or look book. One picture gives choices, never rules: with under 3 items the sheet says "choices observed, no rule claimed" and research widens the set (same series, same shoot, same film, same editorial).
1b. Style check first (14 Dec 2026, his yes to adopt CSD): `~/.venvs/csd/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-art/tools/csd_style.py" coherence <set> --baseline <other makers>` scores how alike the set is in style (CSD vectors ignore the subject) against random sets of other makers. p < 0.05: the set holds one style, read its rules. Else: the set is a mix or the genre itself, so say so and expect no rules. It reads shared taste, not one author: his own saved illustrations by many artists also passed (0.38 against 0.24), while the one-maker sets scored about 0.50. Install lines in the tool's header; about 13 s a set after the first load.
2. Measure: `~/.venvs/references-people/bin/python -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/still_traits.py" people <name> <files or folder> --merge eye.json --context '{"facing":"right","source_hue":30,"subject_kind":"..."}' --out <job>/*_CLAUDE/2_References/_batches/<ref>/people_obs.json`. Tool traits: hue, subject position, key side `~`; pose and styling are by eye with the MEASURE block numbers as evidence. The by-eye traits go in `eye.json` as {"<file stem>": {trait: value}}, one value from the class list in section 3, and are marked `~`.
3. Genre baseline (strongly advised): the same command on 5 to 40 pieces by OTHER makers of the same genre (his Atlas_Rust library by tag, or a search pull), `--out .../people_base.json`.
4. `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" profile <obs.json> --baseline <base.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` writes `people_profile_<name>.json` (the file name contract) and prints the rules.
Tests (the null is written in each rule): a class trait = one-sided binomial of the most common value against 1/k, or against its rate in the baseline; an angle (hue) = Rayleigh test, or the share within 45 deg against the baseline; a position (subject, horizon) = the share inside a ±0.06 band around a thirds or centre line against the band's share of the usable frame 0.15 to 0.85, or of the baseline, times the 3 lines tried; "when A then B" = binomial against B's base rate (or the baseline's rate when A). The most common class is picked after seeing the data, so its p is multiplied by the number of classes (a position by the 3 lines, a "when A then B" by B's classes). Holm correction over every test of one profile (40 random sets: 0 to 2 false rules; an outside check on 400 random people sets: 3 percent). Status: RULE = Holm p < 0.05 AND the choice holds in two thirds of the set or more; MIX = beats chance but no single choice holds two thirds (the shares are the habit, as in a DP's 33/25/15 move mix); LEAN = raw p < 0.05 and two thirds, not after Holm (shown, never drives a fit); follows the material (everything else); observed (n < 3). Every trait has a test, so the locked "3 consistent cases" fallback is not used. Counter-cases are named by id. Each plain line says `vs genre` or `vs uniform` and `by eye ~`.
5. Write MIND in the sheet: each RULE, MIX and LEAN as one plain sentence in the maker's terms ("hands always free and visible, face neutral, makeup bare"), its count, its p, its counter-cases, then "follows the material:" with the rest. Then the hero values (the one picture he gave, or the first).

## 5. ADAPT (`creator_mind.py fit`)
`python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/creator_mind.py" fit <profile.json> <target.json> --out <job>/*_CLAUDE/2_References/<ref>/timeline/` with `target.json` = {"name", "context": {"subject_kind", "facing", "aspect", "source_hue"}, "fixed": {trait: value the client imposes}, "items": [optional: one per person or look]}.
- Same context as the reference: every trait is COPIED with the hero value (proved: 0 adapted, 0 dropped). This is the default.
- A context key changes: each trait has the keys that break it (section 3). A RULE hit by a change is ADAPTED in its transfer unit (class, side relative to the subject). A trait that is not a RULE (mix, lean, material) and is hit by a change is DROPPED: the new material decides it. A context key the reference does not have is listed as unknown, never as a change; aspect may be 0.8 or "4:5" and matches within 2 percent. A client constraint in `fixed` is DROPPED with its reason.
- The hero value differs from the maker's rule: the line says so ("switch to it if the hero is the exception"): decide by eye and say which.
- A new person of another body or age keeps the geometry in degrees and shares, never the model's look. The casting brief, pose plan or prompt names the kept rules.
- Then write the output this skill already makes (the casting brief, pose plan or PROMPT LINES) from the plan, with the three lists at its head. Never a pixel copy: a recipe line names a mechanism a new subject can take.

## 6. CHECKS
- `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-photo/tools/mind_selftest.py" --medium people --case ok|n2|contradict|random|genre` (also inside `tools/selftest.py`). ok: planted rules found, the random trait not a rule, a counter-case named, a same-target fit copies all, a fit with the facing flipped mirrors the weight side. n2, contradict: no rule. random: 40 random sets, false-rule rate 10% or less. genre: the planted habits also fill a baseline, and with it they are no longer rules.
- Real check before trusting a profile: the counter-cases look like exceptions by eye, and the baseline is really other makers of the same genre.

## 7. LIMITS
- By-eye traits have no baseline unless the baseline is read by eye too, so a genre default (neutral expression in high fashion) can pass as a rule: write it as "genre default" in MIND when you know it is one.
- A curator account (a mood board, a "best of" page) is many makers: its "rules" are the collector's taste. Real case 14 Dec 2026: his own saved illustration set (23 pieces, many artists) gave 4 rules before the class correction and the two-thirds floor, and 2 MIX lines after (centred 13 of 23, hue 340 11 of 23): the collector's taste. Use one maker's work, or say whose taste it is.
- Small sets: a 2-class trait needs about 9 of 10, or 5 of 5 with few other traits. Leans and mixes are honest, not proof.
- Pose rules from one still are `~`: joints under 0.5 visibility are not read.

## 8. SOURCES
Research 14 Dec 2026: brand photo guides set who appears and pose bans (shopify.com/blog/photography-style-guide; marcomm.tamu.edu/creative-platform/visual-style/photography/tips); rule plus image is harder to misread (squareshot.com/post/how-to-create-a-photography-style-guide-expert-guide); movement director Polly Bennett on Rami Malek's Mercury (dancemagazine.com/rami-malek-freddie-mercury/). Meyer on style as choices (see references-photo method).
Tool hunt 14 Dec 2026: CSD style descriptor (github.com/learn2phoenix/CSD, arxiv.org/abs/2404.01292) KEPT as the style check (one-maker sets p 0.0005, a random set p 0.26). smartcrop.py DROPPED (no better than a centre crop on 46 crops). DPR, pyiqa, DiffusionLight, StyleShot: dropped (licence or GPU).

# NOTES: llllloc:judge

- 14 Dec 2026: created (his words: a dedicated judge skill for each task, filter mistakes before he sees them, he can add checks, judges propose checks from corrections he repeats). Method from the colour judge of references-color-grading; research: Anthropic harness design (Mar 2026) and demystifying evals (Jan 2026), Hamel Husain and Eugene Yan on LLM judges, EvalGen criteria drift, VL-RewardBench. Tools: judgelib.py, golden.py, learn.py.
- 14 Dec 2026: his checklist now read after the open look and eye pass (Perplexity: a list shown first narrows the hunt); hub: under 10 good and 10 bad cases of his, taste calls are advice.
- 14 Dec 2026: from the full Perplexity report: the brief holds facts only, a judge PASS he then corrects is a judge miss (golden row), golden.py reruns on a new Claude model.
- 14 Dec 2026: the helper reads the Mac masters when the plugin copy lacks the judges (end-to-end test).
- 14 Dec 2026 (his words): every correction becomes a card, a single one too (repeats only rank higher); LEARN runs at every end on that session (learn.py --session), not weekly.
- 14 Dec 2026: learn.py hides keys and tokens in the corrections it writes (one of his keys was in a message).
- 14 Dec 2026: golden.py counts eye-only rejections and old approved work ("(not a bar)") apart; only his corrections and his current picks set the bar (his words 23:02).
- 14 Dec 2026 23:36 (his words: "just keep the judge lean ... over all quality of the output only"): checklist cut to 6 to 8 overall-quality checks; the specific rows are in Old/261214_before_lean/.
- 14 Dec 2026 23:5x (his words: "do more research on what's the best things to add in each list"): checklist rebuilt from research (NN/g, Gestalt, Vignelli, Butterick, Murch Rule of Six, Netflix QC, EBU R128, colourist and VFX practice, model makers' prompt guides, Google code review, community round), at most 10 overall-quality rows.
- 15 Dec 2026 (his words 15 Dec 2026: "most of the time i just approved the best one among what i got. But it should not be the bar of quality ... the reference one i give or stuff from my atlas rust folder is the bar for everything"): the quality bar is the job's reference, else his Atlas_Rust library; an approval is a floor, never the bar; rejections must be caught.
- 15 Dec 2026 (his words: "or pinterest, awwwards,..."): the bar may also come from Pinterest, Awwwards and the top source of each craft (Godly, Siteinspire, Mobbin, Behance, Dribbble, Shots, LBB, Vimeo Staff Picks, Motionographer, ShotDeck, Film-Grab, ArtStation).
- 15 Dec 2026 (his words: "add pinterest in each of them too"): Pinterest named in every craft row of the bar sources.
- 15 Dec 2026 (his words: "Yes, move them"): the bar source lists moved to references BAR.md; the bar comes in the brief, the judge never searches for its own; no bar is UNKNOWN on taste.
- 15 Dec 2026 (his words: "the mind set of not blindly copy the reference 100%, make sure it understand this too"): the eye pass judges style, not closeness; a copied context key is a fault; a small named pass beyond the reference is right; the brief carries the maker's copied, adapted, dropped lists.
- 15 Dec 2026 (his words 15 Dec 2026: "keep the judge mainly as hunting for mistakes for now. Reference skill already handle the rest"): the judge hunts mistakes only; reference and bar comparison removed, the maker checks the reference with the reference skills; his last approved version stays only to catch what got lost.

- 18 Dec 2026: an edit is judged LIGHT by default (edit measured only, no sound or colour judge); full judge only on his word.

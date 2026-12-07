# llllloc:tool-comfyui notes
- 27 Oct 2026 V1: new skill. Panel rule (his words: "always put the current running or the lastest workflow here on the left panel so i can review"), paid-run rule, setup facts, Seedance 2.5 facts, push_to_panel.py (tested: IN PANEL).
- 27 Oct 2026 V2: panel folders (_DELETE, <Client>/<Job>, _Old versions). push_to_panel.py takes the job folder and moves older versions by itself. His words: "find a way to organze the workflow panel use folder like delete, job name, old version,.... so i can view better".
- 27 Oct 2026 V3: one group folder per model (MiniMax, Seedance) inside the job folder; job folder named by him ("bg swap test"). Other thread: push its newest UI file. His words: "make 2 more group folder, one for minimax workflow, one for seedance workflow".
- 27 Oct 2026 V4: RENDERS rule. His words: "all the comfy ui output should go the the correct project folder per job ... under a folder name From Comfy UI. And inside this folder, the sstructure should be simiilar to the folder tree here in the workflow panel under the client folder."
- 28 Oct 2026: SEEDANCE adds the Cloud panel wire bug (frontend 1.58) and the copied-poses finding; PAID RUN adds --allow-spend and 'a setting is not a go'; upload-hash line shortened. 5,660 -> 6,033 characters.

- 28 Oct 2026 (V5): TOP RULE 6 wire fix check before any local Comfy job; Seedance wire bug line merged (cloud: API file; local: add-on; drafts; ids as text).

- 4 Nov 2026 (V6, round 102): TOP RULE 3 paid run now auto runs, no asking. His words: "always auto run without asking me again".
2026-11-04 | round 103 | Seedance shots with a person now build from 4_Lessons/Prompts/Seedance/natural-acting-video.md (his words: all Seedance video at this quality or better).
2026-11-04 | round 103 REVERTED | his words: save it as a lesson file only, the formula may change. Lesson 4_Lessons/Prompts/Seedance/natural-acting-video.md stays; the skill is back to before.
- 2026-11-15: SETUP FACTS corrected: Comfy Cloud does have some custom node packs; UI file from a recipe with workflow apply; comfy-cli hang and sign-out after sleep (found in the upscaler test, 14 Nov 2026).
- 261125: research cache path now platforms/comfyui/_TOPICS.md (cache split at end).
- 25 Nov 2026: PANEL step 1: cloud panel reads widgets_values_named; set it from the API file. push_to_panel.py refuses a UI file whose hidden values differ from its _api.json. Wire-bug line: look at his panel first (cloud showed all wires). V7.
- 2026-11-29: lean sort (his words: keep skills lean): facts moved to lesson and detail files, pointers and THE LEAN TEST where they apply.
- 2026-11-29: review applied (his green boxes): see Old/261129_before_review-apply.
- 2026-12-01: 401 from the panel script: cloud status renews the sign-in.
- 6 Dec 2026: TOP RULE 3 gets the guide-video exception: a run fed by a guide video he has not seen waits for his word (from memory review-guide-before-paid-run, his yes 6 Dec 2026).

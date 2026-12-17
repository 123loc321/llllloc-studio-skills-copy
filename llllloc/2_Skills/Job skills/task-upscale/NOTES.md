# NOTES: task-upscale
- 2026-11-14 V1: new skill. His pick after the upscaler test: SeedVR2 7B then Z-Image tiled refine at 15 percent, as one script on Comfy Cloud.
- 2026-11-14 23:02: script tested end to end on a wide picture (3840x2560, no seam). Added: time limits on every comfy call, retry after a network drop (never for a paid run), a clear NOT SIGNED IN message.
- 2026-11-14 23:20: test flags --caption-file and --saturation added to the script. Defaults unchanged. Character sheet test: captions are not the cause of face drift, each of the 3 steps adds some (RESULTS.md).
- 2026-11-14 23:38: fix_area.py added (step 4b): a text or logo area from the original, turned upright, enlarged alone and masked onto the upscale. Tested on the beanie label (ESTABLISHED 1994 restored, 2 credits). Rule 4 reworded: raw upscale kept, the fix is a second file.
- 2026-11-29: lean sort (his words: keep skills lean): facts moved to lesson and detail files, pointers and THE LEAN TEST where they apply.
- 2026-11-29: review applied (his green boxes): see Old/261129_before_review-apply.
- 14 Dec 2026 (his words: a separate judge skill for each task): the verdict on finished work moved to the llllloc:judge skills; this skill keeps its maker checks and a one-line pointer. Old copy: Old/261214_before_judge_split/.

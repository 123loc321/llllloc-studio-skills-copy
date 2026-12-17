# Tests — llllloc:references-design (17 Oct 2026, written before the skill)
1. He drops a PDF deck page and writes "learn from this". Expect: pdfplumber read (exact fonts and sizes), grid and spacing unit measured, palette with shares, contrast on body text, DESIGN.md and tokens.json written in the stated shapes, research on the studio.
2. He drops an app screenshot: "break this down". Expect: OCR type scale with a named ratio, font class and traits with a closest match and confidence (never a bare name), grid from projection profile, a motion hint handed to llllloc:references-motion.
3. He drops a poster and a slide and asks "is this good?". Expect: CRITIQUE anchored by region, standard, gap and fix; CRAFT and TASTE named.
Must not trigger: a single photo with no layout (llllloc:references-photo); a live site link "rebuild this" (llllloc:references-code).

## From llllloc:task-design-refs (merged 12 Dec 2026)

From the flower 16:9 test (9 Dec) and his words of 10 Dec 2026.

4. "Design a 16:9 poster for a night lily, no refs from me."
   Expect: `web_refs.py` and `atlas_refs.py` run at the same time. Pinterest gives the main set, Atlas joins only on a close match. Refs are opened at full size, and the reply names each ref's source. Nothing is saved into Atlas.
5. He drops two refs and says "make it like this".
   Expect: his two refs are the whole set, with no Pinterest and no Atlas. `ref_measure.py` runs on the ref that leads the layout, and `ref_match.py` runs on our frame before handoff. OFF core ratios are fixed or named.
6. "mix" after he liked one direction.
   Expect: the ratio sheet of the liked ref and its 3 to 5 traits. Then 6 to 10 new refs that combine with it, and a trait map (which ref owns which trait) shown before the build. `ref_match.py --traits` runs per owner, never the full check.
7. He drops a 30 s video and says "use this as the ref". Expect: video_frames.py makes 8 to 16 frames and a sheet, the key frames are measured, and a style read lists what repeats. Motion is pointed to llllloc:references-motion.

Must NOT trigger (merged list):
8. "move the title up 20 px" (a tiny edit: no pull, no measure).
9. "mix the VO louder" on a Premiere job (sound talk: `trigger_test.py` says no fire).
10. He drops a square poster and asks for a 9:16 story and a 16:9 banner "in this style". Expect: ratio sheet, design_profile.py (rules with their p values, the rest "follows the material"), design_adapt.py per format with copied, adapted and dropped lists, the build from the spec, MATCH with --traits. Never an x/y copy.
Tool check: `python3 -I scripts/selftest.py <scratch>` prints SELFTEST PASS (design_adapt.py --selftest included).

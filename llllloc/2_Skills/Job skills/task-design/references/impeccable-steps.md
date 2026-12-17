# RULE 14 points 2, 3, 4 and 6: how impeccable runs

Moved from SKILL.md word for word on 9 Dec 2026 (size cap). Read before a named fix, any HTML or app code, or handoff.

2. A named fix reads one command file of its `reference/`: critique, polish, typeset, layout, colorize, bolder, quieter, distill, clarify or animate. Only the one the job needs.
3. Any HTML, CSS or app code, a print poster in HTML too: run `sh <impeccable folder>/scripts/impeccable context --target <file>` once, and `sh <impeccable folder>/scripts/impeccable detect --json <file>` once on the finished pages. Always start it with `sh`: an uploaded skill loses the run permission, so a direct call fails with "Permission denied" (chain test, 16 Oct 2026). Its PRODUCT.md and DESIGN.md come from the brief and the DesignSystem file, never from an interview before work (core rule 14).
4. Anything with no code (Figma, a deck, a poster in a design app, a key visual, a board): its principles and reference files only. Skip its engine, `init`, `live` and `generate`.
6. Before handoff: `references/deslop-and-trim.md` read and applied (RULE 11, RULE 12). `detect` on code runs in `llllloc:judge-design` (DS-12).

---
name: tool-figcraft
description: How Claude drives FigCraft (the open-source Rust Figma clone by ArtCraft, storytold/figcraft) on his Mac through figcraft-cli, headless, for jobs he names as a FigCraft test. Holds the Figma house rules adapted to FigCraft (duplicate first, versions in rows, section state colours, archive on his word), the file place and backup, the CLI traps found in the 5 Dec 2026 test (silent crop format, empty-ids fallback, rollback, HEIC), exports and the handover to After Effects. Use when a job builds, edits, checks or exports a design in FigCraft or a .figcraft file. Runs when he types its name, or when /llllloc:router picks it. Never used for a job he did not name as FigCraft, because Figma stays the studio tool.
---

# llllloc:tool-figcraft (5 Dec 2026)

FigCraft 0.20.0 (alpha, auto-updated daily; he kept 0.20.0 for the test, 7 Dec 2026) driven by `figcraft-cli`, never by its window. Craft lives in `llllloc:task-design`. FigCraft is a test tool: Figma stays the studio tool for decks, boards, client review and team files (FIGMA REPLACEMENT TEST verdict, 5 Dec 2026). A job moves to FigCraft only on his word.

## MUST HOLD ON EVERY WRITE

```
- [ ] Backup of the .figcraft in its Old/ folder before the first script of the turn (FILE).
- [ ] ONE FILE PER PIECE, like Figma: every round goes into the same .figcraft, open in the app from the first step and current after every write (START 0).
- [ ] Board checked by read-back: rows, gaps, names (VERSIONS 3); layers grouped by type (VERSIONS 9).
- [ ] Duplicate first: the version he saw stays untouched (VERSIONS).
- [ ] Every script's empty find is guarded: no node.set with ids [] (TRAPS 2).
- [ ] Read-back from the CLI after the build, numbers in the reply (CHECK).
- [ ] Designed in FigCraft: every interface part is a real layer built by the script. Only the product's own pictures (renders, photos, tile or app content) are images. Never draw a screen in a browser and convert it (10 Dec 2026, his words: "just design in FigCraft, don't design in chrome").
- [ ] Nothing leaves the Mac: no Share, Publish, figcraft-server, collab server, built-in AI panel.
```
Why: Share uploads the file unencrypted to a public server, and the AI panel calls outside services with a key. The app keeps its own copy of an open file and may save over a CLI write (precaution, not tested). A miss: stop, restore the backup, say what happened.

## TASKS

| Task | Read |
|---|---|
| Any build, edit or check | START, then `references/cli-mechanics.md` in full before the first script |
| A new version or a feedback round | VERSIONS |
| Export pictures, SVG, PDF or .fig | EXPORT |
| Move a frame into After Effects | AFTER EFFECTS |

## START

0. Open the job's .figcraft in the app before anything else: `open -a FigCraft "<file>"`. A new file: open it the moment the first script saves it (7 Dec 2026, his words: "you should open the figcraft project for me in the very begining"). SYNC THE TAB (10 Dec 2026, his words: "fix this issue once and for all"). A tab with unsaved changes of its own (a dot after its name) never reloads a CLI write, so he sees an old version. Through the `ArtCraft` MCP tools (they attach to the open window): (a) before a write, `craft_call_tool` figcraft `inspect_ui`: `status.dirty` true on the job's tab after he worked in it means his edits are the spec: ask him to keep (Cmd+S) or discard, never write over them; (b) ONE FILE, NEVER A CLICK OF HIS (11 Dec 2026, his words: "avoid having me hit close it with dont save to re open at all cost" and "why dont just do everything in one file like figma"). Tested on 11 Dec: a CLEAN tab reloads a CLI write on `file.open`; a tab with unsaved changes keeps its own copy. `file.open` answers `stale: true` in BOTH cases, so the flag proves nothing. Before every write: `inspect_document {document: <path>}`. `dirty` false: write the same file (`--in-place`, copy in `Old/` first), `file.open`, then prove it with `inspect_document` (a node this build made is there). `dirty` true: his unsaved edits are the spec: read them (`get_node`), then `save_file {document: <path>}` keeps them on disk, then build on top. Never `file.revert` (auto mode blocks it, never retry), never a numbered copy of the file. (c) In the open app run reads, `file.open` and `save_file` only, never a command that changes a tab (`text.rescanFonts` dirtied it on 11 Dec; check fonts with the CLI `file.fontReport`). The app's `batch` tool runs a script's commands on the open tab as one undo step: the route for a small edit on a file he has open. Tested on the armor file 10 Dec 2026: stale found, reverted, current. Needs his FigCraft Settings › AI agents: both folders set to `/`, the whole Mac, so his Desktop, code jobs and the CREATIVE drive all reload (his pick, 10 Dec 2026; Browse does nothing, type the path). A shortcut (symlink) into an allowed folder does not help: the real path is checked (tested 10 Dec 2026). A path refused, or no `ArtCraft` tools in the session: `open -a FigCraft "<file>"`. The same tools also edit the open window live; the CLI route stays the main build route.
1. `figcraft-cli --version`: note the version (auto-updated daily since 7 Dec 2026). Newer than 0.20.0: say so, the traps below may have changed. Missing: the install card is `llllloc/1_Connectors/1_Apps/FigCraft/README.md`; install it again from the card and name it in the reply (core rule 1, 6 Dec 2026).
2. Read the job's `DesignSystem_<Name>_V<N>.md` first (`llllloc:task-design-system` when none). The design lives in the job, never in this skill.
3. One read before any write: the whole page tree with `scripts/figcraft_tree.py <file> <root id> <out.json>` (one CLI batch per depth level), fonts with `file.fontReport`. Read again only after a failed script.
4. Build each round as ONE `figcraft-cli run` script, written by a small generator in the job's Scripts folder, numbered (`01_R1_build.json`, `gen_01_R1_build.py`). A script is one undo step: any failing step rolls the whole script back and nothing is saved. Then render, look, fix.

## FILE

- Place: `*_PROJECT FILES/***_DESIGN FILES/FigCraft/<YYMMDD_Client_Project>_<piece>.figcraft`, never in `*_CLAUDE` (memory project-files-rule). A new path gets its map row the same turn (core rule 16).
- One file per piece (the UI, the app icon), every round inside it as rows (VERSIONS 3). Before the first script of a turn: copy it to `FigCraft/Old/<file stem>_before_<round>.figcraft`, then write with `--in <file> --out <file> --in-place` (START 0 b).
- After the last write of a turn, `file.open` it and prove the tab is current (START 0 b).

## VERSIONS (the Figma house rules, adapted)

1. Duplicate first, edit the copy (`edit.duplicate`, rename). This includes a version Claude built earlier the same day, and every fix round before he sees the work: lint, fresh reader, ratio or judge fixes (10 Dec 2026, his words: "Dont delete the old versions of you"). The original stays untouched and visible. A round rebuilt from a script instead keeps the round before on the board: its frames, or a render of its `Old/` file, in a red `DRAFTS` section, never only in `Old/`.
2. Names carry the version: `<FRAME>_v<n>`, counted as `llllloc:task-files-organize` THE VERSION COUNT, or the job's round tag (`AMP-SB_02 R2`). Two options in one round: `_v1.2A`, `_v1.2B`.
3. Rows, as `llllloc:tool-figma` 1 (11 Dec 2026, his words: "group things together more ... but still make them row by row"). A piece is one design: a direction, a slide, a set of screens; its screens sit side by side in ONE section. One row per piece, oldest left, newest right, 200 px gaps, rows 700 px apart, row start x 0. A past version stays in its row at full size (its frames, or its render in a red section), never as thumbnails in a block of their own. Section names are short: `<piece> <name> v<n>`, 45 characters at most. Used refs and parts are a paired board 200 px under the newest version; references in a purple section left of x 0; drafts in one red row under the last row. CHECK before the reply: read every top-level box back (`node.get` id 1); every row starts at x 0, every gap is 200 in a row and 700 between rows, every name fits. A fail: fix the script, build again, check again. He caught a wrong board twice on 11 Dec 2026.
4. Section colour is the state, fill at 44 % on the paint (tested 5 Dec 2026): yellow `#FEF660` just updated, green `#85FE60` final, red `#F84F4F` past, `#444444` layout options. A new version is a new yellow section; the one it came from turns red. Yellow waits for his word: every reply that leaves one names it and asks "Good? Say archive."
5. Archive only on his word: `object.moveToPage` to the page `Archive` (`page.add` if missing), into its row; then line up the working page (row starts on x 0, gaps 200 and 700).
6. A main component edit repaints every round that uses it. Before editing a master, detach the instances in older rounds (`component.detach`), then duplicate, then edit. Copies keep the overrides of the round they came from: `component.resetOverride` where the new round must follow the master.
7. His own edit in the app is the spec: read it back before the next round, never undo it.
8. Branches (`branch.create`) only when he says so (6 Dec 2026, his words), because he picks by comparing side by side and a branch shows one direction at a time. His word: one branch per big direction, the same key frames of each exported onto one compare sheet, the winner merged with `branch.merge`, the loser `branch.archive`. Options for one frame stay side by side on the canvas.
9. GROUP BY TYPE (10 Dec 2026, his words: "group things more ... so i can move things or identify group of things easily"). Inside every frame, in the build script: one named group per kind, bottom to top `BACKGROUND`, `GRID`, `TITLE`, `SUBJECT` (the hero, named after it: `ARMOR`), `CALLOUTS` (one group per callout inside), `HUD` or `TARGET`, `LABELS`. `object.group {ids, name}` with `as`, then `arrange.front` on each group bottom first, because grouping moves the stacking. Check: export every frame before and after and compare the pixels: 0 changed (armor test: 5 frames, max diff 0).

## CHECK

- Read back with the CLI, never by eye alone: every frame size, every card and photo box, every text string, fonts with `file.fontReport` (0 missing). Paste the numbers in the reply.
- Render and look: `figcraft-cli render <file> -o <png> --scale 1`, scaled to 1000 px with `sips -Z 1000` before reading (memory LOOK SMALL).
- `node.get` leaves out a corner radius of 0 and has no parent field: read 0 for a missing radius, build the tree from `children`.
- A number off the spec or a wrong render: go back to START step 4, fix it in a new script, render and read back again. Never reply on a failed check.

## EXPORT

- On his `export` (as in Figma), JPG or PNG to the job's design export folder (`llllloc:task-files-organize`).
- Export by id, not by folder: one `figcraft-cli run` with `file.export {ids, format, scale, path}` per frame. `export -o <folder>` writes every top-level node, parked master components included.
- Speed, 7 storyboard frames, 5 Dec 2026: PNG 1x 2.4 s, PNG 2x 4.4 s, PDF 5.3 s, JPG 2.5 s.
- SVG keeps live text only with `svgOutlineText: false`. PNG, JPG and WebP fail above 16,384 px a side (GitHub #2915); PDF and SVG still work.
- `.fig` for Figma: `figcraft-cli export <file> --format fig --strict -o <out>.fig`. `--strict` writes nothing if content would be lost. Experimental: until he has opened one in Figma, never send a FigCraft `.fig` to a client or teammate. Never copy and paste FigCraft layers into Figma: text becomes shapes (#2524).

## AFTER EFFECTS

Tested 5 Dec 2026, AE 2027: PNG and PDF come in flat. SVG and PDF through "Create Shapes from Vector Layer" lose the photos and come out near empty. The editable route is a rebuild:
1. Read the frame tree with `scripts/figcraft_tree.py`.
2. Map each image fill to its file on the Mac: the fill's `image` is the SHA-256 of the source file (hash the job's photos).
3. Write the normalized tree (`kind` rect, ellipse, image, text with absolute x, y, w, h) and build it with `scripts/build_from_tree.jsx` through `llllloc:tool-after-effects` (its bridge and save rules). It made live text, shape cards and mask-cropped photos at 96.5 % match.
A font the Mac lacks (Inter Bold) falls back: set an installed face and say which.

## REPLY

Lead with done or not done, the file path and the section to look at, the read-back numbers, the yellow sections, what was not checked.

Tests for a change to this skill: `TESTS.md` (old against new, `llllloc:task-skill-creator`).

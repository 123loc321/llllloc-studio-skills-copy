---
name: tool-atlas
description: "How Claude runs and tunes the sorting system of his library app Atlas_Rust (the ATLAS FEED job): the 10-folder tree, the model pipeline (Decider for pictures, Qwen for videos), a sort or dry run, a review round built from any batch log with the rule changes his marks suggest, an undo, and the 10:30 daily feeder with its health check. Runs when the user types its name, or when /llllloc:router picks it for his Atlas_Rust library: sorting, a review round, an undo, the daily feeder, its tags or its rules. Tuning means editing rules.json, never the code. Never writes to the library without an undo list and a read-back, never deletes, never stops the feeder's launchd job. Single calls (find, tag, view) go through the Atlas_Rust connector."
---

# llllloc:tool-atlas (V2, 12 Dec 2026: Atlas_Rust replaces Atlas)

His words, 9 Dec 2026: "create skills, hooks, scripts, tools, plugins... whatever the best for this whole process so we can keep fine tuning in the future."

The job folder is the ATLAS FEED row of `llllloc/3_Project maps/Project map_Code.md`. Every script sits in `<job>/_CLAUDE/5_Tests/sorter-dryrun/` (the sorter folder). Run them from there with the launchd Python `../tagger-bakeoff/env/decider-venv/bin/python`: Pillow and the Decider live in it. Every measured score: `bench/RESULTS.md`. His words and choices: the job's `HIS-WORDS.md` and `DECISIONS.md`.

## TOP RULES
1. TUNING IS DATA. Every floor, hand-sorted board, folder hint, feeder source and tag list lives in `rules.json`, with its date and his words under `why`. Board meanings live in `tree_v2.json`. Change the value, then run `prove_rules_equal.py`. Never edit the logic for a tuning change. Why: each of his six review rounds changed one number or one list.
2. EVERY ATLAS WRITE: undo list first, read-back after, 0 faults or stop. `apply_batch.py <x_plan.json>` does all three. `undo_batch.py <x_undo.json>` puts a batch back. Nothing is ever trashed or deleted: `atlas_rw.py` refuses those tools. Check `library_info` path equals `atlas_ro.LIBRARY` (`~/Library/Application Support/Atlas_Rust/Libraries/My Library`) first; never check it by name. Never switch library while he works.
3. A dry run uses `atlas_ro.py` only. A new kind of move is shown on a review page before it runs, except the daily feeder and the big sort (his standing yes, 9 Dec 2026).
4. Never stop or unload launchd `com.llllloc.atlasfeed`. Before any run: `pgrep -f "bigsort.py|feeder.py"` empty, and reuse a Decider already answering `curl -s 127.0.0.1:8790/health`, never start a second one.
5. His own boards stay his: Grid, Talking head, Showreel, Web (`sort.hand_sorted_boards`). Videos already in the library never enter or leave 01/02. One item may sit on several boards: a second board is added, never moved (9 Dec 2026: "1 item can appear in different folder"). Idea boards keep every item.

## ATLAS_RUST (12 Dec 2026, his words: "i want to replace altas by atlas _ rust fully")
- `atlas_ro.py` and `atlas_rw.py` keep the old tool names and reply shapes, and run each call through `/Applications/Atlas_Rust.app/Contents/MacOS/atlasrust` (its private socket). The other scripts did not change. The old Atlas client: `Old/2026-12-12_old Atlas MCP/`.
- The feeder opens the app with `open -g -a Atlas_Rust`: its connector answers only while the app runs. Never drive his window: data calls only.
- Test before any new kind of write: an off-screen copy on a scratch library, `ATLAS_RS_INSTANCE=<name> ATLAS_RS_LIBRARY=<its library>` in front of the script, its own state and log (a copy of the sorter folder). How the 12 Dec test was run: the job's `bench/RESULTS.md`.
- Differences: Atlas_Rust imports a file it already holds, so `import_files` skips by content hash first, and a file it refuses raises (retried next day, never "duplicate"). It has no download from a link: the client downloads, names the file by its type, then imports. The original post is the second link (`moreURLs`, Atlas_Rust V16, 12 Dec 2026). Searches by link are exact matches.
- `copy_from_old_atlas.py` copies items found only in the old Atlas library (only reads it), with tags, boards and links; `--dry` counts first. Used 12 Dec 2026 for 24 items on his yes. `move_original_post_links.py` moved 37 notes' `Original post:` lines into `moreURLs` the same day.
- No match yet: text-to-picture search and look-alike search (`search_by_description`, `find_similar`, `view_items`). A script asking for them stops with a clear error. The reference pulls search by tags instead (`llllloc:references-design` `scripts/atlas_refs.py`). `undo_batch.py` lists stay the way back, never the app's own undo (it shares his Cmd+Z).

## THE TREE
Ten folders, `01 MOTION` to `10 OTHER`. Each holds its boards and a `Free estate` holding board (named `*_Free estate` so it sorts first). Board ids: `tree_ids.json`. An unsure item goes to its folder's Free estate, never stays in a source (Round 5, 9 Dec 2026: "why cant they move to free estates ?").

## THE PIPELINE AND WHY
| Step | Rule (values in rules.json) | Why, measured on his marks |
|---|---|---|
| Picture to board | Decider 2B sure at `picture_board_floor` (0.3) | Decider 90% on pictures. At 0.5 good 06 and 08 picks stayed behind (Round 4). Round 5: 63 of 63 |
| Decider says no board | Qwen decides, except in `no_qwen_takeover_folders` (01) | Round 6: Qwen right 32 of 34 outside 01. In 01 its SaaS picks were Grid |
| No board from either, picture | the wrong-folder check: folder question, then board | Round 5 leftovers: 7 of 10 sat in the wrong folder |
| Video to board | Qwen 3.6 35B and Decider agree. `video_qwen_alone_boards` (Tutorial, Flow) on Qwen alone. `video_never_auto_boards` (TVC) never | Qwen 93% on videos. Tutorial: Qwen found 13 of 15, Decider 5. TVC 0 of 2 |
| Folder first (Inbox, no-home, idea boards, new saves) | pictures: Decider at `folder_floor` (0.5). Videos: Qwen equals Decider. Unsure: the guessed folder's Free estate | Round 5: 47 of 50 folder moves right |
| Tags (`tagger.py`) | Qwen picks from the fixed list, plus `angle:` and `shot:` on photo-like stills. Adds only, his own tags win | His words: "i prefer to be tagged", "it missing camera angle" |

Decider takes at most 4 images. Qwen4 35B was tested 9 Dec 2026: 91% right but finds fewer, 1.14 s an item. Qwen 3.6 stays (`2_Research/RESEARCH_Local model stack`).

## TASKS
| He asks | Do |
|---|---|
| Is the feeder ok | `python3 feeder_health.py --full`. A problem: THE DAILY FEEDER below |
| Change a rule | Edit the value in `rules.json` and its `why` (date + his words), run `prove_rules_equal.py`, name the decisions it changed |
| Review a batch | A REVIEW ROUND below |
| Undo a batch | `python3 undo_batch.py batches/<name>_undo.json`. The big sort's journal is `bigsort_undo.jsonl` (id, added, removed per move) |
| Sort a new set | Copy the shape of `pilot_batch7.py`: `pick_folder`, `pick_board`, a plan file, then `apply_batch.py`. Log every row with its rule and Decider confidence, so a review can be built from it |
| A new feeder source | `rules.json` `feeder`: Pinterest board name to `[folder, board]` (`"skip"` = a job board), Cosmos names in `cosmos_*`. Run the proof |

## A REVIEW ROUND
```
- [ ] 1 Build: python3 review_round.py build batches/<log> [--proposal] [--per-strip 5]
- [ ] 2 He marks and sends. Unmarked = no answer, never a Yes
- [ ] 3 Read: python3 review_round.py read <N>
- [ ] 4 Show him the score, his notes word for word, the suggested rule changes. Change nothing yet
- [ ] 5 His yes: apply, tune, prove, log
```
1. `build` takes a batch log (with its `_plan.json`), a proposal list (`--proposal`: nothing moved yet, a Yes moves it) or the big sort's journal (sample it with `--per-strip`). It writes `8_Review page/Round N/` with its `Open Review Page.command` (port 8770 + N) and never overwrites a round. Open it for him in Ego Lite.
2. `read` writes `Feedback_Round N/Round N_result.md` (tables by board, rule, folder, kind, Decider confidence; his notes; suggested `rules.json` edits) and `batches/reviewN_plan.json`. The plan reads Atlas live: an item already where his mark wants it is skipped. A stay he marked No has no place: his note says it, or ask.
3. Step 5: `apply_batch.py batches/reviewN_plan.json` (0 faults, else `undo_batch.py` and back to step 3). Then the rule values he approved go into `rules.json`, `prove_rules_equal.py` runs, and one dated line goes into `bench/RESULTS.md`.
Tested 9 Dec 2026: Round 6 gave the same 44 items as the hand-made page and the same 32 moves batch 10 made. Round 4 read back 44 of 74 moves right and flagged Fine art 0 of 20, as `bench/RESULTS.md` says. The feeder writes no move journal yet, so its daily moves cannot be reviewed; the big sort's journal has no rule text or confidence.

## THE DAILY FEEDER
- 10:30 every day (his words: "every morning please, 10h30 am"), launchd runs `feeder.py` with the venv Python. It reads the Pinterest board feeds, his public Cosmos collections (Cosmos API) and the Atlas Inbox, imports, sorts, tags. State: `feeder_state.json` (links seen). Quiet log: `feeder_log.txt`.
- The attached link is the item's own Cosmos or Pinterest page; the original post is a second link (his words, 9 Dec 2026). Cosmos serves some videos as VP9: the feeder converts them to H.264 first.
- HEALTH: the llllloc SessionStart hook `atlas-feed` runs `feeder_health.py`. Silent when all is well (his words: report "no need"). One line when it did not run, crashed, ended with an error, a source blocked it (Cosmos 429), Atlas_Rust had another library open, it placed none of 3 or more items (Ollama or the Decider down), or nothing new came for 3 days (`rules.json` `health`). On that line: read the tail of `feeder_log.txt` and `feeder_launchd.log`, fix the cause, run `feeder.py` once by hand (it holds `feeder.lock`), then `feeder_health.py --full`.
- QUALITY AND SPEED (10 Dec 2026, his words: "identify what's wrong in the process and then auto fix it by it self, what i want to focus is quality and speed"): `feeder_health.py --full` also flags saves failing on 2+ days (still failing in the newest run), a run 2x slower per item than the last 7, a run leaving most items unsure in a Free estate, Inbox leftovers and untagged items (limits in `rules.json` `health`). The Claude scheduled task `atlas-feed-check` (about 11:09 daily) fixes what it finds (rerun, backfill, a script fix with the old file in `Old/`), then looks at 20 recent placements from `quality_sample.py`, moves wrong ones with `apply_batch.py` (`how:claude-check`), logs the score in `bench/RESULTS.md`, and only suggests `rules.json` changes.
- `feeder.py --baseline` marks everything as seen and imports nothing: only for a new state file.

## STANDING DECISIONS
Newer ones go into `rules.json` `why` and the job's DECISIONS.md, not here.
- 8 Dec 2026: his 10 folders. Videos never move into or out of 01/02.
- 9 Dec 2026: Grid, Talking head and Web are his ("maybe i'll organize grid my self"). Fine art is "for tradiational painting, oil painting only". No new 01 boards: "then just move them to free estate". Idea boards "they are idea": add, never remove.

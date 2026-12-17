---
name: task-stock-sourcing
description: Finds and downloads stock footage and b-roll for the shots a film has no footage for. Writes a shot need per beat, searches Magnific stock through its connector first, then Envato Elements, free sites (Pexels) and, on an internal job or when better, YouTube time ranges; picks by eye from labelled thumbnail sheets, downloads 2 to 4 options per beat at 1080p or more as H.264 MP4, checks 3 frames per clip, and writes STOCK-INDEX.md plus one contact sheet per beat. Use when he asks for stock footage, b-roll, a footage pull, clips for missing shots or "find clips for", or types its name, or /llllloc:router picks it. Never downloads from Artlist while it is signed out, and never re-encodes a file that is already H.264 MP4.
---

# llllloc:task-stock-sourcing (12 Dec 2026, first run: BEST a client, 51 clips)

## TOP RULES
1. Look before you pick, look again after you download. Every pick comes from a labelled thumbnail sheet, and every downloaded clip gets a 3-frame check (`scripts/qc.sh`). Why: on the first run 1 YouTube cut had a burned-in title and 2 clips had Russian store signs that the thumbnail hid.
2. People must be from the job's region (13 Dec 2026, his words: "if any footage has people in it, tthey need to be in a client region"). On a client job that means South and Southeast Asia, India, Australia and New Zealand, the Middle East, North Africa; another job uses its own market. Search with region words ("Indian", "Malaysian", "Vietnamese", "hijab", "Arab", "Saigon"), then judge faces, clothing, signage and setting together on the 3-frame QC. A clip with people from outside fails and goes to `_DELETE/not <REGION> people/`; a doubtful one is flagged UNSURE in the index. Why: generic searches return European and American stock, and 8 of 62 first-run clips failed this check.
3. Never re-encode an H.264 MP4 download. `scripts/dl.sh` only converts HEVC, ProRes, VP9 or AV1. Why: a probe bug re-encoded 31 clips on the first run.
4. Links from Magnific expire about 5 minutes after `stock_download` gives them (`exp=` in the link). Ask for the links, fetch every file at once, convert afterwards. Why: 6 of 50 downloads failed while waiting in a queue.
5. Envato: his account, his yes (12 Dec 2026, his words: "it's ok we can do this", "download for me"). Claude downloads through Ego Lite, one item at a time, only the clips the job will use (about 10; no stockpiling), and never hides that it is automated. Envato's terms ban bots and mass downloads, and the account can be suspended: that risk is his and known. In the script, arm `page.waitForEvent("download")`, click the Download button, then `saveAs` in the same script, or the download is lost. No licence prompt showed on 12 Dec 2026: the licence goes to the active workspace.
6. YouTube when it is better (12 Dec 2026, his words: "if youtube clips are better use them"). Cut only the range with `scripts/yt.sh`, mark it "YouTube, not cleared" in the index: YouTube's terms have no internal-use exception, so keep it out of anything that leaves the client.
7. Files go to the project, never into the brain: `1_VISUAL ASSET/FOOTAGE/STOCK/B<nn>_<BEAT>/`, named `B<nn>_<what-3-5-words>_<Source>_<id>.mp4` (YouTube adds `_<mmss>-<mmss>`). Rejects go to a `_DELETE/<reason>/` folder beside them, never deleted.

## SOURCES, IN ORDER
| Source | How | Traps |
|---|---|---|
| Magnific stock | `stock_search` (content_type video, video_type footage, ai_generated excluded, orientation landscape), then `stock_download` (type video) | 50 results a page. Some Getty-delivered items arrive at 720p: check size, under 1080p goes to `_DELETE/below 1080p/`. Page link for the index: the `url` field of `stock_get`, never built by hand. Recheck `account_balance` after the run: the balance did not move on the first run, the price page says downloads cost credits |
| Envato Elements | Ego Lite (`ego-browser skill` first). Search `https://app.envato.com/search?itemType=stock-video&term=<words>`; item `https://app.envato.com/stock-video/<full id>` | No API on any plan. Files come as ProRes MOV: convert, keep the original in `_DELETE/original codec/`. Strong on breadth, skews European |
| Pexels | `curl -sL -A "Mozilla/5.0" -o <id>.mp4 https://www.pexels.com/download/video/<id>/` (no account) | Many clips are vertical or US streets; overused |
| YouTube | `yt-dlp --flat-playlist --print "%(id)s|%(title)s|%(duration)s" "ytsearch10:<words>"`, proxy frames every 4 to 8 s to find the range, then `scripts/yt.sh` | Cuts snap to a keyframe: start 1 s after a title. Reject channel bugs, subscribe buttons, talking heads, letterbox unless noted |
| Artlist | Only when he is signed in; his picks by eye | Off while signed out |

## STEPS
Copy and tick:
```
- [ ] 1 Shot needs written (beat, 3 search phrases, look, region rules, 2-4 options)
- [ ] 2 Searches fired at once, one helper per source or beat group
- [ ] 3 Thumbnail sheet per beat, picks made by eye
- [ ] 4 Downloads: links asked, files fetched at once, then converted
- [ ] 5 Size and codec checked: every clip 1080p+, H.264 MP4
- [ ] 6 3-frame QC per beat folder; rejects moved to _DELETE
- [ ] 7 Gaps filled from the next source; still missing named
- [ ] 8 Index and contact sheets built; report written
```
1. Read the job's script (`*_CLAUDE/4_Story/SCRIPT-LATEST.md`) and look notes. List only the beats with no footage on disk.
2. Fire one background helper per source or beat group in one block. Each helper returns `id | title | thumbnail url` lines, not prose.
3. Thumbnail sheet: lines `<image url or path><TAB><label>` into `python3 -P scripts/sheet.py <out.jpg> "<title>"`, scale with `sips -Z 1300`, look. Magnific thumbnails: `https://videocdn.cdnpk.net/videos/<uuid>/horizontal/thumbnails/large.jpg` (uuid from `previewUrl`). Pick 2 to 4 per beat, more only when one beat has several needs (B02: consumers plus livestreamers).
4. `scripts/dl.sh "<url>" "<beat folder>" "<name>.mp4"`, all at once, then wait for every one to finish.
5. `llllloc:judge-delivery` `kind=stock` on the beat folder. A fail: back to step 3.
6. `scripts/qc.sh "<beat folder>" "<scratch>/qc"` , then the `llllloc:judge-delivery` eye pass on the sheet. A reject: move to `_DELETE/<reason>/`, go back to step 3.
7. A gap left after Magnific: Envato, then Pexels, then YouTube. Still missing after all four: name it with the best fallback (a motion graphic, a clip on disk).
8. Put `magnific_urls.tsv` (`id<TAB>url<TAB>title<TAB>author`, from `stock_get`) and `clip_notes.tsv` (`file prefix<TAB>note`) in `STOCK/_INDEX/`, copy the scripts there, run `python3 -P scripts/build_index.py "<STOCK folder>"`. It writes `STOCK-INDEX.md` (size, fps, length, codec, link, licence, note per clip) and `<beat>_CONTACT SHEET.jpg` in each beat folder. Done when the index prints 0 below 1080p and 0 not H.264.

## OUTPUT
- The beat folders, `STOCK/STOCK-INDEX.md`, one contact sheet per beat, the scripts in `STOCK/_INDEX/`.
- Reply: clips per beat, what is still missing with its fallback, licence notes (YouTube not cleared, Envato licence name), the credit balance before and after.

## TOOLS
`yt-dlp`, `ffmpeg`, `ffprobe` (Homebrew), Pillow for `sheet.py` and `build_index.py` (`pip install pillow`; run with `python3 -P`, not `-I`, so Pillow loads), `ego-browser` for Envato. Scripts: `scripts/dl.sh`, `scripts/yt.sh`, `scripts/sheet.py`, `scripts/qc.sh`, `scripts/build_index.py`.

Editing this skill: test prompts in `TESTS.md`, change history in `NOTES.md`.

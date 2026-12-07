---
name: tool-rclone
description: "How Claude moves files between Google Drive and his Mac with rclone and the Rclone UI app, for llllloc and the studio jobs, every upload and download at maximum speed. Use when he asks to upload, download, mirror or speed up Google Drive files, or names rclone or Rclone UI. Uploads run at once. Never deletes, and a mirror that would move Drive files waits for a dry run and his go."
---

# llllloc:tool-rclone (V3, 18 Nov 2026)

## TOP RULES
1. NEVER DELETE. Downloads use `copy`, never `sync`: sync deletes on the side it writes to. A mirror up to Drive moves every removed or replaced Drive file into `_DELETE/<date>` inside that Drive folder (`--backup-dir`). Never `rclone dedupe`, `delete`, `purge` or `cleanup`, above all on a client's Drive.
2. HE WATCHES BIG JOBS (his words, 28 Oct 2026: "but you didn't use the rclone ui?"). Start every job over a few GB through Rclone UI's engine (RC in DOWNLOAD), so it shows in Transfers. The maker's Rclone UI 3.7.5 hides a job until its first file finishes, and its Quit warning misses it, so quitting kills the job with no warning (28 Oct 2026). His build from `his-changes` (RCLONE-UI-LOC installer in `CODE/Apps/Rclone UI/`) fixes both. On the maker's build: tell him the job shows after its first file, and never ask him to quit or restart the app during a job. Terminal (`-P`) only when Rclone UI is closed, in a window he can see.
3. UPLOADS RUN AT ONCE, A MIRROR CAN WAIT (4 Dec 2026, his words: "you have my permissions to upload publish everything yourself, full automation"). A plain upload (UPLOAD: adds files, never replaces or moves one on Drive) needs no dry run and no go. A mirror can move Drive files: run `drive-mirror.sh ... --dry-run` and show what would upload and what would move to `_DELETE`. Nothing would move: run it. Something would move: wait for his "go". A mirror runs only with a write remote, never from an unplugged drive or an empty folder (the script stops with "Nothing done").
4. HIS YES for: a Google sign-in (passwords are always his), ticking a Google policy or terms box, pressing Allow on a NEW permission (write access is bigger than read). His "do this for me" on 28 Oct 2026 covered those two logins only.
5. MAXIMUM SPEED, EVERY JOB (10 Nov 2026, his words: "always be at maximum speed, no matter what type of situation"). Every job, script, RC call or Terminal line, carries the SPEED flags below from the first second, never added after it is slow. A running job is never stopped to change a flag: a restart starts every unfinished file again from zero (10 Nov 2026: two restarts threw away 39% of an 11.8 GB upload and won nothing). Slow job: `networkQuality -s` first, then read SPEED before blaming anything. On 28 Oct 2026 the line fell from 160 Mbps to 27 Mbps. No tool beats the line.
6. THE KEY NEVER LEAVES THE MAC. Client ID and secret live in `~/.config/rclone/llllloc-client.txt` (mode 600). Never in a note, a chat, a skill or the repo. Never print it.
7. EVERY RC CALL CARRIES THE ENGINE PASSWORD (18 Nov 2026, Rclone UI V4, his yes). The app makes a new random password at each start and hands it to `rclone rcd` as `RCLONE_RC_USER` and `RCLONE_RC_PASS`. Read both from the running engine, then send them with every call: `P=$(pgrep -f "rclone rcd" | head -1); U=$(ps eww -p $P | tr ' ' '\n' | sed -n 's/^RCLONE_RC_USER=//p'); PW=$(ps eww -p $P | tr ' ' '\n' | sed -n 's/^RCLONE_RC_PASS=//p'); curl -s -u "$U:$PW" -X POST localhost:5572/<call>`. Never print or save the password. A 401 means it is missing or the app restarted: read it again, then go back to the call. Costs about 0.02 s per call.
8. CHECK THE TARGET FOLDER BEFORE AN UPLOAD (3 Dec 2026, his words: "put the v3 final folder here instead"). Read the target folder's name and its parent first (Drive connector `get_file_metadata` on the ID, or `rclone lsf` on the parent), and name both in the reply. A folder ID is never taken for the name a note gives it. A new version folder goes beside the older version folders (`Render/V1`, `V2`, `V3`), never inside an older version's folder. Why: the V3 finals went into `Render/V2.2` because a note called that ID "CLIENT DELIVERY". Wrong place found after an upload: one server-side `rclone moveto` of the folder (keeps its link), then fix the map row.

## SETUP (28 Oct 2026)
| Thing | Where |
|---|---|
| rclone 1.75.2, official arm64 binary (Homebrew failed: portable Ruby could not reach GitHub) | `~/.local/bin/rclone`, checksum checked against `downloads.rclone.org/v<ver>/SHA256SUMS` |
| Accounts | `~/.config/rclone/rclone.conf`. `gd-studio` = <e-mail>, scope `drive.readonly` (all downloads). `gd-studio-write` = same account, scope `drive` (uploads, mirror) |
| Own Google key | Google Cloud project `llllloc-rclone` (org <your-domain>, work account). Auth Platform: External, In production, Drive API on, branding links <your-domain> and /privacy-policy, authorized domain <your-domain>. Desktop client `rclone mac` |
| Rclone UI, his own build V4 (maker 3.7.7 + his Transfers fixes, 18 Nov 2026) | `/Applications/Rclone UI.app`, uses the system rclone. Engine: `rcd` on `localhost:5572` with a password per start (TOP RULE 7). Settings: `~/Library/Application Support/com.rclone.ui/store.json`. Source and newest installer: `CODE/Apps/Rclone UI/` (branch `his-changes`, on the weekly app check; build needs Rust in `~/.cargo`) |
| His scripts | `CODE/Scripts/Drive Download/` (map row in Project map_Code). `Drive Download.command` (also on his Desktop), `drive-download.sh`, `drive-mirror.sh`, `Add Google account.command`, `drive-id.zsh` |
| Logs | `~/Library/Logs/Drive Download/` |

Why our own key: rclone's shared key "will stop working during 2026" (rclone.org/drive). In Testing mode a sign-in expires after 7 days, so the app stays In production.

## TASKS
| He wants | Do |
|---|---|
| Download a Drive link | DOWNLOAD |
| Finish a slow Cyberduck download | Ask him to press Stop on the Cyberduck row. Then DOWNLOAD into the SAME folder: finished files are skipped, a half file is downloaded again whole |
| Watch or check a job | POST `localhost:5572/core/stats` (bytes, speed, transferring) and `job/status`, with the password (TOP RULE 7) |
| Upload a Mac folder | UPLOAD |
| Mirror a Mac folder (keep Drive the same as the Mac) | MIRROR |
| Another Google account | He double-clicks `Add Google account.command` (read-only `gd-<name>`), or Claude runs `rclone config create gd-<name> drive client_id=... client_secret=... scope=drive.readonly` from the key file and opens the printed `127.0.0.1:53682/auth` link in an Ego Lite Space where that account is signed in |
| Cyberduck instead | Its Transfers toolbar, Connections (hidden behind `»` in a narrow window): 10. Pref `queue.connections.limit`. 1 meant 0.85 MB/s |

## DOWNLOAD
1. Destination from the project map row and an `ls`. Never guessed (core rule 5).
2. Check the account sees it: `rclone size gd-studio: --drive-root-folder-id <ID> --json`. A Shared with me folder may be shared to another of his accounts and still open by ID.
3. Start it. RC (Rclone UI open, big job), with the password (TOP RULE 7): POST `localhost:5572/sync/copy` with `{"srcFs":"gd-studio,root_folder_id=<ID>:","dstFs":"<dest folder>","_async":true,"_config":{"Transfers":8,"Checkers":16,"MultiThreadStreams":8,"MultiThreadCutoff":"64M","BufferSize":"64M","UseListR":true,"Retries":5,"LowLevelRetries":20}}`, then `caffeinate -i -w <rcd pid> &`. Otherwise `drive-download.sh <link> gd-studio <parent folder>`.
4. CHECK after 20 s: `core/stats` shows speed and transfers. Zero: read `job/status` error and the log, fix, go back to step 3.
5. Reply: size, files, speed, where to watch. At the end `rclone check` one way: `0 differences`, or name each file.

`drive-download.sh` names the new folder from the top level of Shared with me or My Drive. A deeper folder gets its ID as the name, so give such a job its full destination path in step 3.

## UPLOAD (4 Dec 2026)
1. Mac folder (`ls` it) and the Drive target, read first (TOP RULE 8).
2. `rclone copy "<mac folder>" "gd-studio-write,root_folder_id=<ID>:<folder name>" --ignore-existing` with the SPEED upload flags. A big job goes over RC `sync/copy` with the password (DOWNLOAD step 3) and `"IgnoreExisting":true` in `_config`, so he sees it in Transfers and nothing on Drive is replaced. Line proved with `--dry-run` 4 Dec 2026.
3. CHECK: `rclone check` one way: `0 differences`, or name each file. Reply with the Drive link.

## MIRROR
1. Mac folder (`ls` it) and Drive folder link from him.
2. `drive-mirror.sh "<mac folder>" gd-studio-write "<drive link>" --dry-run`. Show the would-upload and would-move lists.
3. Nothing on the would-move list: the same line without `--dry-run`, at once. Something on it: his go first. Hourly runs only on his word, as a launchd job that calls the same script.
4. CHECK: `rclone check "<mac folder>" gd-studio-write: --drive-root-folder-id <ID> --one-way --exclude "/_DELETE/**"`. Differences: go back to step 3.

## SPEED (10 Nov 2026)
His Mac has 68 GB of RAM, so memory never limits these numbers. Both scripts carry them since 10 Nov 2026.
| Job | Flags (RC `_config` key in brackets) |
|---|---|
| Download, any size | `--transfers 8 --checkers 16 --multi-thread-streams 8 --multi-thread-cutoff 64M --buffer-size 64M --fast-list` (Transfers, Checkers, MultiThreadStreams, MultiThreadCutoff, BufferSize, UseListR). Many streams split one big file, so a single file also downloads at full line speed |
| Upload, many files | `--transfers 8 --checkers 16 --drive-chunk-size 128M --order-by size,mixed,50 --fast-list --drive-stop-on-upload-limit`. Over RC a Drive flag goes in the remote string: `"dstFs":"gd-studio-write,root_folder_id=<ID>,chunk_size=128M:"` |
| Upload, one file | `operations/copyfile` with `chunk_size=256M` in the remote string |

What was measured on his line, 10 Nov 2026: one 11.8 GB file went up to Drive at 4 to 5.5 MB/s with pieces of 8M, 256M and 512M alike. His line sent 24 MB/s on one connection to another server and Google answered in 40 ms. So the limit of ONE file going up is on Google's side, and no flag raises it. Drive cannot send one file over many connections. What raises the total is many files at once (8 transfers). Before a big single upload, tell him the time at about 5 MB/s (11.8 GB = about 40 min). Not tested yet: whether 8 files at once really reach 8 times the speed.

## TRAPS
- Rclone UI never updates itself. Settings, General, "Tap to update" installs the maker's build over his fixed one: never tap it, never ask him to (28 Oct 2026).
- `rclone copy` keeps an unfinished file as `.partial` and renames it when complete. A restart downloads that file again from zero.
- Google Docs come down as Office files. `--drive-skip-gdocs` leaves them out.
- A Google Doc, Sheet or Slides shortcut (`.gdoc`, `.gslides`, 171 bytes) holds only a doc ID. `rclone backend copyid` and the Drive connector both give 404 or "not found" when the file is not shared to his account: no tool gets it, the owner must share it (7 Nov 2026). A folder opened by ID shows no name: read it with the Drive connector `get_file_metadata`.
- "Download quota exceeded" (403) locks one popular shared file for about 24 h. No tool gets past it: wait, or "Make a copy" in Drive. Uploads stop at about 750 GB a day per account.
- An Ego Lite Space ended with `task.finish` cannot be reused: open a new one. His logins carry over.
- A run can print `Promise { <pending> }` and still have worked: read the page or the result, never retry blind.
- One Drive file (7 Nov 2026): `copyto "gd-studio,root_folder_id=<ID>:<path>/<file>.png" <dest>.png` started copying the whole folder (1.1 GB) into a folder named like the png. Cause not found. First `rclone lsf` that exact path, then copy with `--max-transfer` just above the file size, and `ls` the result.
- zsh: never write `$VAR:` before a path inside a remote string. `$R:l` is the lowercase modifier and writes locally. Use `${R}`, or `--drive-root-folder-id "${R}"` (8 Nov 2026).
- Lessons: list `llllloc/4_Lessons/Programs/rclone/`, read only the file that matches the job (29 Nov 2026).
- Research: `llllloc/5_Research cache/deep research/reports/Google Drive multi account downloads.md`, lines in `llllloc/5_Research cache/platforms/cyberduck.md`.
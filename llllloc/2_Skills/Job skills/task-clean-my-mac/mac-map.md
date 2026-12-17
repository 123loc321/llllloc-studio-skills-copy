# His Mac: where the fat lives (measured 5 Nov 2026)

## Contents
- SAFE: rebuilds itself or is a checked duplicate
- HIS CALL: ask first
- KEEP: never offer
- ADOBE: old versions
- MAXON: old Cinema 4D
- GOOGLE DRIVE
- TRAPS on his Mac

Sizes are from 5 Nov 2026. Measure again every run.

## SAFE (rebuilds itself or is a checked duplicate)
| What | Path | Size seen | How |
|---|---|---|---|
| After Effects debug capture | `~/Library/Preferences/Adobe/After Effects/<ver>/logs/DirectOutFastDraftCapture.ae3d` | 11.4 GB (25.4), 1.4 GB (24.3) | Trash the file. AE quit. |
| AE settings of versions not installed | `~/Library/Preferences/Adobe/After Effects/<ver>` | 0.4 GB | Trash the folder if no AE of that year is in `/Applications` |
| After Effects disk cache (his custom place) | `~/Desktop/Cache/Adobe/After Effects`, `~/Desktop/Cache/Media Cache Files`, `~/Desktop/Cache/Peak Files` | 9 GB | AE closed: trash the folders, `mkdir -p` them again. Or AE > Settings > Media & Disk Cache > Empty |
| Adobe media cache | `~/Library/Application Support/Adobe/Common/Media Cache Files`, `Media Cache`, `Peak Files` | 2.6 GB | Never the whole `Common` folder: it holds LUTs and MOGRTs |
| Media Encoder audio previews | `~/Documents/Adobe/Adobe Media Encoder/Adobe Adobe Media Encoder Audio Previews` | 11 GB | Media Encoder closed |
| Premiere cache | `~/Library/Caches/com.adobe.PremierePro.<ver>` | 1 GB | Premiere closed |
| Premiere, Animate user folders of versions not installed | `~/Documents/Adobe/Premiere Pro/<ver>`, `~/Library/Application Support/Adobe/Animate <year>` | 1.7 GB | Check `/Applications` first |
| Blender settings of old versions | `~/Library/Application Support/Blender/<ver>` | 5.7 GB | Keep the installed version's folder (`defaults read /Applications/Blender.app/Contents/Info.plist CFBundleShortVersionString`) |
| Electron app caches | `Cache`, `Code Cache`, `GPUCache` inside Notion, Figma (`DesktopProfile/v<newest>`), Zalo, Slack | 3 GB | App quit. Never `Cookies`, `Local Storage`, `IndexedDB` |
| Old Figma profiles | `~/Library/Application Support/Figma/DesktopProfile/v<older>` | 0.3 GB | Keep the newest `v` |
| Capture One cache | `~/Library/Caches/com.captureone.captureone16` | 0.9 GB | Capture One quit |
| Opera data | `~/Library/Application Support/com.operasoftware.Opera` | 9 GB | Opera is unused (Ego Lite is his browser, core rule 12) |
| Installers of installed apps | `~/Downloads/*.dmg`, `*.zip`, BorisFX, Capture One | 8 GB | Check the app is in `/Applications`. Downloads only, never a job folder |
| `_DELETE` folders outside client jobs | `CODE/**/_DELETE`, `~/Desktop/Claude/**/_DELETE`, `~/Downloads/_DELETE`, `~/Desktop/Scheduled tasks_*/*/_DELETE`, `~/Movies/MOTION/_DELETE` | 13 GB | Contents only. Never a client job's `_DELETE` |
| Code build output | `CODE/Apps/*/source/build`, `src-tauri/target`, `.build` | 7 GB | Rebuilt by the next build |
| Old builds of his apps | `CODE/**/_CLAUDE/4_Builds/Old` | 8.5 GB (9 Dec 2026) | GitHub release first (SKILL rule 8), then Trash. An app running from there stays (stop it first if he wants it gone) |
| Old Claude temp | `/private/tmp/claude-<uid>/<project>/<session>` | 18 GB | Only folders with nothing changed in 1 day. Never this session's |
| Apps not installed any more | `~/Library/Application Support/<App>` (Spotify, dolphin_anty) | 1.2 GB | `ls /Applications` and `list_apps` first |
| Brain `_DELETE` bins (outside a running plan) | `~/Desktop/Claude/**/_DELETE/*` | 0.1 GB (14 Dec 2026) | `brain_scan.py` row SAFE: nothing live names it |
| Test payload of a finished plan | `llllloc_workflow/3_Plans/<plan>/work`, `lanes/*/work`, venvs | 11 GB real in one plan (14 Dec 2026) | Only when no session works there; the plan notes stay |
| Fonts (Removed), `.thumbnails` | `~/Library/Fonts (Removed)`, `~/.thumbnails` | 1 GB | |

## HIS CALL (ask first)
| What | Path | Size | Who uses it |
|---|---|---|---|
| Lesson source videos | `llllloc/4_Lessons/**/Videos/*/video.mp4` | 0.6 GB | The lesson card keeps frames and notes; the YouTube id is in the folder name |
| Handoff relay attachments | `llllloc_workflow/0_Handoffs/_To projects/*_files` | 0.2 GB | A relay to a job may still need them |
| His Desktop libraries: scanned, sizes shown, never offered as SAFE | `MY STUFF` (AE, SFX, Blender, PR assets, 90 GB real), `AT WORK`, `Library` (books, manga, Atlas), `MY TEMPLATE`, `Giay to dang ky tam tru` (papers), `Prompt decks` | | His own material: only he decides |
| Atlas_Rust test lanes and samples | `CODE/Apps/ATLAS-RS/_CLAUDE/lanes`, `_CLAUDE/8_Samples` | 17 + 13 GiB real (14 Dec 2026) | WAIT while `backfill.py` runs from `lanes/ai/tests` |
| Dated one-off Desktop folders | `~/Desktop/Skills to upload_*`, `~/Desktop/llllloc-MIGRATION-PACK_*` | 0.04 GB | Old skill-upload and migration rounds; skills ship by GitHub now |
| Finished jobs on the Desktop | `~/Desktop/PERSONAL PROJECT/*/*` | 355 GB | A MOVE to an archive drive, never a delete: `llllloc:task-files-organize`, on his word. He skipped it on 5 Nov 2026 |
| Unreal Engine | `/Users/Shared/Epic Games/UE_<ver>` | 43 GB | Unreal connector. Removed 5 Nov 2026 |
| SELECTS previews | `~/Library/Application Support/SELECTS/Previews` | 28 GB | SELECTS rebuilds them slowly. Removed 5 Nov 2026 |
| Krotos library | `/Library/Application Support/Krotos/Krotos Studio/Factory Assets`, `/Applications/Krotos` | 24 GB | Krotos Studio plugin. Removed 5 Nov 2026 |
| Ollama models | `~/.ollama/models` (`ollama list`) | 22 GB | KEEP `qwen3.6`: Cotabby Rewrite. Remove only with `ollama rm` |
| ComfyUI models | `~/ComfyUI-Shared/models` | 19 GB | His ComfyUI jobs |
| Claude Cowork VM | `~/Library/Application Support/Claude/vm_bundles/claudevm.bundle` | 15 GB | Comes back as a 10 GB download. Only with no VM process running |
| Docker | `/Applications/Docker.app`, `~/Library/Containers/com.docker.docker` | 8 GB | macOS blocks the Containers folder: he drags it |
| Filestage downloads | `~/Library/Application Support/filestagemedia/*.mp4` | 6 GB | Client videos of an app no longer installed |
| MacWhisper history | `~/Library/Application Support/MacWhisper/Database` | 3.5 GB | His transcripts |
| Plugin data | Aniom, MisterHorse, Blace Plugins, BorisFX, Red Giant | 30 GB | Only if the plugin is gone |

## KEEP (never offer)
- Everything inside a client project folder (TOP RULE 3): `OLD VERSIONS` renders, job media, final renders, a job's `_DELETE` folders (his edit may still use them, he empties them himself), unpacked zips. Report their sizes as info only.
- `~/.cache/whisper` (subtitle pipeline), Cotabby `LlamaRuntime` models, Comet (the comet-bridge connector uses it), Xcode (his app builds), Ego Lite data.
- `4_Builds/Old` items whose GitHub upload failed or that hold settings copies (DATA-KEPT): restore points. Phosphene was removed 14 Dec 2026.
- Cookies, Keychains, Mail, Messages, `~/Library/Containers` of apps in use, anything under `/System` or `/private/var/db`.
- `~/.claude` (Claude Code cleans it by `cleanupPeriodDays`), the brain folder.
- EffectCraft: `~/.local/bin/effectcraft-cli` and `~/Library/Caches/EffectCraft` (his pick 14 Dec 2026: "keep"; the AE bake-off said pilot it).
- `~/Desktop/Path_Finder_26_1_10_TNT.iso` (29 MB): never offer, never move (TOP RULE 7, his words 21 Nov 2026).
- Third-party plugins, presets and scripts left in an old Adobe app folder after its uninstall (`/Applications/Adobe After Effects 2026/Plug-ins`, `Presets`, `Scripts`: Deep Glow, Topaz, Newton, Video Copilot, 1.1 GB): never offer, never move (his words 22 Nov 2026: "keep all the plugins"). The 2027 app does not have them.

## ADOBE: old versions
1. Every installed version has a record: `ls "/Library/Application Support/Adobe/Uninstall/"` (`AEFT_25_6_6_32.app`, `AME_24_...`, `AUDT_...`, `KBRG_...`, `AMEBETA_...`).
2. Start one at a time: `open -n "/Library/Application Support/Adobe/Uninstall/<record>.app"`. A plain `open` while another one runs does nothing. Silent route first: wait until its `.app` is gone from the Uninstall folder, then start the next. `Exit Code: 0` in `/Library/Logs/Adobe/Installers/Install.log` proves it (22 Nov 2026: 7 records, no window, no click).
3. Only if a window or question appears: it shows in the Creative Cloud app. Grant it with `request_access` on bundle id `com.adobe.acc.AdobeCreativeCloud` (the name "Creative Cloud" fails; find ids with `list_apps`). A first record may show its own "Adobe Installer" window (`com.adobe.HDInstall`). On macOS 27 `request_access` often cannot find it (22 Nov 2026, 4 tries).
4. Pick **Remove** for the old version's preferences. The 2026 apps keep theirs.
5. Wait until the row says Waiting or Uninstalling, then start the next. Media Encoder 2024 asked for his Mac password once.
6. A version with no record (Photoshop 2024 and 2025, Premiere 2024, After Effects Beta on 5 Nov 2026) is an empty shell: trash it with `scripts/trash.sh` (Finder asks his password once for root-owned folders). A leftover `Plug-ins`, `Presets` or `Scripts` folder with third-party plugins stays (KEEP, 22 Nov 2026).
7. In the Creative Cloud side list, a hover does not show the three dots while keyboard focus sits on another row. Use Shift + Tab to move focus, then the arrow keys and Return in the menu. DockDoor Pro covers the lower menu items: use keys.

## MAXON: old Cinema 4D
The Maxon App 2025.4.2 should offer Products > three dots > Uninstall. With no licence it shows only "Discover More". Then use Maxon's manual route: trash `/Applications/Maxon Cinema 4D <old>` (Finder asks his password) and the matching `~/Library/Preferences/Maxon/Maxon Cinema 4D <old>_<id>` folders. Quit the Maxon App first. Keep the newest version.

## GOOGLE DRIVE
- A folder in `~/Library/CloudStorage` whose name ends with a date, like `GoogleDrive-<mail> (25-10-26 01:03)`, is a copy left after Drive disconnected. `fileproviderctl evaluate <path>` answers "No item". It cannot be made online only.
- Before trashing it, prove each file exists elsewhere with the same size (`find <job folder> -name <name> -size <bytes>c`). On 5 Nov 2026 all 40 a client clips were on the CREATIVE drive. Drive not mounted: his own words that he checked the backup are the proof, and the report says Claude did not check it (21 Nov 2026).
- A live Drive folder: tell him to right-click > Remove Download in Finder. Never clear the DriveFS cache by hand: unsent uploads are lost.

## TRAPS on his Mac
- Finder `delete (POSIX file p as alias)` follows a symlink and trashes the TARGET (5 Nov 2026: `~/.agents/skills/agent-reach`). trash.sh moves links itself.
- A file in a `_DELETE` folder can still be linked in a Premiere edit (5 Nov 2026: 14 the studio Showreel clips went offline).
- `ls ~/.Trash` is refused (privacy), but direct paths `~/.Trash/<name>` work: put_back.sh uses them.
- Finder's "every item of trash whose name is" takes about a minute per item on a full Trash.
- A scan line that greps a whole After Effects Prefs file prints 1 MB of text. scan.sh skips it.
- His screen has three monitors and the Dock is hidden. Computer use prefers full-screen control. Release it before he types a password.

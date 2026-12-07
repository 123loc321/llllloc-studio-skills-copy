---
name: project-workflow
description: "The task rules for a workflow ask in llllloc: a rule, a skill, the setup, this project. Where the workflow lives, how a rule changes, which skill does what, and SPLIT: when and how one big job runs as parallel side sessions. Loaded by /llllloc:router once per thread on a workflow ask, and by any session before it splits a job."
---

# llllloc:project-workflow (15 Oct 2026; folders FOLDERS v19, 16 Oct 2026)

The workflow is a project of its own: `~/Desktop/Claude/llllloc_workflow/`. What Claude reads to do a job lives beside it in `llllloc/`.

## 1. THE START OF A WORKFLOW ASK
1. Read the newest `HANDOFF_*.md` in `llllloc_workflow/0_Handoffs/`. Then only what the ask needs.
2. Load the skill that owns the ask: a check-up or a rule across files is `llllloc:task-workflow-best-practices`, the big upgrade is `llllloc:task-workflow-update`, a skill is `llllloc:task-skill-creator`. `llllloc:task-research` always comes along: a fact about Claude is looked up, never remembered. Its cache is `llllloc_workflow/2_Research cache/`.

## 2. WHERE THINGS LIVE
| What | Where |
|---|---|
| GitHub, skills only (6 Nov 2026, his words) | repo `123loc321/llllloc`, branch `main`, holds only the plugin: `llllloc/2_Skills/`, `llllloc/0_Core rule/`, `.claude-plugin/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`, `README.md` (`.gitignore` lists them). Plus his theme plugin `llllloc-theme`, `llllloc/1_Connectors/5_Claude add-ons/llllloc Theme/`: a theme change is pushed like a skill change, and the friends' copy leaves it out (23 Nov 2026, his words). A session pulls at start (hook). A skill change pushes the moment it is written (`llllloc:task-skill-creator` DELIVER). Everything else stays on the Mac |
| The core rule | `llllloc/0_Core rule/Core Rule.md`, copied into `AGENTS.md` by `brain_check.py`; `CLAUDE.md` loads `AGENTS.md` every session |
| Every skill | the `llllloc` plugin, synced by claude.ai from GitHub as `llllloc:<name>`. Master in `llllloc/2_Skills/<group>/<skill>/` with its `Old/` versions, listed in `.claude-plugin/marketplace.json` |
| Memory | `llllloc/9_Memory/` (`autoMemoryDirectory` in the brain's `.claude/settings.local.json`, written per Mac by `setup_mac.py`), `MEMORY.md` is the index |
| Hooks (6 Nov 2026) | inside the `llllloc` plugin entry in `.claude-plugin/marketplace.json`, scripts in `llllloc/0_Core rule/hooks/`. Never also in a settings file, or they fire twice |
| Books, videos, frames, installers, Old versions | the Mac folder only, backed up by the Drive copy. The media repo `123loc321/llllloc-media` is no longer used (6 Nov 2026) |
| Backup, new Mac, rebuild (6 Nov 2026) | Google Drive `*llllloc_System_Full backup` (map row "Brain Drive backups"), one-way copy by `llllloc/8_Scheduled tasks/Drive backup/drive_backup.sh`, once a week by the scheduled task `llllloc-weekly-drive-backup` (Mondays about 12:20), never at `end` (6 Nov 2026, his words). Each backup writes `BACKUP-STAMP.json` (beside the backup script, 7 Nov 2026) first (`brain_stamp.py`: which copy is newer, never overwrite a newer Mac copy). New Mac or account (7 Nov 2026): AGENTS.md "First session" runs `SETUP.md`; a pasted Drive link runs that folder's `START HERE.md`. The shareable copy `*llllloc_System_Template` (no memory, maps, client names, accounts, books or videos; skills load from the folder): `template_build.py` beside the backup script, first run `--dry-run` |
| Friends' copy (7 Nov 2026) | PUBLIC repo `123loc321/llllloc-skills` (marketplace `llllloc-skills`): a cleaned copy of the plugin, pushed every Monday by `llllloc/8_Scheduled tasks/Drive backup/shared_repo_push.py`. Never add that marketplace on his own Macs: every skill would show twice. A friend makes the copy their own with `SETUP.md` PART B and `llllloc/0_Core rule/friend kit/`, then sees his changes each Tuesday |
| The brain check | `llllloc/0_Core rule/brain_check.py`, run at every `end` |
| The maps | `llllloc/3_Project maps/` |
| Connectors: every MCP, plugin, extension, browser tool and online connector (7 Nov 2026, his words) | `llllloc/1_Connectors/<group>/<Connector>/`: groups `1_Apps`, `2_Browsers and web`, `3_Online services`, `4_My own apps`, `5_Claude add-ons`. Each folder: a `README.md` card (what, where set, version, skill, new Mac) and the newest installer, older in `Old/`. A new connector gets its folder and card the same turn |
| Templates | `llllloc/7_Templates/`: PROJECT-TEMPLATE, PROJECT-TEMPLATE_CODE, client-storyboard-deck, `deck-shell/deck-shell.md`, render-preview, MASTER PROJECT FOLDER (copy of his master, `llllloc:task-create-new-project-folder`) |
| Timed tasks | `llllloc/8_Scheduled tasks/Outside updates/` |
| Lessons about models and programs | `llllloc/4_Lessons/Prompts/`, `llllloc/4_Lessons/Programs/` (a theme or mod job reads the matching file in `Programs/Claude Code/`) |
| Lessons about the workflow | `llllloc_workflow/1_Lessons/Lessons_Workflow.md` |
| Universal research | `llllloc/5_Research cache/` |
| Research about Claude itself | `llllloc_workflow/2_Research cache/` |
| Handoffs, plans, versions, old reports, backups, trash | `llllloc_workflow/0_Handoffs/` (newest 3, older in `Old/`), `3_Plans/`, `4_Versions/` (`Core rule/Core Rule_V<nn>_<date>.md`, the one home of old core rule versions, 7 Nov 2026), `5_Old reports/`, `6_Backups/`, `_DELETE/` |
| His exact words | `llllloc_workflow/1_Lessons/Your words.md` |
| Workflow suggestions waiting for his tick (18 Nov 2026) | `llllloc_workflow/1_Lessons/Suggestion queue/`, review page in llllloc note `0_Claude/Workflow update/Review`; owner `llllloc:task-learn` THE QUEUE |

THE BRAIN'S HOUSE RULE (7 Nov 2026, his words: "organize like i have ocd, everything file must be in its place inside a folder"). Numbered folders `N_Name`, one number each. A folder holds on top only its index or map files; every other file sits in a named subfolder. History folders (`3_Plans`, `5_Old reports`, `6_Backups`) hold one dated folder per event, `YYYY-MM-DD_What`. Old copies go in `Old/`, unwanted files in `_DELETE/<YYYY-MM-DD>_<what>/`, never loose. History files keep their old paths. Check before a reply that wrote in the brain: `ls` the folder, no loose file.

## 3. UPDATING A RULE
- LEAN FIRST (29 Nov 2026, his words): every new rule, from any source, goes through `llllloc:task-learn` THE LEAN TEST before it has a home. Not for every job: a lesson or experience file, not a skill.
- A rule lives in one file, the one that owns its subject. Every other file points to it. A rule about a program lives in that program's skill, prompts in `llllloc:task-prompt`, design in `llllloc:task-design`, motion in `llllloc:task-motion`, skills in `llllloc:task-skill-creator`, the task rules in the project skills, the always-on rules in the core.
- Name the target, show the new text, wait for his yes, then change it. EXCEPTION: `update overall rule` IS the yes. Target unclear: ask which. Never guess.
- A new core rule is paid for by a cut. The core stays under 3,500 characters and 20 rules. Everything else goes into a project skill.
- A core change ships through its channel in `llllloc:task-workflow-best-practices` THE PARTS, and reaches new sessions only. After it, start a new session.
- A plan is only a plan until he says `go`. Nothing on the Mac or in a skill changes before that word.
- Every skill change goes through `llllloc:task-skill-creator` DELIVER: Mac master and `Old/` written, then committed and pushed, so the `llllloc` plugin syncs it to every account (6 Nov 2026). The session that pushed it still holds the old loaded copy: before it next uses that skill, it reads the Mac master file (14 Nov 2026: a rule pushed at 15:22 never reached the same session at 15:41, which then sat 9 min in a wait).
- SAFETY SCAN BEFORE AN OUTSIDE INSTALL (18 Nov 2026, his words: they can be harmful without me knowing). Before a skill, plugin or MCP from someone else's source is installed or auto-copied for the first time, run `skillspector scan <repo link or folder> --no-llm --format markdown --output <scratch>/<name>_scan.md` and read every HIGH finding against the code. Never its AI mode: through `claude_cli` it opened 434 Claude sessions and used 98% of a 5-hour window (Reddit r/ClaudeAI 1x0lkt0). The score is no verdict: the harmless Skills Janitor scored 100/100 CRITICAL. No real risk found: install it and name it in the reply (core rule 1, 6 Dec 2026). A real risk found: tell him in plain words what it would do, and install only on his yes. His own skills, skills already installed and daily updates of an approved source are not scanned. Card: `llllloc/1_Connectors/5_Claude add-ons/SkillSpector/`. A Claude Code mod (a plugin with prompt or screen hooks, 18 Nov 2026): auto mode blocks Claude from installing it, so after the scan and his yes hand him the two Terminal lines `claude plugin marketplace add <owner/repo>` and `claude plugin install <name>@<marketplace>`; never try the install first.
- OUTSIDE SKILLS KEEP THEIR OWN NAMES (3 Dec 2026, his words: "no need to add the llllloc name before it, so i can know which skill is created by me"). A skill from someone else he wants to use is a plugin of its own in `llllloc/2_Skills/Outside plugins/<plugin>/`, listed in `.claude-plugin/marketplace.json` beside `llllloc` and synced from GitHub to every Mac: its skill folders copied 1 to 1, our small plugin.json with no version, never inside the llllloc plugin, never its upstream hooks. Steps in that folder's README. The SAFETY SCAN below still runs first; the daily copy holds any update that brings new runnable files. It gets a router row: it loads with the llllloc skill of that row, never instead.
- An outside skill, a skill built from one, an MCP or a tool joins the workflow: the same turn, without asking, it gets its row in `Outside sources.md` and its line in `check_outside_updates.py` (`PLUGIN_SOURCES` for an outside plugin) (`llllloc/8_Scheduled tasks/Outside updates/`), so the daily outside check watches it (18 Oct 2026, his words). An app he runs as his own build of GitHub code goes on the weekly app check instead: `llllloc:project-code` section 8 (26 Oct 2026).

## 4. SPLIT: SIDE SESSIONS (18 Oct 2026, Code tab 29 Oct 2026)
Each side session is a full session with its own memory of the chat, and it uses his plan limit like one. Split only when the parts truly run alone.
Suggest it first (1 Nov 2026, his words: "please be smart and suggest me to divide the task into multiple nested sessions like this, if i say yes then do it"). A huge job, like seven videos of one film, gets a one-line suggestion before work starts: how many sessions, and what each owns. Start them only on his yes.
1. Split only parts that share no file and do not wait on each other's choices. Example: the open, frame 2 and end videos of one film. Keep in one session: one design under feedback, one render chain, work on the same file.
2. Lock the shared choices first, in one file: the `DesignSystem_<Name>_V<N>.md`, the job's STATE, the spec. Then split.
3. Start with 2 or 3 side sessions. More only after the first ones came back right.
4. One owner per file. On his Mac, one `.aep`, `.prproj` or Figma page has one owner at a time. The others work in their own copy, comp or section. The lead merges. File rules per job: `llllloc:project-creatives` section 4, `llllloc:project-code` rule 5.
5. Read `llllloc_workflow/1_Lessons/Side sessions.md` first. Each brief holds the goal, the locked choices, the files it owns, the test for done, and where the result goes. History does not carry over.
6. A correction he gives one session goes the same turn to project memory and to every sibling session (`SendMessage` to its `local_` id, tested 13 Nov 2026). Why: in a client two lanes got the same correction (Lessons, 28 Sep 2026).
7. The last step: the lead checks the merged result with a tool (a render, a validator, a measurement). The judge skill `llllloc:task-judge` runs only on his word (18 Oct 2026).
8. The session that holds the job starts the side sessions with `mcp__ccd_session__start_session` (tested 29 Oct 2026) and stays the lead. A side session never starts its own: it sends the lead the plan (parts, owners, briefs).
9. Inside one session, read-only research, a crew of fields and a judge are helpers (the Agent tool), not side sessions. A side session is for a part he will look at and talk about.
10. A method every part shares: one session builds it, he approves it at real speed, then the lead sends it to the others. Spreading numbers he had not seen cost two extra rounds (1 Nov 2026).
11. A session's idea that breaks a locked rule stays in that session until he decides.
12. Before sending work that needs an app, the lead checks the app answers and has this job's own file open. One closed app, popup or wrong open file stops every session (11 Nov 2026: video 2's .aep was open, with the same comp names, when six a client lanes started).

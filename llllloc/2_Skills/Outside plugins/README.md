# Outside plugins: other people's skills, with their own names

His words, 3 Dec 2026: "install as how they are, no need to add the llllloc name before it, so i can know which skill is created by me, and which is not". Every folder here is one plugin of the `llllloc-studio-skills` marketplace (`.claude-plugin/marketplace.json` at the brain root), synced from GitHub to every Mac. A skill here is called `<plugin>:<skill>`, never `llllloc:`.

| Plugin | Skills | Source |
|---|---|---|
| impeccable | `impeccable:impeccable` | pbakaus/impeccable (Apache-2.0) |
| ponytail | `ponytail:ponytail`, `-review`, `-audit`, `-help`, `-debt`, `-gain`, `-task-to-pr` (15 Dec 2026, his yes) | DietrichGebert/ponytail (MIT) |
| agent-skills | 26, e.g. `agent-skills:using-agent-skills` (+ `references/`) | addyosmani/agent-skills (MIT) |
| stageshow | `stageshow:stageshow` | benjitaylor/skills (MIT) |
| screenwriting | 27, e.g. `screenwriting:sw-workflow` | jtydhr88/screenwriting-skills (MIT) |
| visual-skills | `visual-skills:image`, `visual-skills:video` | smixs/visual-skills (CC-BY-4.0, credit Serge Shima) |
| cinematic-director | `cinematic-director:cinematic-director` | wuwangzhang1216/DirectorSKILL (MIT) |
| screenplay-review-panel | `screenplay-review-panel:screenplay-review-panel` | zahedsaifi94/screenplay-review-panel (MIT) |
| i-have-adhd | `i-have-adhd:i-have-adhd` (he types /i-have-adhd; stays on until "stop adhd mode") | ayghri/i-have-adhd (MIT) |

**What is copied:** only the skill folders (and agent-skills' `references/`), 1 to 1, every day by `llllloc/8_Scheduled tasks/Outside updates/check_outside_updates.py` (`PLUGIN_SOURCES`). Each plugin's settings (skills path, licence, homepage) live in its entry in `.claude-plugin/marketplace.json` with `"strict": false`, with no version, so every push reaches the cache. Never put a `.claude-plugin/plugin.json` in these folders: claude.ai then skips the whole llllloc plugin (17 Dec 2026). Upstream hooks, agents, commands and settings are left out. An update that brings new runnable files is held for a scan and his yes. Old copies go to `_DELETE/`.

**Add one:**
1. SkillSpector scan (`llllloc:project-workflow` 3), read every HIGH.
2. Copy its skill folders into `<plugin>/skills/`, add its entry to `.claude-plugin/marketplace.json` like the others (`"strict": false`, `"skills": "./skills/"`, licence, homepage), never a plugin.json in the folder.
3. Add it to `.claude-plugin/marketplace.json` and to `PLUGIN_SOURCES`, add its row in `Outside sources.md` and a router row.
4. Commit and push, then `claude plugin install <plugin>@llllloc-studio-skills --scope user`. The `claude` program: `~/Library/Application Support/Claude/claude-code/<version>/<id>/claude.app/Contents/MacOS/claude`.

**New Mac:** `setup_mac.py` turns on every plugin listed here.

# Stageshow workspace on his Mac (23 Nov 2026)

His words: "install this somewhere on my mac so everyjob can pull from it". Used by `llllloc:task-design` RULE 15 and `llllloc:task-motion` STAGESHOW IS THE BASE.

- Folder: `~/Library/Application Support/llllloc-stageshow/stageshow/`, a copy of `stageshow:stageshow` with its Node packages installed (React, Vite, playwright-core). Installed and tested 23 Nov 2026: the `hero-demo` gold filmed clean.
- Before each use: `sh ~/Library/Application\ Support/llllloc-stageshow/sync.sh`. It copies the newest skill files from the brain (`llllloc/2_Skills/Outside plugins/stageshow/skills/stageshow/`), keeps `node_modules`, and runs `npm ci` only when `package-lock.json` changed. Never deletes.
- Preview a gold: from the workspace, `node node_modules/vite/bin/vite.js playground --config playground/vite.config.ts --port <free port> --strictPort` in the background, then `node scripts/film.mjs "http://127.0.0.1:<port>/?capture=<gold>" --select '#example' --still --out <job folder>/<gold>.png`. Add `--gate` for a loop. Stop the server when done. `npm run dev` needs the optional `portless` package: use the direct Vite line instead.
- Filming uses his installed Google Chrome, headless. It never opens a page for him to see (core rule 12 still sends his own pages to Ego Lite).
- A job copies the example it starts from into its own folder (code jobs: next to its source). Nothing job-specific is written in the workspace.
- npm 11 skips package install scripts (esbuild, fsevents): filming worked without them. If Vite fails to start, report it, never approve scripts without his yes.

## Moved from SKILL.md RULE 15 word for word (9 Dec 2026, size cap)

3. Filming a gold: the shared workspace, `references/stageshow-workspace.md`.
4. Code (UI, website, app, product demo): the full workflow, its kit, then film and pass `--gate`. Figma, a deck, a poster: rebuild the filmed gold in that program.

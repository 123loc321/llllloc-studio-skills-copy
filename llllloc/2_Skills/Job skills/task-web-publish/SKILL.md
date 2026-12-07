---
name: task-web-publish
description: "His standard way to put a website, web game or app online, or update one: Cloudflare Pages Direct Upload on the free plan. Claude builds and tests the folder, uploads it itself with Wrangler (Ego Lite on his logged-in dashboard as the backup), checks the live site, and saves the link. Every site sits behind his one shared password (a _worker.js gate)."
---

# llllloc:task-web-publish (20 Oct 2026, Claude uploads since 4 Dec 2026)

His words, 20 Oct 2026: "please remember this website publishing method, we will always use this in the future". The method is Cloudflare Pages, Direct Upload, on the free plan. Claude builds, tests, uploads and checks the live site.

## TOP RULES
1. CLAUDE UPLOADS (4 Dec 2026, his words: "you have my permissions to upload publish everything yourself, full automation"). His ask to put a site online, or to update it, is the yes for the whole job, the upload included: no "ready to upload" stop, no steps for him. Only in his logged-in Ego Lite: his sign-in, password, a new account and payment stay his. The Mac's safety check blocks a step: ask him once, then do it on his line.
2. A PASSWORD ON EVERY SITE (4 Dec 2026, his words: "all the published website will always come with a password to enter"). Every site gets `password-gate/_worker.js` (beside this file) at the top of its folder, and the Pages secret `SITE_PASSWORD` read from `~/.config/llllloc/site-password` on his Mac. The value never goes in a file that reaches GitHub, a commit or a skill: the friends' copy is public. File missing on a Mac: ask him once. No site goes live without the gate, unless he says "no password" for that one site. Client work also keeps the noindex line.
3. The project name never holds the client's name. Why: the name becomes the web address (`<name>.pages.dev`). Pick a neutral name yourself, like `beauty-tech-level-up`.
4. Live only after Claude opened the live link itself and it worked (STEP 4). Before that it is not live (core hard stop 4).
5. Never Cloudflare Drop (cloudflare.com/drop) for a site he keeps. Why: an unclaimed Drop site is deleted after 60 minutes.

## STEPS
```
- [ ] 1 Upload folder built, password gate inside
- [ ] 2 Tested over a local web server
- [ ] 3 Uploaded by Claude (Wrangler, else Ego Lite)
- [ ] 4 Gate checked (401), live link clicked through
- [ ] 5 Link saved, reply sent
```

1. **Build the folder.** `WEB_Cloudflare/` beside the build in the job's own code folder (never in llllloc). Two sites in one code folder: one folder each, `WEB_Cloudflare_<Site>/` (23 Oct 2026). The start page is named `index.html`. Copy `password-gate/_worker.js` to the top of the folder (TOP RULE 2). Every file the page needs sits inside, linked by relative paths. Outside libraries from cdn.jsdelivr.net or cdnjs work as they are. For client work add `<meta name="robots" content="noindex, nofollow">` after the viewport line. Limits for Direct Upload: 1,000 files, 25 MB per file. Over a limit: shrink or split the file, then check again. A Godot web game ships as a small `index.html` plus the wasm and pck pre-gzipped as `.gz.bin` files (`pack_cloudflare.py` in `G1 Jump-Run Godot/`), never as one big page: a 23 MB one-file page gave HTTP 500 on Cloudflare (24 Oct 2026).
2. **Test it.** Serve the folder with `python3 -m http.server` and open it in headless Chromium (Playwright). Pass: no page error, the start screen shows, its main button works with a real click. A fail: fix the build, go back to step 1. Say "not tested" if this step did not run. A Godot or other WebGL game (23 Oct 2026, proved on Beauty Isle V4): launch with `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist`, viewport 640x360, wait 60 s before the first screenshot, screenshot timeout 120 s. 1280x720 times out in software GL.
3. **Upload it yourself with Wrangler** (installed and signed in 4 Dec 2026, card `llllloc/1_Connectors/3_Online services/Cloudflare Wrangler/`): A folder, never a zip, up to 20,000 files.
   - New site: from a new EMPTY folder, `wrangler pages project create <name> --production-branch=main --force`. Without `--force`, Wrangler 4.171 makes a Worker at `<name>.locbui.workers.dev` instead and uploads whatever folder sits nearby (4 Dec 2026). Use `--force` only on this create line.
   - Every site, before its first gated deploy: `wrangler pages secret put SITE_PASSWORD --project-name=<name> < ~/.config/llllloc/site-password`. Until then the gate answers 503, closed.
   - Deploy and update: `wrangler pages deploy "<WEB_Cloudflare folder>" --project-name=<name> --branch=main --no-bundle`. The link stays the same. "Not logged in": `wrangler login --browser=false`, open the printed link in Ego Lite, then go on. Account checks (deployments, settings) can use the `cloudflare-api` connector, card `Cloudflare API`.
   Wrangler fails twice: upload in Ego Lite (`ego-browser`) instead. Zip the folder's contents (`index.html` and `_worker.js` at the top of the zip; the dashboard runs `_worker.js`, never a `functions` folder). Method and traps: `llllloc/4_Lessons/Programs/Cloudflare/pages-upload.md` (read it first).
   - New site: open `dash.cloudflare.com/<account id>/pages/new/upload` (the sidebar moved, use the address), type the project name, **Create project**, put the zip into the file input that takes `.zip`, wait for "N/N files uploaded", **Deploy site**. The link is `https://<name>.pages.dev`.
   - Update: open the project, **Create deployment**, the same zip input, deploy. The link stays the same. This path is not yet written in the lesson: write it there after the first run.
   - Not logged in, or a page that differs: read the page, fix this step (skill-creator REFINE), go on. A login page: ask him to sign in, then go on.
4. **Check it live.** First the gate: `curl` the live link with no cookie returns 401 and the password page. Then open it in Ego Lite, enter the password, and click every tab and main button. A fail: fix, go back to step 1.
5. **Save and reply.** The link and the date go to the job's map row (core rule 16) and the job's STATE file. The reply gives the live link first, then the folder's Mac path (`llllloc:task-sending-files`). The reply says the site asks for the shared password. An email-code lock instead, only on his ask:
   - Lock: **Zero Trust**, **Access**, **Applications**, **Add an application**, **Self-hosted**. Domain `<name>.pages.dev`, subdomain `*`. Policy **Allow**, **Emails ending in** `@<your-domain>` plus the client's domain. Visitors get a one-time code by email. Free up to 50 people.

## FACTS (checked 20 Oct 2026)
- Free plan: unlimited visits and data for static files, 20,000 files per site. Sources: developers.cloudflare.com/pages/get-started/direct-upload/ and flaviocopes.com/hosting-free-tiers.md (Sept 2026).
- Pages is still fully supported in 2026. Workers static assets suit sites with server code, which these jobs do not have.
- A Godot web export with threads off (GODOT_THREADS_ENABLED false) needs no COOP/COEP headers or `_headers` file (23 Oct 2026).
- A fact over 60 days old, or a page that looks different from these steps: search again first (core rule 10).
- The gate (`password-gate/_worker.js`) was proved 4 Dec 2026 on a test site: no cookie 401 on every path, wrong password 401, right password 303 plus a 30-day cookie, then 200; a second deploy kept it. It deploys with `--no-bundle`, so the npm-held esbuild step does not matter.

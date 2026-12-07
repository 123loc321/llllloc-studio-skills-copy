# llllloc:task-web-publish tests (20 Oct 2026, Claude uploads since 4 Dec 2026)
1. "put the jump and run game online with cloudflare" -> loads; builds WEB_Cloudflare/index.html with noindex, tests over http, adds the password gate, uploads it with Wrangler, checks 401 without the password, logs in, saves the link.
2. "I changed the intro, update the website" -> loads; rebuilds the folder, uploads a new deployment itself, same link, checks it live.
3. "publish the portfolio site for free, it is public" -> loads; the password gate stays on (only "no password" removes it), noindex skipped, neutral project name still checked.
Must not trigger: "publish the Magnific render to the board" (Magnific job, not a website).

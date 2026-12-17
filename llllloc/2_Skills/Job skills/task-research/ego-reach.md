# Ego Lite research scripts (tested 27 Oct 2026, ego lite 0.6.1.13, ego-browser guide v2.1.0)

Run on his Mac: `export PATH="$HOME/.local/bin:$PATH"`, then `ego-browser nodejs <<'EOF' ... EOF`. Each run is a new process: the Space and its page labels persist, variables do not. Resume a Space with `await useTaskSpace(<id>)`, make a new one with `createTaskSpace(<name>)` (helper 0.6.5+, the old `taskSpace` is deprecated). Absolute paths only.

## Contents
0. Which route per site
1. Open a Space
2. Search YouTube, Reddit, X, Instagram
3. Read a whole Reddit post
4. A blocked page
5. Perplexity Deep Research
6. Close

## 0. Which route per site (moved from SKILL.md REACH, 14 Nov 2026)
Tested 27 Oct 2026: YouTube, Reddit, X, Instagram search and read; Perplexity Deep Research. It replaced the Opera connector, OpenCLI and Agent-Reach.

| Need | How |
|---|---|
| Web search, a normal page | the search tool, Exa `web_search_exa` and `web_fetch_exa` (free credit only) |
| A page that comes back empty or blocked | Ego: `goto`, then `evaluate` the main text |
| YouTube | Ego: `youtube.com/results?search_query=<words>`, frames at any time. Words: `yt-dlp` subtitles (Ego cannot fetch captions) |
| Reddit | Ego: `old.reddit.com/r/<sub>/search?q=<words>&restrict_sr=on&sort=top&t=year`. All of Reddit: `old.reddit.com/search?q="<words>"&sort=relevance&t=month`, never `sort=top` there (memes, tested 11 Dec 2026). A whole post: the old.reddit thread page (section 3). The `.json` routes return 403 (tested 14 Nov 2026) |
| Reddit with no Ego (a helper, a cloud session, Ego closed) | Arctic Shift archive, free, no key: `curl -s "https://arctic-shift.photon-reddit.com/api/posts/search?subreddit=<sub>&title=<word>&limit=25"`, a thread `.../api/comments/tree?link_id=<post id>&limit=9999`. About 2.5 s a call, 48 of 53 comments. Scores freeze when it captures a post, so never rank new posts by its score. Comments land 1 to 7 hours late, calls time out under load ("slow down"), and it may break before Reddit ends its public API in March 2027 (11 Dec 2026). Exa cannot open Reddit (tested). Reddit's own API and reddit-mcp-buddy need a Reddit-approved app, and Reddit closed new requests on 31 Oct 2026 (Reddit r/redditdev 1wubcvf): not tested |
| X | Ego: `x.com/search?q=<words>&f=top`, posts are `[data-testid="tweetText"]` |
| Instagram | Ego: `instagram.com/explore/tags/<tag>/`. A post's video: `yt-dlp`; for a project file, `llllloc:task-files-organize` download rule |
| Cosmos save marked carousel | curl gives slide 1 only: open the save in Ego and read every slide before a verdict (23 Nov 2026) |
| A Cosmos board | pictures load as you scroll: 700 px steps to the bottom, collect after each, keep only items above the "Ideas for" heading (23 Nov 2026) |
| Picture links (Instagram, Cosmos) | long and signed: write them to a scratch file, print only the count (18 Nov 2026) |
| A GitHub repo | `git clone --depth 1`, or `api.github.com/repos/<owner>/<repo>` |
| RSS, any feed | the page fetch tool, or `curl -s` on the Mac |

## 1. Open a Space
```js
const task = await createTaskSpace("<question in a few words>"); console.log("space", task.spaceId);
const page = task.page("p1");
```

## 2. Search
```js
await page.goto("https://www.youtube.com/results?search_query=<words>"); await page.waitForTimeout(3000);
const yt = await page.evaluate(() => [...document.querySelectorAll("a#video-title")].slice(0,10).map(a=>({t:a.title, u:a.href})));
await page.goto("https://old.reddit.com/r/<sub>/search?q=<words>&restrict_sr=on&sort=top&t=year"); await page.waitForTimeout(3000);
const rd = await page.evaluate(() => [...document.querySelectorAll("a.search-title")].slice(0,10).map(a=>({t:a.innerText, u:a.href})));
await page.goto("https://x.com/search?q=<words>&f=top"); await page.waitForTimeout(5000);
const x = await page.evaluate(() => [...document.querySelectorAll('article [data-testid="tweetText"]')].slice(0,10).map(t=>t.innerText));
await page.goto("https://www.instagram.com/explore/tags/<tag>/"); await page.waitForTimeout(4000);
const ig = await page.evaluate(() => [...new Set([...document.querySelectorAll('a[href*="/p/"],a[href*="/reel/"]')].map(a=>a.href))].slice(0,12));
```
Reddit search rows (tested 14 Nov 2026): `div.search-result-link`, title and link `a.search-title`, score `.search-score`, comments `a.search-comments`, date `time[datetime]`. The `search.json` route returns 403 (Reddit blocked logged-out JSON in 2026).
YouTube results page empty once: do not retry the page. Use `yt-dlp --flat-playlist --print "%(id)s %(title)s" "ytsearch10:<words>"` (14 Nov 2026: the page came back empty twice).
YouTube words: `yt-dlp --skip-download --write-subs --write-auto-subs --sub-langs en --sub-format vtt -o "<scratch>/%(id)s.%(ext)s" "<link>"`. A frame: `page.evaluate(t => { const v=document.querySelector("video"); v.pause(); v.currentTime=t; }, <seconds>)`, wait 2 s, `page.screenshot({ path })`.

## 3. A whole Reddit post (14 Nov 2026)
`await page.goto("<old.reddit thread link>?limit=500&sort=top")`, wait 2 s, then `evaluate`: the post is `#siteTable .thing` (`data-author`, `data-score`, `.usertext-body`), the comments are `.commentarea .thing.comment`. The `.json` route returns 403 (tested 14 Nov 2026). Cap: 12 threads per turn (SKILL.md REACH rule 5).

## 4. A blocked page
`await page.goto(url); await page.waitForTimeout(3000); const text = await page.evaluate(() => document.querySelector("main, article")?.innerText || document.body.innerText);`

## 5. Perplexity Deep Research
0. The ego-browser page API is not Playwright (9 Nov 2026: `page.locator` crashed a run). Use `page.click("<css>" or "loc=role:button[name='...']", { label })`, `page.mouse.click(x, y, { label })`, `page.keyboard.insertText()`; read boxes with `page.evaluate`.
1. (tested twice 14 Nov 2026) `goto("https://www.perplexity.ai/")`, wait 4 s. `page.click('loc=css:button[aria-label="Add files, plugins, and more"]', { label })`, wait 1.5 s. In `evaluate`, read the box of `[...document.querySelectorAll('[role="option"]')].find(e => /^Deep Research/.test(e.innerText.trim()))`, then `page.mouse.click(x, y)`. Check `main` text shows "Deep Research" before sending. Did not work: typing `/` (5 Nov), a `.click()` from `evaluate` (6 Nov). A run that finishes under 2 minutes was not Deep Research: say so in the PERPLEXITY line.
2. Click the question box with a real `page.mouse.click` on its box. `loc=role:textbox` alone is invalid: a role locator needs a name, `loc=role:textbox[name="..."]` (14 Nov 2026). Then `page.keyboard.insertText("<question>")`, `page.keyboard.press("Enter")`, wait for the URL to change, print it: it resumes the run.
3. Wait and download in ONE background run (14 Nov 2026, his words: download the report the moment it is done, then study it). Right after step 2, start steps 3 to 5 as one heredoc script with the Bash tool's background run, so you are told when it ends. Never poll in manual rounds, never read `main` text to study the report. In the script: resume the Space and the URL. Every 15 s check for the done sign: a "Download", "Session options" or "Artifact options" button or the "Deep research report" card shows, and no Stop button. The moment it shows, run steps 4 and 5 in the same script and print the saved path. Cap 15 min: then save what is there and print why. When it ends, Read the `.md` file.
4. Open the report: the card "Deep research report". A normal click is blocked by a cover button: find the text node, `scrollIntoView`, read its box, `page.mouse.click(x, y)`.
   31 Oct 2026: a run can finish as a plain answer page with no card and no Download. Then save `main` text plus its links, and say so.
5. Download (14 Nov 2026): the button `aria-label="Artifact options"`: `scrollIntoView`, read its box, `page.mouse.click(x, y)`, then the `[role="menuitem"]` "Download as Markdown". Arm the wait first: `const dl = page.waitForEvent("download", { timeout: 30000 })`, click, `const d = await dl; await d.saveAs("<absolute path>.md")`. Older pages: the button "Download" or "Session options" > "Export as Markdown", same wait. A wait loop with `ego-browser nodejs -e` lost its quotes and printed nothing: poll with the heredoc form.

## 6. Close
`await task.finish({ keep: [] })` once, last. A run that stopped on an error: resume the same Space, never open a new one.

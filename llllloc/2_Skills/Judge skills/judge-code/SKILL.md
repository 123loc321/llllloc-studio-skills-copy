---
name: judge-code
description: "The code judge of llllloc: checks an app, website, web game, plugin, panel, Mac app in Rust or a script he will run, the way a senior engineer and a release manager would. Measured checks run the project's own proof (tests, build, lint, the panel release gate, the app gate), scan for keys and passwords, and check installers, the connector and the live password gate. Then his checklist, an open look part by part with independent reviewers, and an eye pass that runs the thing. Loads with llllloc:judge, which holds the loop and the report. Use when /llllloc:router loads it on a code, app, website, plugin, panel or script job, before he sees the result."
---

# llllloc:judge-code (14 Dec 2026)

Loads with `llllloc:judge` (the loop, the order, the report). Runs inside the fresh judge helper. Inputs: the project, installer, app, connector or live link, his ask, his last approved build.

## 1. MEASURED
```
python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Judge skills/judge-code/tools/code_check.py" check <folder | installer | .app | connector | live link> [--ref <last approved app or connector>] [--spec K=V ...] --json <work folder>/Judge/R<n>_code.json
```
- Proof: CD-01 a proof exists (none: UNKNOWN, the eye pass must run it). CD-02 tests (npm test, cargo test in a temp build folder, pytest). CD-03 build (`build=1`, it writes). CD-04 lint (`lint=1` adds clippy). CD-05 every file parses (JS, inline scripts, Python, JSON, plist, shell). CD-06 the panel release gate `check-build.js` on this one installer. CD-07 the app's `gate.sh` (`instance=<name> --final`).
- Safety: CD-10 keys, tokens and the shared site password (place only, never the value). CD-11 gitleaks. CD-12 invisible or control bytes in code.
- Shipping: the newest installer zip is unpacked and checked inside. CD-13 every `.command` is mode 755, the zip has one root folder named like it. CD-30 the Cloudflare upload folder (index, `_worker.js` gate, 25 MB per file, 20,000 files, `client=1` noindex). CD-40 the connector binary: each answer one JSON line (MCP stdio rule), tools listed, median 10 ms or less (a real call into the app is CK-10). CD-43 no connector tool lost against `--ref`. CD-41 the app's signature.
- Live link: CD-20 answers 401 with the password page. CD-21 every path answers 401. Open on purpose, on his word: `gate=no`. Email-code lock: `gate=access`.
- `readonly=1` on his past work writes nothing into his folders. The judge never installs packages.

## 2. OPEN LOOK (code)
No list. Cut the work into its own parts: each changed file and function (the diff against his last approved build), each screen and state, each connector command, each setting. For each part, say what changed and what stands out: a path no test reaches, an error caught nowhere, a number typed not read, a part heavier than before, a setting that does nothing, a function the old build had and this one lost.

Then run independent reviewers on the diff, the shape of the official code-review plugin: three read-only helpers in one tool block, each loading one of `ponytail:ponytail-review`, `agent-skills:code-review-and-quality`, `agent-skills:doubt-driven-development` (the last on risky logic: installers, passwords, deleting, his library). Each finding carries a confidence from 0 to 100. Drop those under 80. One at 80 or more is a fault with its file and line. A helper that cannot start helpers runs the three skills itself, one after another. A screen or page also gets `impeccable:impeccable` in audit mode.

## 3. EYE PASS
Run it the way he will, as a top engineer would. First, redo the step that showed his last fault on the new build and show the fixed state (his top repeat: a fix reported, the bug still there).
- Website or web game: serve the folder (`python3 -m http.server`), open it in the browser tool, read the console on open and after the main click (`agent-skills:browser-testing-with-devtools`). Check 375, 768 and 1440 wide, keyboard only, reduced motion on. A live site: the click-through behind the password is `llllloc:task-web-publish` step 4.
- Mac app: launch the build, open every screen, and measure it against his last approved build the same way (`llllloc:task-rust-app` MEASURE): CPU at rest, memory, time to appear.
- Panel: every row of THE GATE in `llllloc:task-plugin-builder` `panel-ui/references/LOCKED-RULES.md`.
- Against his last approved build, screen by screen: nothing he used or liked is lost.

## 4. HIS CHECKS (read after the hunt and the eye pass, so the list does not narrow them)
Every row of [CHECKLIST.md](CHECKLIST.md), yes or no with evidence.

## 5. SEND BACK
| Fault | Back to |
|---|---|
| test, build, lint or gate fails | the step that owns it: `llllloc:project-code` 3, `llllloc:task-rust-app` step 4 CORE or 9 GATE |
| fix not shown working | `llllloc:project-code` 6 (show the picture), then this judge again |
| key or password in the folder | the Keychain or a Pages secret (`llllloc:task-web-publish` step 3) |
| site open, 503, upload folder without gate | `llllloc:task-web-publish` steps 1 and 3 |
| connector split or slow, tool lost | `llllloc:project-code` FAST CONNECTOR, `llllloc:task-rust-app` CONNECTOR |
| heavier or slower than the old build | `llllloc:project-code` LEAN FIRST, `llllloc:task-rust-app` ARCHITECTURE |
| looks off the reference | `llllloc:task-rust-app` step 7 FIDELITY, `llllloc:task-app-builder` STEP 0 |
| speed, access, sizes, states, metadata | `llllloc:task-app-builder` STEP 3 and its `references/` |
| installer will not open, invisible bytes | `llllloc:task-plugin-builder` `references/build-checklist.md`, `llllloc:project-code` 6 |

## GOLDEN
Manifest `~/Desktop/Claude/llllloc_workflow/1_Lessons/Judges/golden/code.md`: the connector of his notch app before and after its one-line fix, that app's 82 tests, his two gated live sites, and an upload folder built before his password rule (14 Dec 2026). Run `golden.py code` after any change here or to `code_check.py`.

History: [NOTES.md](NOTES.md). Routing and test prompts: [TESTS.md](TESTS.md).

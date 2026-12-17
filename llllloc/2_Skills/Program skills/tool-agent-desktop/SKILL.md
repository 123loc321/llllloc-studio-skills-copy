---
name: tool-agent-desktop
description: "How Claude drives a Mac app that has no connector through agent-desktop (Vercel Labs CLI, Homebrew), which reads and clicks the app's accessibility tree in the background, with no screenshots. Runs when the user types its name, or when /llllloc:router picks it for an app with no connector or MCP where Computer use failed or cannot reach the control. Holds the order of tools, the start check, the observe-act-verify loop and the traps found on his Mac. Never the first choice for an app that has its own connector, never --headed without his word, and never sends, deletes, pays or submits without his yes."
---

# llllloc:tool-agent-desktop (3 Dec 2026, his words: "can we create a skill for this")

Card, scan result and install facts: `llllloc/1_Connectors/5_Claude add-ons/agent-desktop/README.md`.

## TOP RULES

1. THE ORDER (his yes, 3 Dec 2026). The app's own connector or MCP first, then Computer use, then agent-desktop. Why: it lists only standard Mac buttons, so it is blind in custom-drawn apps (Premiere, After Effects). EXCEPTION (17 Dec 2026): installer windows and System Settings pages go to agent-desktop first: 10 of 10 background clicks, 0.2 to 0.65 s each, a look 0.25 to 0.45 s (3 s in 1.4.0). Passwords, permission boxes and privacy switches stay his. Name in one line why the first two did not fit.
2. BACKGROUND ONLY. Never `--headed`, never the permission guide (it opens a visible settings page), unless he asks in words. Why: his no-screen-takeover rule, and the program's own guide says the same.
3. ACTIONS THAT CANNOT BE UNDONE. Send, delete, pay, submit, accept: stop and ask first (core rule 2). An upload or publish of his work needs no ask (4 Dec 2026, his words: "you have my permissions to upload publish everything yourself, full automation"). Reading and clicking through menus needs no ask.
4. PRIVATE TEXT. A snapshot or clipboard read can hold his mail, chats or client names. Read only the app the job names. Never paste a snapshot into a log, a commit or a public page.

## START CHECK, once per thread

1. `agent-desktop version` and `agent-desktop status`. Accessibility must be `granted`. Not granted: ask him to turn it on for the Claude app (System Settings, Privacy and Security, Accessibility), then check again.
2. Updates install themselves: the daily outside check upgrades it through Homebrew (his words, 3 Dec 2026). A new version since the last use: run `agent-desktop skills get` again (step 3), because commands may have changed.
3. Read the program's own guides, which match its version: `agent-desktop skills get desktop` and `agent-desktop skills get platform`. They hold the commands, refs and retry rules. Do not copy them here.

## THE LOOP

1. Observe: `agent-desktop snapshot --app "<App>" -i --compact`. A dense app: `--skeleton` first, then `--root <ref>`.
2. Act on one ref from that same snapshot. Refs belong to their snapshot: a bare `@e8` is refused.
3. Verify: snapshot again and read that the change happened. A `STALE_REF` or `AMBIGUOUS_TARGET`: new snapshot, new ref. Retry a failed command only when its `error.disposition.retry` is `safe`.
4. Two failed tries on the same step: stop, tell him what the app shows, and offer Computer use for that step.

## TRAPS FOUND ON HIS MAC (3 Dec 2026)

| What happened | What to do |
|---|---|
| `AMBIGUOUS_TARGET` on an app with several windows (Rclone UI) | `agent-desktop list-windows`, then `--window-id <id>` |
| `WINDOW_NOT_FOUND` (Finder with no window open) | the app has no open window: open one or use `--surface menubar` |
| `APP_NOT_FOUND` | the app is not running, or its name differs: `agent-desktop list-apps` |
| `ACTION_NOT_SUPPORTED` (After Effects) | custom-drawn pro app: use its own connector (`llllloc:tool-after-effects`) |
| A window about 75 x 157, a button you can see called `offscreen` (issue 955): Stage Manager is on and shrinks windows at the side | click anyway: it worked 7 of 7 times (17 Dec 2026). Peekaboo fails there: tested and dropped the same day |
| `screenshot` refused | Screen Recording is off on purpose: take the screenshot with Computer use |

A new trap: add its row here (`llllloc:task-skill-creator` REFINE).

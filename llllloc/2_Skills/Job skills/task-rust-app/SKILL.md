---
name: task-rust-app
description: "Builds his Mac apps in Rust, new apps and rebuilds alike (a rebuild of his own app, or of a closed app read with REA), with the method used on Atlas_Rust and Notch_Rust (10 and 11 Dec 2026). The method covers: picking the stack (all-Rust objc2, or a Rust core with a thin Swift AppKit shell), the workspace shape, the lean architecture that brought the real gains, the private socket connector and its .mcpb, build, sign, pack and install, the like-for-like measurement against the old app, the UI fidelity check, side-session lanes, and the traps already paid for. Use when he types its name, or when /llllloc:router picks it for a new app, an app rebuild, or the words Rust app. Never for a plugin or panel that must run inside a host (Premiere, After Effects, Figma) or a website, which keep the host's language. Never claims a speed-up that was not measured against the old app the same way."
---

# llllloc:task-rust-app (11 Dec 2026)

His words, 11 Dec 2026: "from now on, i want all of my app to be built in rust with 1000x more performance, speed, and stability." This skill is the method two builds paid for: Atlas_Rust and Notch_Rust (folders from their rows in `3_Project maps/Project map_Code.md`; below, `ATLAS-RS/` and `Notch_Rust/` mean those folders). What they did not prove: a fidelity percentage, stability over weeks, CPU with videos in front (a tie). Loads with `llllloc:project-code`, which owns the job folder, delivery and the LEAN FIRST and FAST CONNECTOR rules.

## TOP RULES

1. RUST FOR EVERY NEW APP (11 Dec 2026, his words). A new Mac app, menu bar tool or helper is Rust. A plugin or panel that runs inside a host (CEP, UXP, Figma, a browser) and a website keep the host's language: Rust goes in only as a native helper or WASM where a heavy part pays. An app that exists keeps its stack until he asks for its Rust rebuild by name.
2. THE GAIN IS THE ARCHITECTURE, AND HE HEARS THE TRUTH. Measured on his Mac: an empty Rust objc2 panel and an empty Swift AppKit panel tie (12 to 17 MB, same CPU). Every big win came from design: no SwiftUI, views built only while open, nothing running when hidden, one hardware video feeder instead of a player per tile. So the lean rules in ARCHITECTURE below are the job, Rust is the frame. A number he reads is measured against the old app with one protocol (MEASURE). Never "1000x" or "faster" without that number. A tie is reported as a tie.
3. THE OLD APP STAYS. The rebuild is a new app with a new name and bundle id. The old app keeps running until he says the new one wins. Install moves an older build to `Old apps`, never deletes. The old app's data is read from a copy, never written.
4. PROVE IT WITH TOOLS, NOT EYES. Every part answers over the connector and shows its own snapshot. A pinch, a drag into another app and a permission popup need his hands: list them as untested until he tries them.

## PICK THE STACK

| The app | Stack | Example |
|---|---|---|
| Panels, menu bar, notch, lists, settings, no heavy video | All Rust: `objc2` 0.6 + `objc2-app-kit`, `objc2-quartz-core`, `objc2-core-graphics`, `dispatch2`, `block2`, Apple framework crates as needed (`objc2-av-foundation`, CoreWLAN, EventKit). No SwiftUI, no web view | Notch_Rust, binary 406 KB |
| Video walls, system glass, rich menus, AVFoundation display layers | Rust core (data, logic, undo, settings, socket, CLI, MCP) + thin Swift AppKit shell, joined by UniFFI 0.29 as a staticlib, built with `swiftc` and a modulemap, no Xcode | Atlas_Rust |
| Turned down, with reasons | GPUI (pre-1.0, no native glass, 2 to 5% idle reports), egui or immediate-mode UI (redraws), Tauri or Electron (a web engine per app), software video decode (56 to 154% of a core) | |

Write the pick and its reason as a line in the job's DECISIONS.md before the first file.

## PROJECT SHAPE

One cargo workspace in `<job>/source/`:
- `core`: pure logic, no clock inside (time is passed in), no UI. Holds the ported tests.
- `control`: the socket server. `mcp`: the MCP binary. `tools`: CLI, bench and gate binaries.
- `shell`: one file or folder per screen or lane (Rust objc2, or Swift with bindings in `shell/gen`).
- `CONTRACT.md` when lanes split the work: method names, folder owners, the proof each lane gives.
Copy the shape and scripts from the two worked jobs, never retype them: `ATLAS-RS/source/` (build.sh, dev.sh, pack.sh, tools/gate.sh, tools/pack-mcpb.sh, CONTRACT.md) and `Notch_Rust/source/` (bundle.sh, packaging/).

## STEPS

```
- [ ] 1 Read what the old app does
- [ ] 2 Baseline measured on the old app
- [ ] 3 Stack picked and floor spike run
- [ ] 4 Core built, old tests ported and passing
- [ ] 5 Shell built, every screen
- [ ] 6 Connector answers, timed under 10 ms
- [ ] 7 Fidelity checked against the reference
- [ ] 8 Measured the same way as step 2
- [ ] 9 Gate passed, packed, installed beside the old app
- [ ] 10 Reply with numbers, ties and his untested list
```

1. READ. His own app: read its source, list every feature and setting into `1_Spec/FEATURES.json`. A closed app: `llllloc:task-rea` first (his word REA is the yes), plus screenshots of every screen. Never copy its icon, name, artwork or binary text.
2. BASELINE. Run the measure protocol (MEASURE) on the old app in every state he uses: idle in front, hidden, the busy screens. Save to `5_Tests/baselines/`. No baseline means no claim later.
3. SPIKE. Build the empty window or panel in the picked stack and measure it against the old app's floor. It tells what the language buys before any feature is written (Notch_Rust `5_Tests/spike-shell-floor`).
4. CORE. Port the old app's own tests one for one into `cargo test` (Notch_Rust: 264 cases from AloeNotch). Write the logic until they pass. A closed app: write the tests from the REA findings and the screenshots.
5. SHELL. Build each screen to the ARCHITECTURE rules. Big app: split into lanes (LANES). Check each step with its snapshot.
6. CONNECTOR. Per `llllloc:project-code` FAST CONNECTOR, done as in CONNECTOR below. Time it: 200 calls, median.
7. FIDELITY. Put each screen beside the reference: Atlas_Rust used an inventory of 123 UI rows, DTCG tokens and 39 reference frames with a ratio pass with `ref_match.py` (`llllloc:references-design` scripts); Notch_Rust compiled AloeNotch's own SwiftUI into a render harness and read its spring values from SwiftUI itself. Fix, snapshot, compare again.
8. MEASURE again, same protocol, same states, same window size. A state heavier than the old app: go back to step 5 and fix it, or tell him before delivery.
9. GATE AND SHIP. `cargo test`, the gate (every command answers, socket modes right), then BUILD AND SHIP. The gate must call every setting and check its effect: Atlas_Rust `gate.sh` checks commands and socket modes only, so add that check. A test or gate fails: go back to the step that owns it.
10. REPLY: the table of old against new per state, what tied, what got heavier, and the list only his hands can test.

## ARCHITECTURE: WHERE THE GAINS CAME FROM

- No SwiftUI, no web view. Plain AppKit views or layers.
- A view exists only while it is open. Hidden, closed or covered means 0.0% CPU: no timer, no poll, no animation (Atlas_Rust parked 0.0% against Atlas 27%).
- Samplers and readers run on one parked thread and wake on an event, never on a 1 s timer (brightness: DisplayServices notification, not a poll).
- Video: hardware decode, one feeder queue into an `AVSampleBufferDisplayLayer` per tile, never an `AVPlayer` per tile (2x less CPU at 6 videos, 2.4x less memory at 30). Pause what is not seen. GIFs become H.264 (120% to 21%). Hover scrub: about 40 small pictures made once on arrival, swapped per move (0.19 ms).
- Gestures: scale the whole grid as one layer while the fingers move, lay out once on lift (pinch 41 ms to 0.7 ms per step). OPEN (11 Dec 2026): he saw the pinch motion start twice; this method may be the cause. Fix it and update this line and traps.md once the cause is known.
- A hover or click answers on the next frame, timed (15 Dec 2026, his words). No implicit layer animations unless asked. One masked path for an outline.
- Cost is per frame shown: count it (2.8 to 4.0% of a core per 100 fps of video).

## CONNECTOR

- Socket `~/Library/Application Support/<App>/s/<instance>.sock`, file 0600 in a 0700 folder, one JSON line per call, one thread blocked on accept (0% idle). A stale socket is replaced only when nobody answers.
- Hardening: same-user check (`getpeereid`), line limit (16 MiB), connection cap, `SO_NOSIGPIPE` when main is Swift.
- MCP binary: `rmcp` (pinned) so it answers both protocol eras, or a small hand-rolled JSON-RPC. Few broad tools (`methods`, `call`, `batch`, `snapshot`, `launch`) beat many narrow ones.
- Pack as `.mcpb` (manifest 0.3, server type binary), then unpack it and run a `tools/list` smoke test. Put a copy in the installer and in the app.
- Self snapshot of its own window needs no screen permission and works off screen.
- Measured: 0.027 ms per call (Notch_Rust), 0.028 ms (Atlas_Rust).

## BUILD AND SHIP

- Scripts in bash or python, never zsh: zsh does not split `$VAR`, and two checks silently did nothing.
- Every long build runs under `caffeinate -i` (the script re-runs itself under it). Why: the Mac slept every 8 to 15 minutes and a 137 s build took 17 minutes.
- Release profile: `opt-level = "s"` or 3, LTO, `codegen-units = 1`, `panic = "abort"`, `strip = true`.
- Bundle: Info.plist from the script, bundle id `com.llllloc.<app>`. Sign with his Apple Development identity and hardened runtime when the app needs permissions (camera, location, calendar, accessibility), else ad-hoc. Deep-sign before packing.
- Installer folder per `llllloc:project-code`: the app, `Install <App>.command` (quits the old copy through the CLI, moves it to `Old apps`, copies, opens, pings until it answers), a way back to the old app, INSTALL and WHAT'S NEW, the `.mcpb`.
- Build caches grow fast (19 GB with lane worktrees): park finished worktrees and old targets in the job's `_CLAUDE/_DELETE/` folder after delivery, and name the size freed.

## MEASURE

One protocol for old and new, written in `5_Tests/PROTOCOL.md` before the first run:
- Kernel CPU time over the window (`proc_pid_rusage`) or `top` samples every 2 s with the first one dropped, 60 s, three runs, median.
- Memory as footprint, never RSS. Threads from `ps -M`. Idle and interrupt wakeups kept apart.
- Also count the helpers the app makes work: WindowServer, `VTDecoderXPC`.
- Same window size, zoom, view and data. GPU through `ioreg` read nothing useful: say "GPU not measured".
- Worked tools: `ATLAS-RS/_CLAUDE/5_Tests/bench.py`, `Notch_Rust/_CLAUDE/5_Tests/measure.py`, and the double-click `ATLAS-RS/Measure Atlas and Atlas_Rust.command`.

## LANES

A big app splits into nested sessions by `llllloc:task-split`. Atlas_Rust ran 8 lanes (data, control, sidebar, chrome, inspector, detail, views, settings) plus a design session; V1 was built in one night.
- The lead writes `CONTRACT.md` and the core first. Then each lane gets its own git worktree, owns its folders, runs its own off-screen instance on a scratch library, and proves its part over the connector plus a snapshot. The lead merges and runs the gate.
- Lanes leave rows stored but not wired and nothing seen by him: the lead's last pass wires every setting and asks him to try the hand-only list.

## TRAPS ALREADY PAID FOR

Read [traps.md](traps.md) before step 5. One line each: the trap, its cause, its fix.

## OUTPUT

The reply opens with the installed build and his one test. Then the old-against-new table per state, ties named as ties, the untested list. CHANGELOG.md gets the same numbers.

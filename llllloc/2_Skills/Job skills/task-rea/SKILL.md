---
name: task-rea
description: "Runs REA (Reverse Engineer Anything, github.com/morluto/rea, the rea-agents CLI) to read how a shipped app works without its source: a Mac app, an Electron or JavaScript app, a native binary, a .NET assembly, an APK or a packaged file. Returns findings with evidence, kept apart as observed, inferred and unknown, so a Code job can build its own version. Runs when the user types its name or says REA, or when /llllloc:router picks it for \"look inside this app\", \"how does this app do it\", \"reverse engineer\" or \"decompile\" on an installed or downloaded app. A website or web app to rebuild belongs to llllloc:references-code, which calls this skill only for an app bundle. Never runs REA before his own words \"run REA\" (the Mac's safety check blocks it), never installs Ghidra, Java, Hopper or the REA MCP without his yes, and never launches or changes the app it reads."
---

# llllloc:task-rea (24 Oct 2026)

REA reads an app without its source code and returns what it found with the evidence and the limits. This skill says how REA runs in this project. REA's own skill (`.agents/skills/reverse-engineer-anything`) is never installed: it assumes the MCP server, not set up here. Its rules are folded in below.

## TOP RULES

1. His words before the first run. REA downloads code with `npx` and runs it. The safety check on his Mac blocks that (Typer thread, 24 Oct 2026). Ask him to type `run REA` in the chat. Then he approves the command prompt in this chat (29 Oct 2026). One "run REA" covers every REA command of that ask.
2. Read only. Never launch the target, never change its files, never send it anywhere. A file REA must cut (a universal binary) is copied into the job first. Runtime capture (it runs the app) only on his word, named in the ask.
3. Evidence or unknown. Every claim is OBSERVED (REA evidence ID or command output), INFERRED (say from what) or UNKNOWN. A static read never claims what the app does at run time. Keep REA's limitations in the notes. Why: a rebuild on a guessed number is wrong from the start.
4. Nothing installed without his yes: `rea setup` (it rewrites his agent settings), `rea update` (never needed: `@latest` is already the newest; a setup after his yes runs from outside the target's folder), the REA MCP, Ghidra, Java, Hopper, JADX, a global `npm install`. Show `setup --dry-run --json` before any setup. Name the size and the folder before any install.
5. Everything lands in the job. The npm cache, the raw evidence and the notes stay in the job's `_CLAUDE/2_References/` folder, never in `llllloc/` (H10). The craft lines that serve every job go to the `CODE.md` dossier of `llllloc:references`.

## WHERE IT RUNS

On his Mac, in Bash, in the job folder under `~/Desktop/PERSONAL PROJECT/CODE` (29 Oct 2026). Node 24.22.1 there meets REA's floor (`^22.23.4`, `^24.22.1` or `>=26.12.1` since 6.8.0. Node 23 and 25 refused). A bundle, ASAR or binary he sends or that is public is copied or downloaded into the job's references folder first, then read with the same commands.

Command shape on the Mac, run from the job's references folder:

```
cd "<job>/_CLAUDE/2_References" && npm_config_cache="$PWD/.npm-cache" npx -y rea-agents@latest <command> <absolute target path> --detail summary --evidence_output "$PWD/_batches/<target>.evidence.json" --json --no-retain
```

Always ask for `--detail summary` with `--evidence_output`, then read only the parts the question needs with `rea inspect-evidence-bundle` or `inspect-analysis-view`. Output files are never overwritten: each run gets a new name. `--no-retain` keeps big results out of REA's own cache outside the job (rule 5). The same summary-then-page way works for call graphs, load images and browser scenarios: `--detail summary`, then `inspect-analysis-view` on the returned parent evidence ID, one page at a time. Ask for `--format json`, never `jsonl`, when the whole report is needed. A batch decompile and a feature trace page the same way (views `batch-decompile` and `feature-trace`). Big pseudocode too: decompile with `--detail summary`, then `inspect-analysis-view` with view kind `native`, facet `pseudocode`, offset 0, limit 20000, and follow `coverage.next_offset`. Offsets count UTF-16 code units, not lines. Pages reuse the one decompile, never a rerun. A later command that needs an earlier result gets `--evidence-bundle <absolute path of that evidence.json>`, never a rerun of the first read. Run `npx` from the job folder, never from inside the target, with absolute target paths.

## ROUTE THE TARGET

| He gives | First command | Needs |
|---|---|---|
| A Mac `.app`, runtime unknown | `inspect-desktop-application <app>` | nothing more |
| An Electron app or `app.asar`, a JavaScript folder | `analyze-javascript-application <asar or folder>`. Only a few files of a big `app.asar`: `inspect-artifact --detail summary` first, find the member paths with `inspect-analysis-view` on its parent evidence ID, then pass each with `--source-path` (many: `--source-paths-json <file>`). A re-signed app whose unpacked files no longer match their digests stops with `artifact_integrity_mismatch`: to keep going and record it, add `--integrity-policy record-and-continue` to each of those commands. | nothing more |
| A native binary: the exact logic inside a function | `analyze`, `search`, `decompile`, `xrefs` with `--provider ghidra` | Ghidra 12.2 or newer 12.x (12.1 refused) and a full 64-bit arm64 JDK 25 or newer (not installed, about 1 GB, rule 4). Universal Mac binary refused: `lipo -thin arm64` a copy into the job, then read the copy. A big binary that times out on Ghidra start (330 s): run it once more with `REA_GHIDRA_STARTUP_TIMEOUT_MS=1800000` in front of the command, never repeat the same cold import unchanged. A DOS `.com`: `--target-format dos-com`, no loader or base; check the load address it reports before trusting the functions. An `ambiguous` provider answer: pick one of the listed providers and rerun with `--provider`. A raw Cortex-M firmware dump (`--target-format raw-binary`): give the architecture variant (`armv6-m` to `armv8.1-m.main`) and the base address together, flags as `--help` spells them; Reset comes from the vector table. Raw 8051: one CLI call per bank of 64 KiB at most, opened at its code address. Bank switches and Keil switch arms are not followed: their targets go in `REA_GHIDRA_SEED_FILE`, INFERRED until seen in the disassembly. Names set by `annotate-native-function` are guesses. |
| A .NET `.dll` or `.exe`, a NuGet `.nupkg` | `inspect-managed-artifact`, `inspect-managed-members`. A `.nupkg`: `inspect-nuget-nupkg` (identity, dependency groups, file list; never restored or run). Names that could not be read page as the `unresolved_definitions` collection. Embedded resources, WPF views (`inspect-baml`), protobuf (`recover-protobuf-descriptors`) and a feature map (`inventory-managed-features`): `packed-files.md`. | nothing more |
| An Android APK | `inspect-android-package`, `inspect-android-class`. A release build with its `mapping.txt`: pass that file's absolute path as the mapping path. Native (JNI) code: `inspect-android-jni-bindings`. | the headless JADX MCP JAR 0.8.0 (path in `REA_JADX_MCP_JAR`) and Java 17 or newer (rule 4). Check: `rea doctor --provider jadx --json` |
| A packed or firmware file (Bun or Deno app, ESP32, firmware images, disc images, ROMs, `.pkg`, Android images, MetaTrader, MCUboot) | `inspect-artifact <file>`, then `extract-artifact` into a new folder in the job. Read `packed-files.md` first: the full format list, the per-format tips and the guards. | nothing more. REA never decrypts: an encrypted package stays unknown. |
| A Go or Rust binary (Rust also in a WebAssembly `.wasm` core module, not a wasm component), a `.gguf` or `.safetensors` model, a Godot `.pck`, a SQLite file, a CPython `.pyc` (3.7 to 3.15), a Maven `pom.xml` or Gradle `.module`, a Debian `.deb`, a VS Code `.vsix`, an OCI image-layout folder | `inspect-deb-package`, `inspect-vsix-package`, `inspect-oci-image-layout` (never installed, run or pulled; scripts, signatures and registry left alone), `inspect-go-binary` (Go text strings: add `--include-string-literals`), `inspect-rust-binary` (a UniFFI library: `inspect-uniffi-library`, `packed-files.md`), `inspect-model-artifact`, `inspect-artifact`, `inspect-sqlite-database`, `inspect-maven-gradle-metadata`. A Go or Rust dependency list for a scanner: `inspect-analysis-view` kind `cyclonedx` on the parent evidence. | nothing more. Versions stay as written: nothing is resolved or downloaded. SQLite needs Node 24 or newer: it is unavailable on Node 22 (his 24.22.1 is fine). |
| A Windows `.exe` or `.dll`: TLS callbacks, security flags. Bytes added after the image (installer payload, signature) | `inspect-pe-load-config <file>`. After the image: `inspect-pe-overlay <file>` (ranges with hash and entropy; packers named nowhere, signatures not checked) | nothing more |
| An ELF, PE or Mach-O binary: is it hardened (PIE, NX, RELRO, stack protector, FORTIFY, stripped) | `inspect-binary-hardening <file>` | nothing more, the file is not run. One answer per Mach-O slice. A missing import is UNKNOWN, not proof the protection is off. A code signature row means present, not valid. His own YARA rules: `inspect-yara-matches <file> --rule_paths <rule>` (needs `yara`, rule 4). Hardened runtime stays unknown: REA's signature reader (`inspect_signature` in its skill, CLI name from `--help`) reads it. |
| A Linux kernel module `.ko` | `inspect-kernel-module <file>`. A `.ko.xz` or `.ko.zst`: unpack a copy into the job first. | nothing more |
| A Linux kernel image (`vmlinux`, `Image`, `bzImage`): version and `CONFIG_*` options | `inspect-kernel-build-config <file>` | nothing more. No config found can mean it was built without one. |
| An ELF or Mach-O binary, deeper: code run before `main` or at exit, function ranges, needed libraries and symbol versions, a separate debug file, DWARF build units | `inspect-native-initializers`, `inspect-elf-unwind-ranges`, `inspect-elf-dependencies` (big lists: `--detail summary`, then view kind `elf-dependencies`), `inspect-elf-debug-link`, `inspect-dwarf-units`, Mach-O function starts and jump tables `inspect-macho-function-starts`. A Windows x64 PE with no PDB: `inspect-pe-unwind-ranges` for function starts and ends (a leaf function has no entry) | nothing more, nothing is run. A missing table is not proof the thing is absent. |
| A Windows `.lnk` shortcut | `inspect-windows-shortcut <file>` | nothing more. The target path is never opened. |
| A shipped app: what a static read of it exposes (credential markers, debug files, source maps) | `audit-release-exposure <.app, folder, ASAR or exe>` | nothing more. Never proof the app is safe. A credential hit gives the rule and the place only, never the secret. |
| A stand-in copy of a web app that agents can test against (AgentEnv bundle) | `capture-browser-scenario` once, then `environment-export`. From a HAR he has: `environment-build <capture.har> <dir>`. | Chrome (rule 4). Record only on a throwaway copy he names, because each write step changes real data. Write steps go through the app's own forms and buttons, so each request carries what the app really sends; a create keeps the new object's ID with `save_response`, and IDs are never guessed. Passwords only from environment variables he names, never typed in chat. |
| A test task for a desktop app's stand-in copy (from a `capture-desktop-application` folder) | `describe-desktop-application-task <capture> --format json`, then write the task JSON (`name`, `prompt`, `checks`), then `export-desktop-application <capture> <dir> --task <task.json>` | CLI only. Capture runs the app: his word first (rule 2). The prompt says what the user wants in the app's words, never paths, file formats or the checks. Checks hold only what the user changed: never what the app stamps (times, IDs, window sizes), never a whole file. A few strong checks: whole lines, rows by real columns, `at_least` when more may come. REA keeps the task only when every check fails on the seed and passes on the end state. A paragraph a user wrote: `text_equals` on its element, never a text node (apps split it into runs). A gzip document (`.gnumeric`) reads as the document inside. A binary document (`.xcf`) needs a `readers` entry, the app's own headless command. Several tasks from one capture: repeat `--task`, and name each later end with `--task-end NAME=CHECKPOINT`. An app no apt repository installs: ask him for its `.deb`, never fetch a vendor download page. Never run agents unless he asks. The seed is his real data: it stays on his Mac. |
| A website | `llllloc:references-code`. REA's browser tools need Chrome with remote debugging, an install step (rule 4). | When it captures a site's traffic: find the API origins in the loaded scripts first, pass the page origin plus them in `allowed_origins`, and read `completeness.excluded` before saying an API is absent. |
| His own source code | normal code tools. REA is for shipped apps only. | |

Unsure of a command or flag: `npx -y rea-agents@latest --help`, or the repo `docs/getting-started/cli.md`. Never guess a flag. Spell each flag the way `--help` shows it: a camelCase flag (`--maxRows`) is refused since 7.0.0 (right: `--max-rows`). Two bundles compared: `rea compare` (`compare-bundles` is gone). rea-agents 7.0.0 may lack readers folded after 1 Dec 2026 (NOTES.md): check `--help`. Missing there: say it is not in the current REA yet.

## STEPS

```
- [ ] 1 Target named, its path read with ls (never guessed)
- [ ] 2 His "run REA" in the thread
- [ ] 3 Questions written: what must REA answer, and what evidence would answer it
- [ ] 4 Smallest overview first (summary), then only the feature asked about
- [ ] 5 Every finding marked O / I / U with its evidence ID or command
- [ ] 6 Notes written to the job's _batches/<target>.md
- [ ] 7 Each question marked answered, partly answered or open
```

1. "My app" with no name: ask which app. Never pick one for him.
2. Plan the questions before the commands. Example: "how does TypeSeer hide weak suggestions" needs the model call, its settings and the filter code.
3. Run the route command. A missing engine (Ghidra, JADX) stops only the part that needs it: finish the static part, then ask once for the install, with its size and folder.
4. `file_format_rejected` (no reader knows the file): start from its `leading_bytes`, then `inspect-byte-entropy` (entropy never proves encryption), then a read-only hex dump or `strings`. Never run it. Cite offsets and the SHA-256: a guessed layout is INFERRED. A blocked or failed command: read the error, fix the cause once. The same error twice: stop and tell him what blocks it. Never repeat an unchanged command.
5. Check: every line in the notes has its evidence or says unknown. One has neither: go back to step 4 for it, or mark it unknown.
6. Reply in plain words: what the app does, how sure, what is still unknown and what would read it.

## AFTER THE READ

A Code job builds its own version from the findings, never from pasted decompiled code: `llllloc:project-code`. A web or app reference gets its rebuild spec from `llllloc:references-code`.

## UPDATES

The daily outside check watches the `rea-agents` tags and REA's skill folder, the base of this skill. Every change to that base is folded in here with `llllloc:task-skill-creator` REFINE and shipped, with no judging of fit (5 Nov 2026, his words: "whatever REA does, it's ok"). Only the hard stops and the top rules above still win. REA's MCP server, client plugins and MCP-only parts stay out (list in NOTES.md). Each fold, by tree and date: NOTES.md.
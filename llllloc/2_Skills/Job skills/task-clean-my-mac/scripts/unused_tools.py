#!/usr/bin/env python3
"""Deep check: which command-line tools on his Mac nothing uses (14 Dec 2026).
Read only. Changes nothing. Usage: python3 -I unused_tools.py [out.tsv]
A tool is UNUSED only when ALL are true: no file in the search places names it (package or any of its commands),
it is not running, his Terminal history never ran it in the last 90 days, no other installed package needs it,
and it is not on the CORE list. Anything else is USED (with the first place that names it) or CHECK."""
import json, os, re, subprocess, sys, time
H = os.path.expanduser("~")
FONT = "font-"  # a font cask can be used by a design file grep cannot read: always CHECK
NOT_USE = re.compile(r"/(Notes|_CLAUDE/(0_Handoffs|2_Research|7_Lessons|6_Shots)|5_Research cache|task-clean-my-mac)/|HANDOFF|LOG|research|README_old", re.I)  # mentions, not uses
LIST_ONLY = re.compile(r"tools\.json$|Outside sources\.md$|Connector checklist\.md$|Connectors install guide\.md$|/1_Connectors/.*README\.md$|check_\w+_updates?\.py$|check_tool_versions\.py$|Apps watched\.md$|Project map_\w+\.md$", re.I)  # inventories: they name a tool to update it, not to use it
KEPT = {"effectcraft-cli": "his pick 14 Dec 2026: keep"}  # tools he chose to keep: never offered again
CORE = {"npm", "corepack", "pip", "pip3", "pip3.10", "wheel", "uv", "uvx", "env", "env.fish", "python@3.14", "node@24", "pipx"}
SEARCH = [  # where a use would be written down
    f"{H}/Desktop/Claude/llllloc/0_Core rule", f"{H}/Desktop/Claude/llllloc/1_Connectors", f"{H}/Desktop/Claude/llllloc/2_Skills",
    f"{H}/Desktop/Claude/llllloc/3_Project maps", f"{H}/Desktop/Claude/llllloc/8_Scheduled tasks", f"{H}/Desktop/Claude/llllloc/9_Memory",
    f"{H}/Desktop/Claude/.claude-plugin", f"{H}/Desktop/Claude/AGENTS.md", f"{H}/Desktop/PERSONAL PROJECT/CODE",
    f"{H}/.claude.json", f"{H}/.claude/settings.json", f"{H}/.claude/scheduled-tasks", f"{H}/.claude/hooks",
    f"{H}/Library/Application Support/Claude/claude_desktop_config.json", f"{H}/Library/Application Support/Claude/Claude Extensions",
    f"{H}/Library/LaunchAgents", "/Library/LaunchAgents", "/Library/LaunchDaemons",
    f"{H}/.zshrc", f"{H}/.zprofile", f"{H}/.zshenv", f"{H}/.bashrc", f"{H}/.bash_profile", f"{H}/.config"]
SKIP_DIRS = {"node_modules", "target", ".git", "_DELETE", "Old", "OLD VERSIONS", "build", ".build", "DerivedData", "__pycache__", ".venv", "venv", "env", "dist", "4_Builds"}
EXT = {".py", ".sh", ".command", ".js", ".mjs", ".cjs", ".ts", ".rs", ".swift", ".json", ".md", ".toml", ".yaml", ".yml", ".plist", ".txt", ".zsh", ".fish", ""}

def sh(cmd):
    try: return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120).stdout
    except Exception: return ""

def inventory():
    tools = []  # (name, kind, [commands], size path)
    for f in sh("brew leaves --installed-on-request").split():
        bins = [os.path.basename(p) for p in sh(f"brew list --formula -1 {f}").split() if "/bin/" in p]
        tools.append((f, "brew", bins, sh(f"brew --prefix {f}").strip()))
    for c in sh("brew list --cask -1").split():
        tools.append((c, "cask", [], f"/opt/homebrew/Caskroom/{c}"))
    cur = None
    for line in sh("uv tool list --show-paths").splitlines():
        m = re.match(r"^(\S+) v\S+ \((.+)\)", line)
        if m: cur = [m.group(1), "uv", [], m.group(2)]; tools.append(cur)
        elif line.startswith("- ") and cur: cur[2].append(line[2:].split(" (")[0])
    for line in sh("npm ls -g --depth=0 --parseable").splitlines()[1:]:
        name = line.split("node_modules/")[-1]
        try: bins = list((json.load(open(f"{line}/package.json")).get("bin") or {}).keys()) if isinstance(json.load(open(f"{line}/package.json")).get("bin"), dict) else [name]
        except Exception: bins = [name]
        tools.append((name, "npm", bins, line))
    cur = None
    for line in sh("cargo install --list").splitlines():
        if not line.startswith(" "): cur = [line.split()[0], "cargo", [], f"{H}/.cargo/bin"]; tools.append(cur)
        elif cur: cur[2].append(line.strip())
    known = {b for t in tools for b in t[2]} | {t[0] for t in tools}
    lb = f"{H}/.local/bin"
    for b in sorted(os.listdir(lb)) if os.path.isdir(lb) else []:
        p = f"{lb}/{b}"
        if b not in known and not os.path.islink(p): tools.append((b, "loose", [b], p))
    # a font cask is searched by its family name (font-lexend -> lexend)
    return [(t[0], t[1], list(dict.fromkeys([t[0]] + list(t[2]) + ([t[0][5:]] if t[0].startswith(FONT) else []))), t[3]) for t in tools]

def files():
    for root in SEARCH:
        if os.path.isfile(root): yield root; continue
        for d, ds, fs in os.walk(root):
            ds[:] = [x for x in ds if x not in SKIP_DIRS and not x.endswith(".app")]
            for f in fs:
                p = os.path.join(d, f)
                if os.path.splitext(f)[1].lower() in EXT:
                    try:
                        if os.path.getsize(p) < 2_000_000: yield p
                    except OSError: pass

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "unused_tools.tsv"
    tools = inventory()
    words = {w for t in tools for w in t[2] if len(w) >= 2 and w not in CORE}
    pat = re.compile(r"(?<![\w.-])(" + "|".join(sorted(map(re.escape, words), key=len, reverse=True)) + r")(?![\w-])", re.I)
    where = {}
    for p in files():
        try: txt = open(p, errors="ignore").read()
        except Exception: continue
        if NOT_USE.search(p) or (p.startswith(f"{H}/Desktop/PERSONAL PROJECT/CODE") and p.endswith(".md")): continue  # a note names a tool, a use runs it
        for w in set(m.lower() for m in pat.findall(txt)):
            where.setdefault(w, {"use": [], "list": []})["list" if LIST_ONLY.search(p) else "use"].append(p)
    procs = sh("ps -axo command=")
    hist = open(f"{H}/.zsh_history", errors="ignore").read() if os.path.exists(f"{H}/.zsh_history") else ""
    recent = time.time() - 90 * 86400
    ran = set()
    for line in hist.splitlines():
        m = re.match(r": (\d+):\d+;(.*)", line)
        if m and int(m.group(1)) >= recent:
            ran |= set(re.findall(r"[\w@.+-]+", m.group(2)))
    rows = []
    for name, kind, cmds, path in tools:
        size = sh(f"du -skL '{path}' 2>/dev/null").split("\t")[0] or "0"
        why = []; why_list = ""
        if name in KEPT: why.append(KEPT[name])
        if name in CORE or kind == "brew" and name.startswith(("python@", "node@")): why.append("core")
        use = [f for c in cmds for f in where.get(c.lower(), {}).get("use", [])]
        lst = [f for c in cmds for f in where.get(c.lower(), {}).get("list", [])]
        if use: why.append(f"used in {len(set(use))} files, e.g. " + sorted(set(use), key=len)[0].replace(H, "~"))
        elif lst: why_list = "only on inventory lists: " + ", ".join(sorted({os.path.basename(f) for f in lst}))
        if any(re.search(r"(^|/)" + re.escape(c) + r"(\s|$)", procs, re.M) for c in cmds): why.append("running now")
        if any(c in ran for c in cmds): why.append("run in Terminal in last 90 days")
        stem = name.split("-")[0]
        if kind == "cask" and len(stem) >= 4 and not name.startswith(FONT) and re.search(re.escape(stem), procs, re.I): why.append("its app or connector is running")  # ArtCraft Launcher: craft-ai-mcp runs from ~/Library/Application Support/ArtCraft
        if kind == "brew" and sh(f"brew uses --installed {name}").strip(): why.append("needed by " + sh(f"brew uses --installed {name}").split()[0])
        verdict = "USED" if why else ("CHECK" if kind == "loose" or name.startswith(FONT) else "UNUSED")
        rows.append((verdict, name, kind, f"{int(size)/1024:.0f} MB", " ".join(cmds[:6]), "; ".join(why) or why_list))
    rows.sort(key=lambda r: (r[0] != "UNUSED", r[0], r[1]))
    with open(out, "w") as f:
        f.write("verdict\ttool\tkind\tsize\tcommands\twhy\n")
        for r in rows: f.write("\t".join(r) + "\n")
    for r in rows: print("\t".join(r))

if __name__ == "__main__":
    main()

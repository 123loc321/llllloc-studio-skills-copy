"""brain_check.py: proves the llllloc brain is whole (6 Nov 2026). Runs at every `end` (llllloc:end STEP 6).

  python3 -I "<brain folder>/llllloc/0_Core rule/brain_check.py"            (any caller)
  python3 -I "<brain folder>/llllloc/0_Core rule/brain_check.py" --sweep    (only `end`: also moves new memory lines to their notes)

Prints PASS, WARN, FAIL or FIXED lines. Exit code 1 when any FAIL is left.
The one thing it fixes by itself: the core rule copy inside AGENTS.md.
"""
import json, os, re, subprocess, sys

BRAIN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # any Mac, any user name
SKILLS = os.path.join(BRAIN, "llllloc/2_Skills")
MEMORY = os.path.join(BRAIN, "llllloc/9_Memory")
SKIP = {"Old", "_DELETE", "OLD VERSIONS", "Old versions", "node_modules", ".git", "worktrees"}
fails = 0


def say(kind, msg):
    global fails
    fails += kind == "FAIL"
    print(f"{kind:5} {msg}")


def git(*a):
    return subprocess.run(["git", "-C", BRAIN, *a], capture_output=True, text=True).stdout.strip()


# Client and program notes (6 Dec 2026): MEMORY.md keeps the rules most jobs need plus one line per note;
# _Keywords.json (Mac only, never on GitHub) maps words to notes. Same folding as the router-echo hook.
NOTE_DIRS = ("_Clients", "_Programs", "_Other notes")
DIRECTORY = "## Client and program notes"


def plain(text):
    import unicodedata
    t = re.sub(r"['’]", "", text).replace("Œ", "OE").replace("œ", "oe")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return " " + " ".join(re.sub(r"[^a-z0-9]+", " ", t).split()) + " "


def links_in(path):
    text = open(path, encoding="utf-8", errors="ignore").read()
    return [a or b for a, b in re.findall(r"\]\((?:<([^>]+\.md)>|([^)#<]+\.md))\)", text)]


def memory_links(idx):
    files = [idx] + [os.path.join(MEMORY, d, f) for d in NOTE_DIRS if os.path.isdir(os.path.join(MEMORY, d))
                     for f in sorted(os.listdir(os.path.join(MEMORY, d))) if f.endswith(".md")]
    dead = [l for p in files for l in links_in(p) if not os.path.isfile(os.path.normpath(os.path.join(os.path.dirname(p), l)))]
    say("WARN" if dead else "PASS", f"memory index links (MEMORY.md and notes): {len(dead)} dead" + (f" {dead[:5]}" if dead else ""))
    named = " ".join(open(p, encoding="utf-8", errors="ignore").read() for p in files)
    lost = sorted(f[:-3] for f in os.listdir(MEMORY) if f.endswith(".md") and f != "MEMORY.md"
                  and not re.search(r"(?<![\w-])" + re.escape(f[:-3]) + r"(?![\w-])", named))
    say("WARN" if lost else "PASS", f"every memory note is named in MEMORY.md or a client or program note: {len(lost)} not named"
        + (f" {lost[:5]}" if lost else ""))
    kwp = os.path.join(MEMORY, "_Keywords.json")
    if os.path.isfile(kwp):
        listed = set(links_in(idx))
        bad = [n for n in json.load(open(kwp, encoding="utf-8")) if not os.path.isfile(os.path.join(MEMORY, n)) or n not in listed]
        say("WARN" if bad else "PASS", f"_Keywords.json notes exist and sit in the MEMORY.md list: {len(bad)} wrong" + (f" {bad}" if bad else ""))


def sweep_memory(idx):
    # Claude's built-in memory adds a MEMORY.md line per new note (no setting stops it). New lines land at the bottom,
    # under the notes list: move each one whose words match a note there. Only the `end` run passes --sweep.
    kwp = os.path.join(MEMORY, "_Keywords.json")
    if not os.path.isfile(kwp):
        return
    words = json.load(open(kwp, encoding="utf-8"))
    order = {"_Clients": 0, "_Programs": 1}
    notes = sorted(words, key=lambda n: order.get(n.split("/")[0], 2))  # a client wins over a program
    lines = open(idx, encoding="utf-8").read().splitlines()
    if DIRECTORY not in "\n".join(lines):
        return
    start = next(i for i, l in enumerate(lines) if l.startswith(DIRECTORY)) + 1
    rules = next((i for i, l in enumerate(lines) if l.startswith("## ")), start)  # lines above the first heading are new too
    keep, moved, unsorted = [], {}, []
    for i, l in enumerate(lines):
        if (rules <= i < start) or not l.startswith("- ") or any(f"(<{d}/" in l for d in NOTE_DIRS):
            keep.append(l)
            continue
        hit = next((n for n in notes if any(plain(k) in plain(l) for k in words[n])), None)
        if hit:
            moved.setdefault(hit, []).append(re.sub(r"\]\(([^)#/<]+\.md)\)", r"](../\1)", l))
        else:
            keep.append(l)
            unsorted.append(l[:60])
    if moved:
        import shutil, time
        old = os.path.join(MEMORY, "Old", time.strftime("%y%m%d_%H%M") + "_before_sweep")
        os.makedirs(old, exist_ok=True)
        shutil.copy2(idx, os.path.join(old, "MEMORY.md"))
        for n, ls in moved.items():
            with open(os.path.join(MEMORY, n), "a", encoding="utf-8") as f:
                f.write("\n".join(ls) + "\n")
        open(idx, "w", encoding="utf-8").write("\n".join(keep) + "\n")
        say("FIXED", f"memory sweep moved {sum(map(len, moved.values()))} line(s): " + ", ".join(f"{n} {len(ls)}" for n, ls in moved.items()))
    if unsorted:
        say("WARN", f"memory sweep: {len(unsorted)} new line(s) match no note, sort by hand: {unsorted}")


# 1. Skills: folder name = frontmatter name = plugin line = .agents link.
folders = {}
for g in sorted(os.listdir(SKILLS)):
    gd = os.path.join(SKILLS, g)
    if not os.path.isdir(gd) or g in SKIP:
        continue
    for n in sorted(os.listdir(gd)):
        if os.path.isfile(os.path.join(gd, n, "SKILL.md")):
            folders[n] = g
bad = []
for n, g in folders.items():
    head = open(os.path.join(SKILLS, g, n, "SKILL.md"), encoding="utf-8").read(3000)
    m = re.search(r"(?m)^name:\s*\"?([^\"\n]+?)\"?\s*$", head)
    if not m or m.group(1) != n:
        bad.append(f"{n} (name: {m.group(1) if m else 'missing'})")
    if n.startswith("llllloc-") or n == "llllloc":
        bad.append(f"{n} (old name)")
say("FAIL" if bad else "PASS", f"{len(folders)} skills, folder and name match" + (": " + ", ".join(bad) if bad else ""))

# 1b. Size guard (13 Dec 2026, his ok): every SKILL.md under 16,500 characters, a warning from 15,500.
sizes = {n: len(open(os.path.join(SKILLS, g, n, "SKILL.md"), encoding="utf-8").read()) for n, g in folders.items()}
over = sorted(f"{n} {c:,}" for n, c in sizes.items() if c > 16500)
near = sorted(f"{n} {c:,}" for n, c in sizes.items() if 15500 < c <= 16500)
say("FAIL" if over else "WARN" if near else "PASS", "SKILL.md sizes under 16,500"
    + (f", over: {', '.join(over)}" if over else "") + (f", near the cap: {', '.join(near)}" if near else ""))

mp = json.load(open(os.path.join(BRAIN, ".claude-plugin/marketplace.json")))
listed = {os.path.basename(p.rstrip("/")) for p in mp["plugins"][0].get("skills", [])}
missing, extra = sorted(set(folders) - listed), sorted(listed - set(folders))
say("FAIL" if missing or extra else "PASS", f"plugin lists {len(listed)} skills"
    + (f", missing {missing}" if missing else "") + (f", no folder for {extra}" if extra else ""))

ag = os.path.join(BRAIN, ".agents/skills")
links = set(os.listdir(ag)) if os.path.isdir(ag) else set()  # a copy from Drive has no links until setup_mac.py runs
broken = sorted(l for l in links if not os.path.isfile(os.path.join(ag, l, "SKILL.md")))
nolink = sorted(set(folders) - links)
say("FAIL" if broken or nolink else "PASS", f".agents/skills has {len(links)} links"
    + (f", broken {broken}" if broken else "") + (f", missing {len(nolink)}: run setup_mac.py" if nolink else ""))

dead = []
for g in {g for g in folders.values()}:
    for n in [n for n, gg in folders.items() if gg == g]:
        for dp, dn, fn in os.walk(os.path.join(SKILLS, g, n)):
            dn[:] = [d for d in dn if d not in SKIP]
            for f in fn:
                if f.endswith(".md"):
                    text = open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read()
                    for rel in set(re.findall(r"(?<![\w.])((?:\.\./)+[\w./-]+\.\w+)", text)):
                        if not os.path.exists(os.path.normpath(os.path.join(dp, rel))):
                            dead.append(f"{n}/{os.path.relpath(os.path.join(dp, f), os.path.join(SKILLS, g, n))}: {rel}")
say("WARN" if dead else "PASS", f"links that leave a skill folder: {len(dead)} dead" + "".join(f"\n      {x}" for x in dead[:8]))

# 2. AGENTS.md carries the core rule word for word (other AIs never follow @ imports).
core = open(os.path.join(BRAIN, "llllloc/0_Core rule/Core Rule.md"), encoding="utf-8").read().strip()
ap = os.path.join(BRAIN, "AGENTS.md")
agents = open(ap, encoding="utf-8").read()
m = re.search(r"(<!-- CORE RULE COPY START[^\n]*-->\n)(.*?)(\n<!-- CORE RULE COPY END -->)", agents, re.S)
if not m:
    say("FAIL", "AGENTS.md has no core rule copy markers")
elif m.group(2).strip() == core:
    say("PASS", "AGENTS.md core rule copy matches Core Rule.md")
else:
    open(ap, "w", encoding="utf-8").write(agents[:m.start(2)] + core + agents[m.end(2):])
    say("FIXED", "AGENTS.md core rule copy updated from Core Rule.md")
size = len(open(ap, "rb").read()) + len(open(os.path.join(BRAIN, "CLAUDE.md"), "rb").read())
say("WARN" if size > 28000 else "PASS", f"AGENTS.md + CLAUDE.md = {size:,} bytes (Codex reads 32 KiB)")
if open(os.path.join(BRAIN, "CLAUDE.md")).read().strip() != "@AGENTS.md":
    say("WARN", "CLAUDE.md should hold only @AGENTS.md, or Claude reads the core rule twice")

# 3. Memory: inside the brain, under the load limit, every index link real, no keys.
idx = os.path.join(MEMORY, "MEMORY.md")
if not os.path.isfile(idx):
    say("FAIL", "llllloc/9_Memory/MEMORY.md is missing")
else:
    if "--sweep" in sys.argv:
        sweep_memory(idx)
    raw = open(idx, "rb").read()
    lines, kb = raw.count(b"\n") + 1, len(raw)
    split = os.path.isfile(os.path.join(MEMORY, "_Keywords.json"))  # a Mac or copy without the notes split keeps the old line
    kind = "FAIL" if lines > 200 or kb > 25000 else "WARN" if (lines > 60 or kb > 8000 if split else lines > 180 or kb > 22500) else "PASS"
    say(kind, f"MEMORY.md {lines} lines, {kb:,} bytes (keep under 60 lines and 8,000 bytes; Claude loads 200 lines or 25,000)"
        + ((": run brain_check.py --sweep, it moves client and program lines to their notes" if split else ": trim it") if kind != "PASS" else ""))
    memory_links(idx)
    key = re.compile(r"(sk-ant-[A-Za-z0-9_-]{20,}|sk-proj-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AIza[0-9A-Za-z_-]{35}|xox[bp]-[0-9A-Za-z-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY)")
    hits = []
    for dp, dn, fn in os.walk(MEMORY):
        for f in fn:
            if f.endswith(".md") and key.search(open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read()):
                hits.append(f)
    say("FAIL" if hits else "PASS", "memory holds no key or token" + (f": {hits}" if hits else ""))

# 3b. Lint the notes (Karpathy LLM wiki report, proposal 1, his go 6 Dec 2026): dead [[links]] in memory,
# repeated lines inside a research cache file, old cache lines in files nobody touched lately. Reports only.
if os.path.isdir(MEMORY):
    have = {f[:-3] for f in os.listdir(MEMORY) if f.endswith(".md")}
    wiki = sorted({w for f in os.listdir(MEMORY) if f.endswith(".md")
                   for w in re.findall(r"\[\[([^\]|#]+)", open(os.path.join(MEMORY, f), encoding="utf-8", errors="ignore").read())
                   if w.strip() not in have})
    say("WARN" if wiki else "PASS", f"memory [[links]]: {len(wiki)} point to no note" + (f" {wiki[:5]}" if wiki else ""))
import time
now = time.time()
for cache, days in ((os.path.join(BRAIN, "llllloc/5_Research cache"), 60), (os.path.join(BRAIN, "llllloc_workflow/2_Research cache"), 14)):
    dup, old = [], []
    for dp, dn, fn in os.walk(cache):
        dn[:] = [d for d in dn if d not in SKIP and d not in ("deep research", "perplexity")]
        for f in fn:
            if not f.endswith(".md"):
                continue
            p = os.path.join(dp, f)
            rows = [l.strip() for l in open(p, encoding="utf-8", errors="ignore") if re.match(r"\d{4}-\d\d-\d\d \|", l)]
            if len(rows) != len(set(rows)):
                dup.append(os.path.relpath(p, cache))
            stale = [r for r in rows if now - time.mktime(time.strptime(r[:10], "%Y-%m-%d")) > days * 86400]
            if stale and now - os.path.getmtime(p) > days * 86400:
                old.append(f"{os.path.relpath(p, cache)} ({len(stale)})")
    name = os.path.basename(cache)
    say("WARN" if dup else "PASS", f"{name}: {len(dup)} file(s) repeat a line" + (f" {dup[:5]}" if dup else ""))
    say("WARN" if old else "PASS", f"{name}: {len(old)} untouched file(s) with lines older than {days} days, re-check before use"
        + (f" {old[:5]}" if old else ""))

# 4. Settings and hooks: memory folder; the hooks ride in the plugin entry, never also in a settings file (6 Nov 2026).
s = {}
for sp in (".claude/settings.json", ".claude/settings.local.json"):  # local wins; setup_mac.py writes it per Mac
    if os.path.isfile(os.path.join(BRAIN, sp)):
        s.update(json.load(open(os.path.join(BRAIN, sp))))
amd = os.path.expanduser(s.get("autoMemoryDirectory", ""))
say("PASS" if os.path.realpath(amd) == os.path.realpath(MEMORY) else "FAIL", f"autoMemoryDirectory = {s.get('autoMemoryDirectory')}"
    + ("" if os.path.realpath(amd) == os.path.realpath(MEMORY) else ": run setup_mac.py"))
hooks = json.dumps(mp["plugins"][0].get("hooks", {}))
for word, what in [("router-echo", "router hook (router-echo, names llllloc:router in llllloc_hooks.py)"), ("git-pull", "session start pulls from GitHub"),
                   ("core-rule", "session start prints the core rule outside the brain"), ("delete-guard", "delete guard"),
                   ("research-guard", "research guard"), ("stop-check", "stop check"), ("impeccable_hook", "impeccable hook")]:
    say("PASS" if word in hooks else "FAIL", f"plugin hook: {what}")
twice = []
for sp in [os.path.join(BRAIN, ".claude/settings.json"), os.path.join(BRAIN, ".claude/settings.local.json"),
           os.path.expanduser("~/.claude/settings.json")]:
    if os.path.isfile(sp) and re.search(r"llllloc_hooks\.py|impeccable_hook\.py|llllloc:router", json.dumps(json.load(open(sp)).get("hooks", {}))):
        twice.append(sp)
say("FAIL" if twice else "PASS", "no llllloc hook also in a settings file" + (f" (fires twice): {twice}" if twice else ""))
if os.path.isdir(os.path.join(BRAIN, ".git")):  # his copy: Fable advisor in every session (23 Nov 2026)
    us = os.path.expanduser("~/.claude/settings.json")
    adv = json.load(open(us)).get("advisorModel") if os.path.isfile(us) else None
    say("PASS" if adv else "WARN", f"advisor = {adv or 'off'}" + ("" if adv else ": run setup_mac.py, or /advisor fable"))

# 5. Old names left in live rule files (history files are skipped).
old = re.compile(r"anthropic-skills:llllloc|(?<![\w/.-])llllloc-(?:task|tool|project|references)-[a-z-]+")
found = []
for root in ["llllloc/0_Core rule", "llllloc/2_Skills", "llllloc/3_Project maps", "llllloc/7_Templates"]:  # memory notes keep their history
    for dp, dn, fn in os.walk(os.path.join(BRAIN, root)):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            if f.endswith((".md", ".py")) and f not in ("NOTES.md", "brain_check.py"):
                text = open(os.path.join(dp, f), encoding="utf-8", errors="ignore").read()
                for mm in old.finditer(text):
                    line = text[text.rfind("\n", 0, mm.start()) + 1:text.find("\n", mm.end())]
                    if mm.group(0) != "llllloc-tool-rea" and "Never pick" not in line:  # history and the router's own ban
                        found.append(f"{os.path.relpath(os.path.join(dp, f), BRAIN)}: {mm.group(0)}")
say("WARN" if found else "PASS", f"old skill names left: {len(found)}" + ("".join(f"\n      {x}" for x in found[:8])))

# 5b. Fixed Mac paths: rules and scripts write ~/ or find the brain from their own file, so any Mac works (6 Nov 2026).
fixed = re.compile(r"/Users/(?!Shared/|you/|guest/)[A-Za-z0-9._-]+/")
hits = []
for root in ["AGENTS.md", "README.md", "SETUP.md", "RESTORE.md", ".claude-plugin", "llllloc"]:
    top = os.path.join(BRAIN, root)
    walk = [(os.path.dirname(top), [], [os.path.basename(top)])] if os.path.isfile(top) else os.walk(top)
    for dp, dn, fn in walk:
        dn[:] = [d for d in dn if d not in SKIP]
        for f in fn:
            if f.endswith((".md", ".py", ".json", ".sh", ".command", ".txt", ".js")) and f != "brain_check.py":
                p = os.path.join(dp, f)
                if os.path.isdir(os.path.join(BRAIN, ".git")) and subprocess.run(["git", "-C", BRAIN, "check-ignore", "-q", p]).returncode == 0:
                    continue
                if fixed.search(open(p, encoding="utf-8", errors="ignore").read()):
                    hits.append(os.path.relpath(p, BRAIN))
say("FAIL" if hits else "PASS", f"files with a fixed /Users/<name>/ path: {len(hits)}" + "".join(f"\n      {x}" for x in hits[:8]))

# 6. Git: the files that must travel are not ignored, and GitHub is in step.
if not os.path.isdir(os.path.join(BRAIN, ".git")):  # a copy from the Drive template (7 Nov 2026)
    say("PASS", "local copy with no GitHub link: git checks skipped")
    print(f"\n{'ALL GOOD' if not fails else f'{fails} FAIL'}")
    sys.exit(1 if fails else 0)
skipped = [l for l in git("ls-files", "--others", "--ignored", "--exclude-standard", "--", "llllloc/2_Skills").splitlines()
           if not re.search(r"/(Old|_DELETE|OLD VERSIONS|__pycache__|node_modules)/|\.skill$|\.zip$|\.DS_Store$", l)]
say("FAIL" if skipped else "PASS", f"skill files git skips: {len(skipped)}" + ("".join(f"\n      {x}" for x in skipped[:8])))
# A git mv into a _DELETE folder keeps the file tracked (7 Nov 2026): _DELETE never leaves the Mac.
leaked = [l for l in git("ls-files").splitlines() if "/_DELETE/" in "/" + l]
say("FAIL" if leaked else "PASS", f"_DELETE files on GitHub: {len(leaked)}" + ("".join(f"\n      {x}" for x in leaked[:8]))
    + (": git rm --cached is blocked, use git update-index --force-remove" if leaked else ""))
# GitHub holds only the plugin (6 Nov 2026, his words): these must go online...
for p in [".claude-plugin/marketplace.json", "AGENTS.md", "llllloc/0_Core rule/Core Rule.md", "llllloc/0_Core rule/hooks/llllloc_hooks.py"]:
    ignored = subprocess.run(["git", "-C", BRAIN, "check-ignore", "-q", p]).returncode == 0
    say("FAIL" if ignored else "PASS", f"git keeps {p}" if not ignored else f".gitignore hides {p}")
# ...and these must stay on the Mac.
for p in ["llllloc/9_Memory/MEMORY.md", "llllloc/3_Project maps/Project map_Code.md", "llllloc_workflow/1_Lessons/Your words.md", ".claude/settings.json"]:
    ignored = subprocess.run(["git", "-C", BRAIN, "check-ignore", "-q", p]).returncode == 0
    say("PASS" if ignored else "FAIL", f"stays on the Mac: {p}" if ignored else f"would go to GitHub: {p}")
git("fetch", "-q", "origin")
ahead_behind = git("rev-list", "--left-right", "--count", "HEAD...origin/main").split()
dirty = len([l for l in git("status", "--porcelain").splitlines() if l and not l.endswith(".obsidian/")])
if len(ahead_behind) == 2:
    a, b = ahead_behind
    say("PASS" if a == b == "0" and not dirty else "WARN",
        f"GitHub: {a} commits to push, {b} to pull, {dirty} unsaved files" + ("" if a == b == "0" and not dirty else ": `end` saves and pushes"))

print(f"\n{'ALL GOOD' if not fails else f'{fails} FAIL'}")
sys.exit(1 if fails else 0)

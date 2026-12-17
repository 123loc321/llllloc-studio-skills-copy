#!/usr/bin/env python3
"""Brain folder scan (14 Dec 2026). Read only: moves nothing, deletes nothing.
Usage: python3 -I brain_scan.py <out.tsv> [--active "<plan folder name>" ...]
Builds a manifest of what could leave ~/Desktop/Claude, one row per item with a class, a verdict and the evidence.
Method (research 14 Dec 2026): judge by references, never by dates (APFS access times are unreliable); an orphan is a
candidate, never an automatic delete; history folders keep their notes; every row carries its reason.
Verdicts: SAFE (nothing live names it), WAIT (a job still works there), HIS CALL (he may want it), KEEP."""
import os, re, sys, time
B = os.path.expanduser("~/Desktop/Claude")
H = os.path.expanduser("~")
NOW = time.time()
ROOT_OK = {"AGENTS.md", "CLAUDE.md", "README.md", "SETUP.md", "RESTORE.md", "setup.command", ".gitignore", ".DS_Store",
           ".claude", ".claude-plugin", ".agents", ".git", ".obsidian", "llllloc", "llllloc_workflow", ".gitattributes"}
HEAVY_DIRS = {"venv", ".venv", "env", "node_modules", "target", "__pycache__", ".build", "build", "DerivedData"}
MEDIA = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".wav", ".aif", ".aiff", ".mp3", ".flac", ".m4a", ".png", ".jpg", ".jpeg",
         ".tif", ".tiff", ".exr", ".psd", ".zip", ".tgz", ".gz", ".dmg", ".pkg", ".safetensors", ".bin", ".pt", ".onnx", ".npy", ".npz"}
TEXT = {".md", ".py", ".sh", ".command", ".json", ".jsonl", ".txt", ".toml", ".yaml", ".yml", ".js", ".ts", ".html", ".css", ".plist", ".csv", ".tsv", ""}

def size(p):
    if os.path.isfile(p) or os.path.islink(p):
        try: return os.lstat(p).st_blocks * 512
        except OSError: return 0
    t = 0
    for d, ds, fs in os.walk(p):
        for f in fs:
            try: t += os.lstat(os.path.join(d, f)).st_blocks * 512
            except OSError: pass
    return t

def newest(p):
    m = os.lstat(p).st_mtime
    if os.path.isdir(p):
        for d, ds, fs in os.walk(p):
            for f in fs[:200]:
                try: m = max(m, os.lstat(os.path.join(d, f)).st_mtime)
                except OSError: pass
    return m

def live_text():
    """Everything a live file says: the brain minus _DELETE, Old, .git and plan payloads, plus his scheduled tasks and Claude settings."""
    parts = []
    roots = [B, f"{H}/.claude/scheduled-tasks", f"{H}/.claude.json", f"{H}/Library/Application Support/Claude/claude_desktop_config.json"]
    for r in roots:
        if os.path.isfile(r):
            try: parts.append(open(r, errors="ignore").read(3_000_000))
            except OSError: pass
            continue
        for d, ds, fs in os.walk(r):
            ds[:] = [x for x in ds if x not in {"_DELETE", "Old", ".git", "work", "lanes"} | HEAVY_DIRS]
            for f in fs:
                if os.path.splitext(f)[1].lower() in TEXT and not f.startswith(("brain_scan", "unused_tools")):  # its own lists name everything
                    p = os.path.join(d, f)
                    try:
                        if os.path.getsize(p) < 3_000_000: parts.append(open(p, errors="ignore").read())
                    except OSError: pass
    return "\n".join(parts).lower()

def named(blob, p):
    """Is this item named by any live file? Match its path below the brain, else its own name when that name is distinctive."""
    rel = os.path.relpath(p, B).lower()
    base = os.path.basename(p).lower()
    if re.search(r"(?<![\w.-])" + re.escape(rel) + r"(?![\w-])", blob): return "path"
    stem = os.path.splitext(base)[0]
    if len(stem) >= 8 and not re.fullmatch(r"[\d_\-. ]+", stem) and base in blob: return "name"
    return ""

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "brain_scan.tsv"
    active = [a for i, a in enumerate(sys.argv) if i > 1 and sys.argv[i - 1] == "--active"]
    checked = "--sessions-checked" in sys.argv  # without it nobody looked at running sessions: plan payloads stay CHECK SESSIONS
    blob = live_text()
    rows = []
    def add(cls, verdict, p, why):
        rows.append((verdict, cls, round(size(p) / 1e9, 3), os.path.relpath(p, B), why))
    # 1. root: loose files break his house rule (every file in a named folder)
    for f in sorted(os.listdir(B)):
        if f in ROOT_OK: continue
        p = f"{B}/{f}"; n = named(blob, p); age = (NOW - newest(p)) / 86400
        add("loose at the top", "HIS CALL" if n else ("SAFE" if age > 1 else "WAIT"), p, f"named by a live file ({n})" if n else f"nothing names it, last changed {age:.0f} days ago")
    # 2. _DELETE bins: their items were already put aside as unwanted
    for d, ds, fs in os.walk(B):
        ds[:] = [x for x in ds if x != ".git"]
        if os.path.basename(d) != "_DELETE": continue
        for item in sorted(os.listdir(d)):
            p = f"{d}/{item}"; n = named(blob, p)
            in_plan = "/3_Plans/" in p and any(a in p for a in active)
            fresh = (NOW - newest(p)) < 2 * 86400  # put aside in the last 2 days: a running job may still pull it back
            in_plan = in_plan or fresh
            add("_DELETE bin", "WAIT" if in_plan else ("HIS CALL" if n else "SAFE"), p,
                ("its plan still runs or it was put aside in the last 2 days" if in_plan else (f"a live file still names it ({n})" if n else f"put aside {(NOW - newest(p)) / 86400:.0f} days ago, nothing names it")))
        ds[:] = []
    # 3. plan folders: keep the notes (history), move the heavy test payload
    plans = f"{B}/llllloc_workflow/3_Plans"
    for plan in sorted(os.listdir(plans)) if os.path.isdir(plans) else []:
        pp = f"{plans}/{plan}"
        if not os.path.isdir(pp): continue
        is_active = any(a in plan for a in active) or (NOW - newest(pp)) < 86400
        n_plan = named(blob, pp)  # a live script or skill still points into this plan
        pv = "WAIT" if is_active else ("HIS CALL" if n_plan else ("SAFE" if checked else "CHECK SESSIONS"))
        pwhy = ("its split still runs or it changed in the last day" if is_active else (f"a live file points into this plan ({n_plan})" if n_plan else ("test scratch of a finished plan; its notes stay" if checked else "look at running sessions first (list_sessions), then rerun with --sessions-checked")))
        for d, ds, fs in os.walk(pp):
            keep = []
            for x in ds:
                if x == "_DELETE": continue  # handled above
                if x in HEAVY_DIRS or x in {"work", "dl", "renders", "frames"}:
                    add("plan test payload", pv, f"{d}/{x}", pwhy)
                else: keep.append(x)
            ds[:] = keep
            for f in fs:
                p = f"{d}/{f}"
                if os.path.splitext(f)[1].lower() in MEDIA and os.path.getsize(p) > 5_000_000:
                    add("plan test media", pv, p, pwhy)
    # 4. big files elsewhere in the brain (skills excluded: git ships them)
    for top in ("llllloc", "llllloc_workflow"):
        for d, ds, fs in os.walk(f"{B}/{top}"):
            ds[:] = [x for x in ds if x not in {"_DELETE", ".git", "3_Plans", "2_Skills"} | HEAVY_DIRS]
            for f in fs:
                p = f"{d}/{f}"
                try: s = os.path.getsize(p)
                except OSError: continue
                if s < 20_000_000: continue
                n = named(blob, p)
                cls = "lesson source video" if "/4_Lessons/" in p and f.startswith("video.") else ("handoff attachment" if "/0_Handoffs/" in p else "big file")
                add(cls, "HIS CALL", p, (f"a live file names it ({n})" if n else "nothing names it") + (", the lesson card keeps its frames and notes" if cls == "lesson source video" else ""))
    rows.sort(key=lambda r: ({"SAFE": 0, "HIS CALL": 1, "CHECK SESSIONS": 2, "WAIT": 3, "KEEP": 4}[r[0]], -r[2]))
    with open(out, "w") as f:
        f.write("verdict\tclass\tGB (du style, nested rows overlap: never add them up)\tpath (below ~/Desktop/Claude)\twhy\n")
        for r in rows: f.write("\t".join(map(str, r)) + "\n")
    tot = {}
    for r in rows: tot[(r[0], r[1])] = tot.get((r[0], r[1]), 0) + r[2]
    for (v, c), g in sorted(tot.items()): print(f"{v}\t{c}\t{g:.2f} GB\t{sum(1 for r in rows if r[0] == v and r[1] == c)} items")

if __name__ == "__main__":
    main()

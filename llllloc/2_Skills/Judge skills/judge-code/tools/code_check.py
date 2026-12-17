#!/usr/bin/env python3
"""judge-code MEASURED checks (contract: Judge skills/judge/tools/judgelib.py).
  python3 -I code_check.py check <project folder | installer | .app | connector binary | https URL> [--ref R] [--spec K=V ...] [--json out.json]
  python3 -I code_check.py selftest
Folder: finds and runs the project's own proof and reports each (CD-01 found, CD-02 tests, CD-03 build, CD-04 lint,
CD-05 syntax, CD-06 check-build.js of a Premiere panel installer, CD-07 gate.sh), then CD-10 secrets, CD-11 gitleaks,
CD-12 invisible bytes, CD-13 installer modes and zip root, CD-30 Cloudflare upload folder. A connector (stdio MCP):
CD-40 every answer is one line of JSON, tools listed, fast; CD-43 no tool lost against --ref. An .app: CD-41 signature.
A URL: CD-20 answers with the password gate (401 and the password form), CD-21 every path is gated.
Read-only on his folders: cargo builds into a temp folder, npm runs only scripts that exist and never installs,
a build or gate.sh that writes runs only on --spec build=1 / instance=<name>. Values of secrets are never printed.
Specs: readonly=1 (no npm, no build), run=0 (static checks only), build=1, lint=1 (cargo clippy), instance=<gate.sh args>,
mcp=<command>, gate=no (a site open on purpose) or gate=access (the email-code lock), client=1 (upload folder needs noindex).
A folder's newest -INSTALLER.zip, or a zip given as target, is unpacked to a temp folder and checked inside (what he receives).
CD-40 times tools/list inside the connector binary, not a call into the running app: that call is the eye pass (CK-04).
cargo builds go to <temp>/judge_code_cargo/ and are kept as a cache: delete that folder to free space.
"""
import argparse, importlib.util, json, os, re, select, shlex, shutil, subprocess, sys, tempfile, time, zipfile
import urllib.error, urllib.request
# the hub's shared contract (Judge skills/judge/tools/judgelib.py), loaded by path: it is a file of the hub skill, not a package
_s = importlib.util.spec_from_file_location("judgelib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "judge", "tools", "judgelib.py"))
J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)

SKIP_DIRS = {".git", "node_modules", "dist", "build", "Old", "_DELETE", ".venv", "venv", "__pycache__", ".next", ".cache",
             "Pods", "DerivedData", ".build", ".svelte-kit", ".astro", "coverage"}
CODE_EXT = (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".htm", ".css", ".json", ".py", ".rs", ".swift",
            ".sh", ".command", ".toml", ".yml", ".yaml", ".xml", ".plist", ".gd", ".vue", ".svelte")
MAX_FILE = 2 * 1024 * 1024
# invisible characters, built from numbers (a typed escape lands on disk as the real byte: plugin build-checklist item 6)
INVISIBLE = {chr(c): n for c, n in ((0xA0, "no-break space"), (0x200B, "zero-width space"), (0x200C, "zero-width non-joiner"),
                                    (0x200D, "zero-width joiner"), (0x2060, "word joiner"), (0xFEFF, "byte order mark"),
                                    (0x2028, "line separator"), (0x2029, "paragraph separator"))}
CONTROL = {chr(c) for c in list(range(0, 9)) + [11, 12] + list(range(14, 32)) + [127]}
# secret shapes (values never printed). Built in pieces so this pushed file trips no secret scanner itself.
SECRET_RULES = [
    ("aws access key", r"\b" + "AK" + r"IA[0-9A-Z]{16}\b"),
    ("private key", "-----BEGIN [A-Z ]*" + "PRIV" + "ATE KEY-----"),
    ("github token", r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_" + r"pat_[A-Za-z0-9_]{40,})"),
    ("slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("anthropic or openai key", r"\bsk-(ant-)?[A-Za-z0-9_-]{24,}"),
    ("google api key", r"\bAI" + r"za[0-9A-Za-z_-]{35}\b"),
    ("stripe live key", r"\b[sr]k_" + r"live_[0-9A-Za-z]{16,}"),
    ("password or key in code", r"""(?i)\b(pass(word|wd)?|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret)\b["']?\s*[:=]\s*["'][^"'\s]{6,}["']"""),
]
PLACEHOLDER = re.compile(r"(?i)example|xxxx|your[_-]|<[^>]*>|\$\{|changeme|dummy|placeholder|fake|sample|redacted|\*\*\*|process\.env|getenv|environ")
SECRET_FILES = re.compile(r"^(\.env(\.[\w-]+)?|id_rsa|id_ed25519|.*\.pem|.*\.p12|.*\.p8|credentials.*\.json|service[-_]account.*\.json)$")
SITE_PASSWORD_FILE = os.path.expanduser("~/.config/llllloc/site-password")


def run(cmd, cwd=None, timeout=900, env=None):
    """J.run with a timeout and a missing program turned into a result, never a crash."""
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "timeout", "", f"stopped after {timeout} s"
    except FileNotFoundError as e:
        return "missing", "", str(e)


def tail(s, n=160):
    s = re.sub(r"\x1b\[[0-9;]*m", "", s or "").strip().splitlines()
    return (" | ".join(s[-3:]))[-n:] if s else ""


def walk(root):
    """Every file under root, skipping caches, dependencies, old builds and trash."""
    if os.path.isfile(root):
        yield root
        return
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith("target") and not x.endswith((".app", ".xcarchive"))]
        for f in files:
            yield os.path.join(d, f)


def read_text(p):
    try:
        if os.path.getsize(p) > MAX_FILE:
            return None
        b = open(p, "rb").read()
    except OSError:
        return None
    if b"\0" in b[:8192]:
        return None
    return b.decode("utf-8", "replace")


def rel(p, root):
    return os.path.relpath(p, root if os.path.isdir(root) else os.path.dirname(root))


# ---------- the project's own proof ----------
def find_projects(root):
    """package.json / Cargo.toml / pyproject / Package.swift at the root or one folder down (a job folder with source/)."""
    out = []
    cands = [root] + sorted(os.path.join(root, d) for d in os.listdir(root)
                            if os.path.isdir(os.path.join(root, d)) and d not in SKIP_DIRS and not d.startswith((".", "_", "target")))
    for d in cands:
        for kind, f in (("npm", "package.json"), ("cargo", "Cargo.toml"), ("python", "pyproject.toml"), ("swift", "Package.swift")):
            if os.path.isfile(os.path.join(d, f)):
                out.append((kind, d))
        if os.path.isdir(os.path.join(d, "tests")) and any(n.startswith("test") and n.endswith(".py") for n in os.listdir(os.path.join(d, "tests"))):
            if ("python", d) not in out:
                out.append(("python", d))
    # a cargo member inside a workspace already found is not run twice
    cargo = [d for k, d in out if k == "cargo"]
    return [(k, d) for k, d in out if not (k == "cargo" and any(d != c and d.startswith(c + os.sep) for c in cargo))][:6]


def proof(r, root, spec):
    projects = find_projects(root)
    gates = [p for p in walk(root) if os.path.basename(p) == "gate.sh"][:3]
    cb = find_check_build(root)
    found = [f"{k} in {rel(d, root) or '.'}" for k, d in projects] + [f"gate.sh {rel(g, root)}" for g in gates] + (["check-build.js"] if cb else [])
    r.add("CD-01", None if not found else False, ", ".join(found) or "no test, build or gate found", "a proof exists",
          "nothing can prove this works: the run in the eye pass must prove it")
    tests, builds, lints = [], [], []
    ro = spec.get("readonly") == "1"
    for kind, d in projects:
        name = rel(d, root) or "."
        if kind == "npm":
            try:
                pkg = json.load(open(os.path.join(d, "package.json")))
            except Exception as e:
                tests.append((name + " package.json", True, f"does not parse: {e}"))
                continue
            sc = pkg.get("scripts", {})
            deps = pkg.get("dependencies", {}) or pkg.get("devDependencies", {})
            if ro:
                tests.append((name + " npm", None, "readonly: npm scripts not run"))
                continue
            if deps and not os.path.isdir(os.path.join(d, "node_modules")):
                tests.append((name + " npm", None, "node_modules missing: npm ci first (the judge never installs)"))
                continue
            t = sc.get("test", "")
            if t and "no test specified" not in t:
                rc, o, e = run(["npm", "test", "--silent"], d)
                tests.append((name + " npm test", None if rc in ("timeout", "missing") else rc != 0, tail(o + e)))
            for s in ("lint", "typecheck", "check"):
                if s in sc:
                    rc, o, e = run(["npm", "run", s, "--silent"], d)
                    lints.append((f"{name} npm run {s}", None if rc in ("timeout", "missing") else rc != 0, tail(o + e)))
            if "build" in sc:
                if spec.get("build") == "1":
                    rc, o, e = run(["npm", "run", "build", "--silent"], d, 1800)
                    builds.append((name + " npm run build", None if rc in ("timeout", "missing") else rc != 0, tail(o + e)))
                else:
                    builds.append((name + " npm run build", None, "not run: it writes the build folder (--spec build=1)"))
        elif kind == "cargo":
            env = dict(os.environ)
            env["CARGO_TARGET_DIR"] = os.path.join(tempfile.gettempdir(), "judge_code_cargo", re.sub(r"\W", "_", os.path.abspath(d))[-80:])
            ws = "[workspace]" in (read_text(os.path.join(d, "Cargo.toml")) or "")
            lock = ["--locked"] if os.path.exists(os.path.join(d, "Cargo.lock")) else []
            rc, o, e = run(["cargo", "test", "-q"] + (["--workspace"] if ws else []) + lock, d, 1800, env)
            m = re.findall(r"test result: \w+\. (\d+) passed; (\d+) failed", o + e)
            passed, failed = sum(int(a) for a, _ in m), sum(int(b) for _, b in m)
            tests.append((name + " cargo test", None if rc in ("timeout", "missing") else rc != 0,
                          f"{passed} passed, {failed} failed" if m else tail(o + e)))
            if spec.get("lint") == "1":
                rc, o, e = run(["cargo", "clippy", "-q"] + (["--workspace"] if ws else []) + lock + ["--", "-D", "warnings"], d, 1800, env)
                lints.append((name + " cargo clippy", None if rc in ("timeout", "missing") else rc != 0, tail(o + e)))
        elif kind == "python":
            rc, _, _ = run([sys.executable, "-m", "pytest", "--version"], d, 60)
            if rc != 0:
                tests.append((name + " pytest", None, "tests found, pytest not installed"))
                continue
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            rc, o, e = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], d, 1800, env)
            tests.append((name + " pytest", None if rc in ("timeout", "missing") or rc == 5 else rc != 0, tail(o + e)))
        elif kind == "swift":
            tests.append((name + " swift", None, "Package.swift found: swift test not run by the judge (slow, writes .build)"))
    for cid, rows, bar, why in (("CD-02", tests, "every test passes", "the project's own tests fail"),
                                ("CD-03", builds, "the build passes", "the build fails"),
                                ("CD-04", lints, "lint passes", "lint or type check fails")):
        if rows:
            vs = [v for _, v, _ in rows]
            verdict = True if True in vs else (None if None in vs else False)
            r.add(cid, verdict, "; ".join(f"{n}: {'FAIL' if v else 'UNKNOWN' if v is None else 'ok'} {x}".strip() for n, v, x in rows)[:700], bar, why)
    check_build(r, root, cb)
    gate(r, root, gates, spec)


def find_check_build(root):
    d = os.path.abspath(root if os.path.isdir(root) else os.path.dirname(root))
    for _ in range(6):
        p = os.path.join(d, "_CLAUDE", "Shared", "check-build.js")
        if os.path.isfile(p):
            return p
        d = os.path.dirname(d)
    return None


def check_build(r, root, cb):
    """The Premiere panel release gate, on ONE installer (never --all: other panels' faults are not this job's)."""
    if not cb:
        return
    base = os.path.basename(os.path.normpath(root))
    if base.endswith("-INSTALLER") or base.endswith(".zip"):
        pkg = root
    else:
        c = [os.path.join(root, n) for n in os.listdir(root) if re.search(r"-INSTALLER(\.zip)?$", n)] if os.path.isdir(root) else []
        pkg = max(c, key=os.path.getmtime) if c else None
    if not pkg:
        r.add("CD-06", None, "no -INSTALLER folder or zip here", "check-build.js passes", "the panel gate needs a built installer")
        return
    rc, o, e = run(["node", cb, pkg], os.path.dirname(cb), 600)
    bad = [l.strip() for l in re.sub(r"\x1b\[[0-9;]*m", "", o + e).splitlines() if l.strip().startswith("x ")]
    r.add("CD-06", None if rc in ("timeout", "missing") else rc != 0, f"{os.path.basename(pkg)}: exit {rc}" + (f", {'; '.join(bad[:4])}" if bad else ""),
          "exit 0", "the panel release gate says do not ship")


def gate(r, root, gates, spec):
    """task-rust-app gate.sh: needs the running instance; it builds into the project, so only on --spec instance=."""
    if not gates:
        return
    if "instance" not in spec or spec.get("readonly") == "1":
        r.add("CD-07", None, f"{len(gates)} gate.sh found, not run", "exit 0", "gate.sh needs the running instance: --spec instance=<name> --final")
        return
    rc, o, e = run(["bash", gates[0]] + shlex.split(spec["instance"]), os.path.dirname(gates[0]), 900)
    r.add("CD-07", None if rc in (2, "timeout", "missing") else rc != 0, f"exit {rc} {tail(o + e)}", "exit 0",
          "instance not running" if rc == 2 else "the app's own gate fails")


# ---------- static checks on every file ----------
def syntax(r, root):
    bad, n = [], 0
    tmp = tempfile.mkdtemp(prefix="judge_code_syn_")
    node = shutil.which("node")
    for p in walk(root):
        ext = os.path.splitext(p)[1].lower()
        if ext not in (".js", ".mjs", ".cjs", ".html", ".htm", ".py", ".json", ".plist", ".sh", ".command", ".xml") or n > 600:
            continue
        name = os.path.basename(p)
        if ext == ".json" and (name.startswith(("tsconfig", "jsconfig")) or ".vscode" in p):
            continue
        txt = read_text(p)
        if txt is None and ext != ".plist":
            continue
        n += 1
        if ext in (".js", ".mjs", ".cjs") and node:
            if p.endswith(".min.js"):
                continue
            rc, _, e = run([node, "--check", p], timeout=60)
            if rc not in (0, "timeout"):
                bad.append(f"{rel(p, root)}: {tail(e, 100)}")
        elif ext in (".html", ".htm") and node:
            for i, (attrs, body) in enumerate(re.findall(r"<script\b([^>]*)>(.*?)</script>", txt, re.S | re.I)):
                if "src=" in attrs.lower() or not body.strip():
                    continue
                if re.search(r"type=[\"']?(application/(ld\+)?json|importmap)", attrs, re.I):
                    try:
                        json.loads(body)
                    except ValueError as e:
                        bad.append(f"{rel(p, root)} script {i + 1}: JSON {e}")
                    continue
                if re.search(r"type=[\"']?text/(template|x-)", attrs, re.I):
                    continue
                f = os.path.join(tmp, f"s{n}_{i}" + (".mjs" if "module" in attrs.lower() else ".js"))
                open(f, "w").write(body)
                rc, _, e = run([node, "--check", f], timeout=60)
                if rc not in (0, "timeout"):
                    bad.append(f"{rel(p, root)} script {i + 1}: {tail(e, 100)}")
        elif ext == ".py":
            try:
                compile(txt, p, "exec")
            except SyntaxError as e:
                bad.append(f"{rel(p, root)}:{e.lineno}: {e.msg}")
        elif ext == ".json":
            try:
                json.loads(txt)
            except ValueError as e:
                bad.append(f"{rel(p, root)}: JSON {e}")
        elif ext in (".plist", ".xml") and (ext == ".plist" or name.lower() in ("manifest.xml", "info.xml")):
            import plistlib, xml.etree.ElementTree as ET
            try:
                plistlib.load(open(p, "rb")) if ext == ".plist" else ET.parse(p)
            except Exception as e:
                bad.append(f"{rel(p, root)}: {str(e)[:80]}")
        elif ext in (".sh", ".command"):
            sh = "zsh" if txt.startswith("#!") and "zsh" in txt.splitlines()[0] else "bash"
            rc, _, e = run([sh, "-n", p], timeout=30)
            if rc not in (0, "timeout", "missing"):
                bad.append(f"{rel(p, root)}: {tail(e, 100)}")
    shutil.rmtree(tmp, ignore_errors=True)
    if n:
        r.add("CD-05", bool(bad), f"{len(bad)} of {n} files" + (": " + "; ".join(bad[:5]) if bad else ""), "0 syntax errors",
              "a file does not even parse: it cannot run")


def secrets(r, root):
    pw = None
    try:
        pw = open(SITE_PASSWORD_FILE).read().strip() or None
    except OSError:
        pass
    rules = [(n, re.compile(x)) for n, x in SECRET_RULES]
    hits, files = [], 0
    ignored = read_text(os.path.join(root, ".gitignore")) or "" if os.path.isdir(root) else ""
    for p in walk(root):
        name = os.path.basename(p)
        if SECRET_FILES.match(name) and not name.endswith((".example", ".sample", ".template")) and name not in ignored:
            hits.append(f"{rel(p, root)}: key file in the folder")
        if not p.lower().endswith(CODE_EXT + (".md", ".txt", ".env", ".cfg", ".ini", ".conf", ".cmd", ".bat")) and not name.startswith(".env"):
            continue
        txt = read_text(p)
        if txt is None:
            continue
        files += 1
        for i, line in enumerate(txt.splitlines(), 1):
            if len(line) > 4000 or "judge:allow-secret" in line:
                continue
            if pw and len(pw) >= 4 and pw in line:
                hits.append(f"{rel(p, root)}:{i}: the shared site password")
            for n, rx in rules:
                m = rx.search(line)
                if m and not PLACEHOLDER.search(m.group(0)):
                    hits.append(f"{rel(p, root)}:{i}: {n}")
                    break
    r.add("CD-10", True if hits else (None if not files else False), f"{len(hits)} found in {files} files" + (": " + "; ".join(hits[:6]) if hits else ""), "0",
          "a key, token or password sits in the folder: move it to the Keychain or a Pages secret")
    gl = shutil.which("gitleaks")
    if not gl:
        r.add("CD-11", None, "gitleaks not installed", "0 leaks", "the second secrets scan could not run (brew install gitleaks)")
        return
    out = os.path.join(tempfile.mkdtemp(prefix="judge_code_gl_"), "gl.json")
    rc, o, e = run([gl, "dir", root, "--no-banner", "--redact", "--report-format", "json", "--report-path", out, "--exit-code", "3"], timeout=600)
    if rc not in (0, 3):
        r.add("CD-11", None, f"gitleaks exit {rc}", "0 leaks", tail(e))
        return
    try:
        leaks = json.load(open(out)) or []
    except Exception:
        leaks = []
    keep = [l for l in leaks if not any(f"{os.sep}{s}{os.sep}" in os.sep + l.get("File", "") for s in SKIP_DIRS)
            and not re.search(r"(^|/)target[^/]*/", l.get("File", ""))]
    r.add("CD-11", bool(keep), f"{len(keep)} leaks" + (": " + "; ".join(f"{rel(l['File'], root)}:{l.get('StartLine')}: {l.get('RuleID')}" for l in keep[:5]) if keep else ""),
          "0 leaks", "gitleaks found a secret (value redacted)")


def invisible(r, root):
    hits, n = [], 0
    for p in walk(root):
        if not p.lower().endswith(CODE_EXT) or p.lower().endswith((".json", ".xml", ".plist")):
            continue
        txt = read_text(p)
        if txt is None:
            continue
        n += 1
        for i, line in enumerate(txt.splitlines(), 1):
            for ch in line:
                if ch in INVISIBLE or ch in CONTROL:
                    hits.append(f"{rel(p, root)}:{i}: {INVISIBLE.get(ch, 'control byte %d' % ord(ch))}")
                    break
            if len(hits) > 20:
                break
    if n:
        r.add("CD-12", bool(hits), f"{len(hits)} lines in {n} code files" + (": " + "; ".join(hits[:5]) if hits else ""), "0",
              "an invisible or control character in code: a NUL in a regex broke a build before (17 Sep 2026)")


def installer(r, root):
    bad, seen = [], 0
    for p in walk(root):
        if p.endswith(".command") or (p.endswith(".sh") and "-INSTALLER" in p):
            seen += 1
            if not os.access(p, os.X_OK):
                bad.append(f"{rel(p, root)}: not executable (chmod 755)")
        if p.endswith(".zip") and "-INSTALLER" in os.path.basename(p):
            seen += 1
            try:
                z = zipfile.ZipFile(p)
                tops = {n.split("/")[0] for n in z.namelist() if n.strip("/") and not n.startswith("__MACOSX")}
                want = os.path.basename(p)[:-4]
                if tops != {want}:
                    bad.append(f"{rel(p, root)}: root folder {sorted(tops)[:3]} is not {want}/")
                for i in z.infolist():
                    if i.filename.endswith(".command") and not (i.external_attr >> 16) & 0o111:
                        bad.append(f"{rel(p, root)}: {i.filename} not executable inside the zip")
            except zipfile.BadZipFile:
                bad.append(f"{rel(p, root)}: not a zip")
    if seen:
        r.add("CD-13", bool(bad), f"{len(bad)} faults in {seen} installer files" + (": " + "; ".join(bad[:5]) if bad else ""), "0",
              "the installer will not open for him: a double-click needs mode 755 and one root folder named like the zip")


def upload_folder(r, root, spec):
    """task-web-publish step 1: index.html and _worker.js at the top, 25 MB per file, 20,000 files, noindex on client work."""
    if not os.path.isdir(root) or not (os.path.exists(os.path.join(root, "_worker.js")) or "WEB_Cloudflare" in os.path.basename(root)):
        return
    faults, n = [], 0
    for d, _, files in os.walk(root):
        for f in files:
            n += 1
            if os.path.getsize(os.path.join(d, f)) > 25 * 1024 * 1024:
                faults.append(f"{rel(os.path.join(d, f), root)} over 25 MB")
    if not os.path.exists(os.path.join(root, "index.html")):
        faults.append("no index.html at the top")
    if not os.path.exists(os.path.join(root, "_worker.js")) and spec.get("gate") not in ("no", "access"):
        faults.append("no _worker.js: the site would go up with no password gate")
    if n > 20000:
        faults.append(f"{n} files, over 20,000")
    if spec.get("client") == "1" and 'name="robots" content="noindex' not in (read_text(os.path.join(root, "index.html")) or ""):
        faults.append("client work with no noindex meta")
    r.add("CD-30", bool(faults), f"{n} files" + (": " + "; ".join(faults[:5]) if faults else ""), "gate, index, limits",
          "the upload folder breaks a task-web-publish rule")


# ---------- a connector, an app ----------
def read_line(p, timeout, buf):
    """One line from the process, reading in chunks; buf (a list of bytes) keeps what came after the newline."""
    end = time.time() + timeout
    while b"\n" not in buf[0]:
        left = end - time.time()
        if left <= 0 or not select.select([p.stdout], [], [], left)[0]:
            return None
        c = os.read(p.stdout.fileno(), 65536)
        if not c:
            break
        buf[0] += c
    line, _, buf[0] = buf[0].partition(b"\n")
    return line.decode("utf-8", "replace")


def mcp_tools(cmd, timeout=10):
    """Talk stdio MCP: initialize, then tools/list 20 times. Returns (fault or None, tool names, median ms)."""
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError as e:
        return f"does not start: {e}", [], None
    send = lambda o: (p.stdin.write((json.dumps(o) + "\n").encode()), p.stdin.flush())
    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                             "clientInfo": {"name": "judge-code", "version": "1"}}})
        buf = [b""]
        a = read_line(p, timeout, buf)
        if a is None:
            return "no answer to initialize", [], None
        try:
            json.loads(a)
        except ValueError:
            return "the initialize answer is not one line of JSON (MCP stdio: no newlines inside a message)", [], None
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        ms, tools = [], []
        for i in range(20):
            t = time.perf_counter()
            send({"jsonrpc": "2.0", "id": 2 + i, "method": "tools/list"})
            b = read_line(p, timeout, buf)
            ms.append((time.perf_counter() - t) * 1000)
            if b is None:
                return "no answer to tools/list", [], None
            try:
                tools = [x.get("name") for x in json.loads(b)["result"]["tools"]]
            except (ValueError, KeyError, TypeError):
                return "the tools/list answer is split over several lines or is not JSON (MCP stdio: no newlines inside a message)", [], None
        return (None if tools else "lists 0 tools"), tools, sorted(ms)[len(ms) // 2]
    except (BrokenPipeError, OSError) as e:
        return f"stopped talking: {e}", [], None
    finally:
        p.kill()


def mcp_cmd(target, spec):
    if spec.get("mcp"):
        return shlex.split(spec["mcp"])
    if target.endswith(".app") and os.path.isdir(os.path.join(target, "Contents", "MacOS")):
        c = [os.path.join(target, "Contents", "MacOS", n) for n in os.listdir(os.path.join(target, "Contents", "MacOS")) if "mcp" in n.lower()]
        return [c[0]] if c else None
    if os.path.isfile(target) and os.access(target, os.X_OK) and "mcp" in os.path.basename(target).lower():
        return [target]
    return None


def connector(r, target, ref, spec):
    cmd = mcp_cmd(target, spec)
    if not cmd:
        return
    fault, tools, ms = mcp_tools(cmd)
    r.add("CD-40", bool(fault) or (ms is not None and ms > 10), fault or f"{len(tools)} tools, tools/list median {ms:.2f} ms",
          "one JSON line per answer, tools listed, median 10 ms or less", fault or "the connector is slow: his rule asks for super fast")
    rcmd = mcp_cmd(ref, {}) if ref else None
    if rcmd and not fault:
        rfault, rtools, _ = mcp_tools(rcmd)
        lost = sorted(set(rtools) - set(tools))
        r.add("CD-43", None if rfault else bool(lost), f"{len(lost)} tools lost" + (": " + ", ".join(lost[:8]) if lost else ""), "0 lost against the last approved build",
              "a function of the last approved build is gone")


def app_sign(r, target):
    if not target.endswith(".app"):
        return
    if not shutil.which("codesign"):
        r.add("CD-41", None, "codesign missing", "valid", "cannot check the signature off a Mac")
        return
    rc, o, e = run(["codesign", "--verify", "--deep", "--strict", target], timeout=300)
    r.add("CD-41", rc != 0, "valid" if rc == 0 else tail(e), "valid", "the app's signature is broken: macOS may refuse to open it")


# ---------- a live site ----------
def fetch(url, timeout=20):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    op = urllib.request.build_opener(NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "judge-code/1"})
    t = time.time()
    try:
        with op.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(200000).decode("utf-8", "replace"), time.time() - t
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "") if e.headers else ""
        return e.code, loc + " " + e.read(200000).decode("utf-8", "replace"), time.time() - t
    except Exception as e:
        return None, str(e), time.time() - t


def site(r, url, spec):
    open_on_purpose = spec.get("gate") == "no"
    code, body, secs = fetch(url)
    form = bool(re.search(r"type=[\"']?password", body or "", re.I))
    if code is None:
        r.add("CD-20", None, f"no answer: {body[:120]}", "answers", "the site could not be reached (offline here, or down)")
        return
    if spec.get("gate") == "access":
        ok = code in (302, 303, 401, 403) and "cloudflareaccess.com" in (body or "")
        r.add("CD-20", not ok, f"HTTP {code} in {secs:.1f} s", "redirect to the email-code lock", "the email-code lock does not answer")
        return
    if open_on_purpose:
        r.add("CD-20", code != 200, f"HTTP {code} in {secs:.1f} s (open on purpose)", "200", "the open site does not answer")
        return
    why = {200: "the site is open: no password gate (his rule: every published site asks for the password)",
           503: "503: the gate is closed because the SITE_PASSWORD secret is not set"}.get(code, "the site does not answer with the password page")
    r.add("CD-20", not (code == 401 and form), f"HTTP {code}{' with the password form' if form else ''} in {secs:.1f} s", "401 + password form", why)
    if code == 401:
        bad = []
        for path in ("/index.html", "/_worker.js", "/judge-probe-%d.txt" % int(time.time())):
            c, _, _ = fetch(url.rstrip("/") + path)
            if c != 401:
                bad.append(f"{path} -> {c}")
        r.add("CD-21", bool(bad), "every path 401" if not bad else "; ".join(bad), "401 on every path", "a page or file is reachable without the password")


def check(o):
    r = J.Report("code", o.target)
    spec = J.parse_spec(o.spec)
    t = o.target
    if re.match(r"https?://", t):
        site(r, t, spec)
        return r
    t = os.path.abspath(os.path.expanduser(t.rstrip("/")))
    if not os.path.exists(t):
        r.add("CD-00", True, "missing", "exists", "the project, file or app is not there")
        return r
    if t.endswith(".app"):
        connector(r, t, o.ref, spec)
        app_sign(r, t)
        return r
    if t.endswith(".zip"):
        installer(r, t)
        check_build(r, t, find_check_build(t))
        inside(r, t)
        return r
    if os.path.isfile(t):
        connector(r, t, o.ref, spec)
        if not r.checks or not os.access(t, os.X_OK):
            syntax(r, t); secrets(r, t); invisible(r, t)
        return r
    if spec.get("run") != "0":
        proof(r, t, spec)
    else:
        r.add("CD-01", None, "proof not run (run=0)", "a proof ran", "tests, build and gates were skipped on purpose")
    syntax(r, t); secrets(r, t); invisible(r, t); installer(r, t); upload_folder(r, t, spec)
    zips = [os.path.join(t, n) for n in os.listdir(t) if n.endswith("-INSTALLER.zip")]
    if zips:
        inside(r, max(zips, key=os.path.getmtime))
    connector(r, t, o.ref, spec)
    return r


def inside(r, zp):
    """What he receives is the zip: unpack it to a temp folder and run the file checks on what is inside."""
    d = tempfile.mkdtemp(prefix="judge_code_zip_")
    try:
        zipfile.ZipFile(zp).extractall(d)
    except (zipfile.BadZipFile, OSError) as e:
        r.add("CD-13", True, f"{os.path.basename(zp)}: {e}", "opens", "the zip does not open")
        return
    sub = J.Report("code", zp)
    syntax(sub, d); secrets(sub, d); invisible(sub, d)
    for c in sub.checks:
        r.checks.append(dict(c, value=f"inside {os.path.basename(zp)}: {c['value']}"))
    shutil.rmtree(d, ignore_errors=True)


# ---------- selftest: planted faults, each must be caught; clean cases must pass ----------
FAKE_MCP = r'''import sys, json
pretty = sys.argv[1] == "pretty"
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m: continue
    res = {"tools": [{"name": n, "inputSchema": {"type": "object"}} for n in (["a"] if sys.argv[1] == "fewer" else ["a", "b"])]} if m["method"] == "tools/list" else {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": res}, indent=1 if pretty else None) + "\n"); sys.stdout.flush()
'''


def serve(status, other=None):
    import http.server, threading

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            code = status if self.path == "/" or other is None else other
            body = b'<form method="POST"><input name="password" type="password"></form>' if code == 401 else b"<h1>page</h1>"
            self.send_response(code); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)

        def log_message(self, *a):
            pass
    s = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}/"


def selftest():
    d = J.tempdir("code")
    w = lambda p, s, mode=None: (os.makedirs(os.path.dirname(p), exist_ok=True), open(p, "w").write(s), mode and os.chmod(p, mode))
    ns = lambda t, **k: argparse.Namespace(target=t, ref=k.get("ref"), spec=k.get("spec", []), json=None)
    # clean project: a passing node test, a valid page, an executable installer command, a gated upload folder
    good = os.path.join(d, "good")
    w(os.path.join(good, "package.json"), json.dumps({"name": "g", "scripts": {"test": "node test.js"}}))
    w(os.path.join(good, "test.js"), "const assert = require('assert'); assert.strictEqual(1 + 1, 2);\n")
    w(os.path.join(good, "index.html"), "<html><body><script>const a = 1; console.log(a);</script></body></html>\n")
    w(os.path.join(good, "APP-V1-INSTALLER", "Install.command"), "#!/bin/bash\necho ok\n", 0o755)
    up = os.path.join(d, "WEB_Cloudflare")
    w(os.path.join(up, "index.html"), "<html></html>\n"); w(os.path.join(up, "_worker.js"), "export default {};\n")
    # planted faults
    bad = os.path.join(d, "bad")
    w(os.path.join(bad, "package.json"), json.dumps({"name": "b", "scripts": {"test": "node -e \"process.exit(1)\"", "lint": "node -e \"process.exit(2)\""}}))
    w(os.path.join(bad, "broken.js"), "function ( {\n")
    w(os.path.join(bad, "keys.js"), "const k = '" + "AK" + "IA" + "Q3VJ7ZK2M4XW8PLR" + "';\nconst api_key = '" + "r9T2" + "vLq8" + "Zx41" + "';\n")
    w(os.path.join(bad, "rsa.txt"), "-----BEGIN RSA " + "PRIVATE KEY-----\n")
    w(os.path.join(bad, "hidden.js"), "const s = 'a" + chr(0x200B) + "b';\n")
    w(os.path.join(bad, "APP-V2-INSTALLER", "Install.command"), "#!/bin/bash\necho ok\n", 0o644)
    zp = os.path.join(bad, "APP-V3-INSTALLER.zip")
    with zipfile.ZipFile(zp, "w") as z:
        z.writestr("wrong-folder/Install.command", "echo ok\n")
        z.writestr("wrong-folder/conf.js", "const api_key = '" + "Hq7w" + "Pz3k" + "Lm9d" + "';\n")
    w(os.path.join(bad, "gate.sh"), "#!/bin/bash\nexit 1\n", 0o755)
    w(os.path.join(bad, "_CLAUDE", "Shared", "check-build.js"), "console.log('  x StartOn MISSING'); process.exit(1);\n")
    w(os.path.join(bad, "PANEL-V1-INSTALLER", "README.txt"), "panel\n")
    upbad = os.path.join(d, "bad_up", "WEB_Cloudflare")
    w(os.path.join(upbad, "index.html"), "<html></html>\n")
    # fake connectors
    fm = os.path.join(d, "fake_mcp.py"); w(fm, FAKE_MCP)
    wrap = lambda name, mode: (w(os.path.join(d, name), f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -I {shlex.quote(fm)} {mode}\n", 0o755), os.path.join(d, name))[1]
    full, fewer = wrap("full-mcp", "one"), wrap("fewer-mcp", "fewer")
    rlost, rsame = check(ns(fewer, ref=full)), check(ns(full, ref=full))
    one, multi = f"{shlex.quote(sys.executable)} -I {shlex.quote(fm)} one", f"{shlex.quote(sys.executable)} -I {shlex.quote(fm)} pretty"
    rg = check(ns(good)); rb = check(ns(bad, spec=["instance=x"])); ru = check(ns(up)); rub = check(ns(upbad))
    rm1 = check(ns(good, spec=["mcp=" + one, "run=0"])); rm2 = check(ns(good, spec=["mcp=" + multi, "run=0"]))
    s401, u401 = serve(401); s200, u200 = serve(200); s503, u503 = serve(503); sleak, uleak = serve(401, 200)
    r401, r200, r503, ropen = check(ns(u401)), check(ns(u200)), check(ns(u503)), check(ns(u200, spec=["gate=no"]))
    rleak = check(ns(uleak))
    for s in (s401, s200, s503, sleak):
        s.shutdown()
    fb = set(rb.fails())
    show = lambda rep: ", ".join(f"{c['id']} {c['verdict']}" for c in rep.checks if c["verdict"] != "PASS")
    J.selftest_report([
        ("clean project passes (tests, syntax, installer, secrets)", rg.verdict == "PASS" or print("   ", show(rg))),
        ("planted failing test caught (CD-02)", "CD-02" in fb),
        ("planted syntax error caught (CD-05)", "CD-05" in fb),
        ("planted failing lint caught (CD-04)", "CD-04" in fb),
        ("planted key inside the installer zip caught (CD-10 inside)", any(c["id"] == "CD-10" and c["verdict"] == "FAIL" and c["value"].startswith("inside") for c in rb.checks)),
        ("planted key, password and private key caught (CD-10)", "CD-10" in fb and len(re.findall(r"\.(js|txt):\d+", next(c["value"] for c in rb.checks if c["id"] == "CD-10"))) >= 3),
        ("planted zero-width space caught (CD-12)", "CD-12" in fb),
        ("planted installer mode and zip root caught (CD-13)", "CD-13" in fb and "root folder" in next(c["value"] for c in rb.checks if c["id"] == "CD-13")),
        ("planted failing gate.sh caught (CD-07)", "CD-07" in fb),
        ("planted panel gate failure caught (CD-06)", "CD-06" in fb),
        ("clean upload folder passes (CD-30)", "CD-30" not in ru.fails() and any(c["id"] == "CD-30" for c in ru.checks)),
        ("upload folder without the gate caught (CD-30)", "CD-30" in rub.fails()),
        ("one-line connector passes (CD-40)", "CD-40" not in rm1.fails() and any(c["id"] == "CD-40" for c in rm1.checks)),
        ("multi-line connector caught (CD-40)", "CD-40" in rm2.fails()),
        ("connector with a tool lost caught (CD-43)", "CD-43" in rlost.fails()),
        ("same connector as the reference passes (CD-43)", rsame.verdict == "PASS" and any(c["id"] == "CD-43" for c in rsame.checks)),
        ("page reachable without the password caught (CD-21)", "CD-21" in rleak.fails() and "CD-20" not in rleak.fails()),
        ("gated site passes (CD-20, CD-21)", r401.verdict == "PASS" or print("   ", show(r401))),
        ("open site caught (CD-20)", "CD-20" in r200.fails()),
        ("503 site caught (CD-20)", "CD-20" in r503.fails()),
        ("site open on purpose passes with gate=no", ropen.verdict == "PASS"),
    ])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "selftest"])
    ap.add_argument("target", nargs="?")
    ap.add_argument("--ref"); ap.add_argument("--spec", nargs="*"); ap.add_argument("--json")
    o = ap.parse_args()
    if o.cmd == "selftest":
        return selftest()
    if not o.target:
        sys.exit("check needs a folder, file, app or URL")
    check(o).show(o.json)


if __name__ == "__main__":
    main()

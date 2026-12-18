#!/usr/bin/env python3
"""ai_connect.py: gives another AI app on this Mac the connectors Claude already has (18 Dec 2026).

His words: "if i drop it to another ai on the same mac, it will set up a bit differently since i already have
all the tools, mcps installed". SETUP.md PART C runs it. Nothing is installed: it only copies the local MCP
server entries of Claude's two settings files into the other app's settings file.

  python3 -I ai_connect.py codex|gemini|cursor [--dry-run] [--to <file>] [--from <file> ...]

- Reads ~/.claude.json (Code tab) and ~/Library/Application Support/Claude/claude_desktop_config.json (Claude app).
- Writes ~/.codex/config.toml, ~/.gemini/settings.json or ~/.cursor/mcp.json, a dated copy first.
- A server name the app already has is never changed. Online connectors set in claude.ai do not travel.
- Prints server names only, never a key or a value.
"""
import datetime, json, os, re, shutil, sys

HOME = os.path.expanduser("~")
FROM = [os.path.join(HOME, ".claude.json"),
        os.path.join(HOME, "Library/Application Support/Claude/claude_desktop_config.json")]
TO = {"codex": os.path.join(HOME, ".codex/config.toml"),
      "gemini": os.path.join(HOME, ".gemini/settings.json"),
      "cursor": os.path.join(HOME, ".cursor/mcp.json")}


def load(p):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return {}


def toml_str(v):
    return json.dumps(str(v), ensure_ascii=False)  # a JSON string is a valid TOML basic string


def toml_block(name, s):
    key = name if re.fullmatch(r"[A-Za-z0-9_-]+", name) else toml_str(name)
    out = [f"[mcp_servers.{key}]"]
    if s.get("url"):
        out.append(f"url = {toml_str(s['url'])}")
    else:
        out.append(f"command = {toml_str(s['command'])}")
        if s.get("args"):
            out.append("args = [" + ", ".join(toml_str(a) for a in s["args"]) + "]")
    for table, field in (("env", "env"), ("http_headers", "headers")):
        if s.get(field):
            out.append(f"[mcp_servers.{key}.{table}]")
            out += [f"{toml_str(k)} = {toml_str(v)}" for k, v in s[field].items()]
    return "\n".join(out) + "\n"


def main():
    a = sys.argv[1:]
    if not a or a[0] not in TO:
        sys.exit("Use: ai_connect.py codex|gemini|cursor [--dry-run] [--to <file>] [--from <file> ...]")
    app, dry = a[0], "--dry-run" in a
    to = a[a.index("--to") + 1] if "--to" in a else TO[app]
    froms = [a[i + 1] for i, x in enumerate(a) if x == "--from"] or FROM
    servers = {}
    for f in froms:
        for name, s in (load(f).get("mcpServers") or {}).items():
            if isinstance(s, dict) and (s.get("command") or s.get("url")):
                servers.setdefault(name, s)
    if app == "codex":
        text = open(to).read() if os.path.exists(to) else ""
        have = set(re.findall(r'^\[mcp_servers\."?([^".\]]+)"?\]', text, re.M))
    else:
        conf = load(to)
        have = set((conf.get("mcpServers") or {}).keys())
    same = lambda n: re.sub(r"[^a-z0-9]", "", n.lower())  # davinci-resolve and davinci_resolve are one server
    have_same = {same(n) for n in have}
    new = {n: s for n, s in servers.items() if same(n) not in have_same}
    print(f"{app}: {len(servers)} Claude connectors found, {len(have)} already in {to}, {len(new)} to add")
    for n in sorted(new):
        print("  +", n)
    if dry or not new:
        return
    if os.path.exists(to):
        shutil.copy2(to, f"{to}.before-ai-connect-{datetime.datetime.now():%y%m%d_%H%M%S}")
    os.makedirs(os.path.dirname(to), exist_ok=True)
    if app == "codex":
        with open(to, "a") as f:
            f.write("\n# Added by llllloc ai_connect.py, copied from Claude\n" + "\n".join(toml_block(n, s) for n, s in new.items()))
    else:
        block = conf.setdefault("mcpServers", {})
        for n, s in new.items():
            if app == "gemini" and s.get("url"):  # Gemini's key for a streamable HTTP server
                s = {("httpUrl" if k == "url" else k): v for k, v in s.items() if k != "type"}
            block[n] = s
        if app == "gemini":  # Gemini reads only GEMINI.md unless told (docs/cli/gemini-md.md)
            names = conf.setdefault("context", {}).setdefault("fileName", ["GEMINI.md"])
            if "AGENTS.md" not in names:
                names.insert(0, "AGENTS.md")
        with open(to, "w") as f:
            json.dump(conf, f, indent=2, ensure_ascii=False)
            f.write("\n")
    print(f"written: {to} (old copy beside it)")


if __name__ == "__main__":
    main()

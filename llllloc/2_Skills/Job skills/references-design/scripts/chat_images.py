#!/usr/bin/env python3
"""Save every picture he dropped in this Code tab session to a folder, full size, exact bytes.
Why (11 Dec 2026, his words: "auto put things on the disk yourself, do whatever you can so you can read exact values"):
a picture sent while a turn runs never reaches the session's images folder, but the session record (.jsonl) keeps it.
Usage: python3 -I chat_images.py --out <job>/_CLAUDE/2_References/Files/<date>_<what> [--session <id or path>] [--since HH:MM] [--prefix ref]
Default session: the newest .jsonl of the brain folder project. Only pictures HE sent (user turns, not tool results).
Skips a picture already in --out (same bytes). Prints one line per new file: name, size, time.
"""
import argparse, base64, glob, hashlib, json, os, sys
from datetime import datetime

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--session")
ap.add_argument("--since", help="local time HH:MM today; only pictures sent at or after it")
ap.add_argument("--prefix", default="chat")
a = ap.parse_args()

proj = os.path.expanduser("~/.claude/projects/-Users-you-Desktop-Claude")
if a.session and os.path.exists(a.session):
    f = a.session
elif a.session:
    f = os.path.join(proj, a.session + ".jsonl")
else:
    f = max(glob.glob(os.path.join(proj, "*.jsonl")), key=os.path.getmtime)
os.makedirs(a.out, exist_ok=True)
have = {hashlib.md5(open(p, "rb").read()).hexdigest() for p in glob.glob(os.path.join(a.out, "*")) if os.path.isfile(p)}
since = None
if a.since:
    h, m = map(int, a.since.split(":"))
    since = datetime.now().replace(hour=h, minute=m, second=0, microsecond=0)
ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}
n = 0
for line in open(f):
    if '"image"' not in line:
        continue
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get("type") not in ("user", "attachment") or not d.get("timestamp"):
        continue
    t = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
    if since and t < since:
        continue
    # a message at the start of a turn: type user, message.content; a message sent while a turn runs: type attachment, attachment.prompt
    content = (d.get("message") or {}).get("content") if d["type"] == "user" else (d.get("attachment") or {}).get("prompt")
    if not isinstance(content, list):
        continue
    for blk in content:   # only his own pictures: image blocks at the top of a user turn, never inside a tool result
        if not (isinstance(blk, dict) and blk.get("type") == "image" and (blk.get("source") or {}).get("type") == "base64"):
            continue
        b = base64.b64decode(blk["source"]["data"])
        md = hashlib.md5(b).hexdigest()
        if md in have:
            continue
        have.add(md)
        n += 1
        name = f"{a.prefix}_{t:%Y%m%d_%H%M%S}_{n:02d}.{ext.get(blk['source'].get('media_type'), 'img')}"
        open(os.path.join(a.out, name), "wb").write(b)
        print(name, len(b), "bytes", f"{t:%H:%M:%S}")
print(n, "new picture(s) ->", a.out, file=sys.stderr)

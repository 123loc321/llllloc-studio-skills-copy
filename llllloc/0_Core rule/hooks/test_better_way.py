#!/usr/bin/env python3
"""Self-check for the Better way hooks (core rule 11, 15 Dec 2026). Run: python3 -I -B test_better_way.py"""
import json, os, subprocess, sys, tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llllloc_hooks.py")


def run(mode, lines, env=None, **payload):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
        f.write("\n".join(json.dumps(x) for x in lines))
        f.flush()
        payload["transcript_path"] = f.name
        r = subprocess.run([sys.executable, "-I", "-B", HOOK, mode], input=json.dumps(payload), capture_output=True, text=True,
                           env={**os.environ, **(env or {})})
    assert not r.stderr, r.stderr
    return r.stdout


assert "BETTER WAY" in run("router-echo", [], prompt="export the reel as a GIF")
assert "BETTER WAY" not in run("router-echo", [], prompt="just do it, export the reel as a GIF")
assert "BETTER WAY" not in run("router-echo", [], prompt="[Subagent hand-back] report")  # not his words

with tempfile.TemporaryDirectory() as brain:
    os.makedirs(os.path.join(brain, ".claude-plugin"))
    open(os.path.join(brain, "AGENTS.md"), "w").close()
    open(os.path.join(brain, ".claude-plugin", "marketplace.json"), "w").write("{}")
    human = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "export the reel as a GIF"}}
    reply = "**Waiting for your pick.**\n**Better way:** MP4, not GIF: 256 colours band the gradient."
    turn = [human, {"type": "assistant", "message": {"content": [{"type": "text", "text": reply}]}}]
    run("stop-check", turn, env={"LLLLLOC_BRAIN": brain}, last_assistant_message=reply)
    log = os.path.join(brain, "llllloc_workflow", "1_Lessons", "Better way log", "better_way.jsonl")
    row = json.loads(open(log).read().splitlines()[-1])
    assert row["line"].startswith("MP4, not GIF") and row["right"] is None, row
    run("stop-check", turn, env={"LLLLLOC_BRAIN": brain}, last_assistant_message="Done, no line.")
    assert len(open(log).read().splitlines()) == 1, "a reply with no line logs nothing"
print("better way checks passed")

# 15 Dec 2026, his "Fix it here": helper reports and lost pre-tool text no longer cause false blocks
HUMAN = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "fix the hook"}}
PEER = {"type": "user", "origin": {"kind": "peer", "from": "a1"}, "message": {"content": "[Subagent hand-back] done"}}
NOTE = {"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "<task-notification>x</task-notification>"}}
SK = lambda k: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": k}}]}}
BASH = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Edit", "input": {"file_path": "/x"}}]}}
T = lambda t: {"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}}
short = "Still waiting.\n\n**Loaded:** `core`\n\n**Time:** `0 min 5 s`"
called = [SK("llllloc:router"), SK("llllloc:project-workflow"), BASH]
assert run("stop-check", [HUMAN, *called, PEER, T(short)]) == "", "a reply to a helper report may list fewer skills"
assert run("stop-check", [HUMAN, *called, NOTE, T(short)]) == "", "a reply to a task notice may list fewer skills"
assert "Core rule 9" in run("stop-check", [HUMAN, *called, PEER, T("no lines")]), "it still needs the closing lines"
fake = "Waiting.\n\n**Loaded:** `core` `llllloc:task-design`\n\n**Time:** `0 min 5 s`"
assert "never called" in run("stop-check", [HUMAN, *called, PEER, T(fake)]), "a false skill name is still blocked"
full = "Done.\n\n**Loaded:** `core` `llllloc:router` `llllloc:project-workflow`\n\n**Time:** `1 min 0 s`"
assert "Skill check" not in run("stop-check", [HUMAN, *called, T(full)]), "a dropped Skill check line is no block when job skills loaded"
print("helper reply checks passed")

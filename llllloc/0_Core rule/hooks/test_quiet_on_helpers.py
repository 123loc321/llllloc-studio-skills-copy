#!/usr/bin/env python3
"""Self-check: the router echo and the stop check stay silent on helper reports. Run: python3 -I -B test_quiet_on_helpers.py"""
import json, os, subprocess, sys, tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llllloc_hooks.py")
HUMAN = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "update my workflow"}}
ROUTER = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "llllloc:router"}}]}}
LAUNCH = {"type": "user", "message": {"content": [{"type": "tool_result", "content": "Async agent launched successfully."}]}}
PEER = {"type": "user", "isMeta": True, "origin": {"kind": "peer"}, "message": {"content": "report"}}


def text(t):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}}


def run(mode, lines=(), **payload):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
        f.write("\n".join(json.dumps(x) for x in lines))
        f.flush()
        if lines:
            payload["transcript_path"] = f.name
        r = subprocess.run([sys.executable, "-I", "-B", HOOK, mode], input=json.dumps(payload), capture_output=True, text=True)
    assert not r.stderr, r.stderr
    return r.stdout


# router echo: his words get the reminder, a helper report or a notice gets nothing
assert "core rule 9" in run("router-echo", prompt="do all except: 9,7")
assert "arrived at" in run("router-echo", prompt="")
assert run("router-echo", prompt='Another Claude session sent a message:\n<agent-message from="a1">\n[Subagent hand-back] ...') == ""
assert run("router-echo", prompt="[SYSTEM NOTIFICATION - NOT USER INPUT]\n<task-notification>") == ""
# stop check: a status note while a helper is out passes, the reply after every helper is back needs the lines
assert run("stop-check", [HUMAN, ROUTER, LAUNCH, text("waiting for the helper")]) == ""
assert "Loaded" in run("stop-check", [HUMAN, ROUTER, LAUNCH, PEER, text("the report")])
assert run("stop-check", [HUMAN, ROUTER, LAUNCH, LAUNCH, PEER, text("one helper is back")]) == ""
assert "Loaded" in run("stop-check", [HUMAN, ROUTER, text("a reply with no lines")])
assert run("stop-check", [HUMAN, ROUTER, LAUNCH, PEER, text("done\n\n**Loaded:** `core` `llllloc:router`\n\n**Time:** `1 min 2 s`")]) == ""
# 14 Dec 2026: a called skill left off the Loaded line, router-only job work, a wrong advisor model or a false "not called"
MOTION = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "llllloc:task-motion"}}]}}
EDIT = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "mcp__MCP_for_Adobe_Premiere_Pro__trim_clip", "input": {}}]}}
ADV = {"type": "assistant", "advisorModel": "claude-fable-5-2", "message": {"content": [{"type": "server_tool_use", "name": "advisor", "input": {}}]}}
END = "\n\n**Loaded:** `core` `llllloc:router`\n\n**Time:** `1 min 2 s`"
assert "leaves it out" in run("stop-check", [HUMAN, ROUTER, MOTION, text("done" + END)])
assert "only the router" in run("stop-check", [HUMAN, ROUTER, EDIT, text("done" + END)])
assert run("stop-check", [HUMAN, ROUTER, text("a chat answer" + END)]) == ""
bad_adv = "done\n\n**Loaded:** `core` `llllloc:router`\n\n**Advisor:** `Opus 5.5` `not called`\n\n**Time:** `1 min 2 s`"
out = run("stop-check", [HUMAN, ROUTER, ADV, text(bad_adv)])
assert "Fable 5.2" in out and "not called" in out, out
assert "leaves it out" in run("stop-check", [HUMAN, ROUTER, MOTION, LAUNCH, text("status" + END)])  # wrong lines are wrong while a helper is out too
# 14 Dec 2026: his research ask is never skipped
ASK = {"type": "user", "origin": {"kind": "human"}, "message": {"content": "fix it.\nAct as an elite strategic consultant and technical researcher"}}
SEARCH = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebSearch", "input": {"query": "x"}}]}}
assert "asked for research" in run("stop-check", [ASK, ROUTER, text("done" + END)])
assert "asked for research" in run("stop-check", [ASK, ROUTER, SEARCH, text("done" + END)])  # one page is not research
HELPER = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Agent", "input": {"prompt": "Research the docs"}}]}}
# 15 Dec 2026: his research prompt also makes deep-research and task-be-ambitious a yes (trigger words)
TRIG = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": k}}]}}
        for k in ("anthropic-skills:deep-research", "llllloc:task-be-ambitious")]
END_T = "\n\n**Loaded:** `core` `llllloc:router` `anthropic-skills:deep-research` `llllloc:task-be-ambitious`\n\n**Time:** `1 min 2 s`"
assert "trigger words" in run("stop-check", [ASK, ROUTER, SEARCH, SEARCH, SEARCH, SEARCH, SEARCH, text("done" + END)])
assert run("stop-check", [ASK, ROUTER, *TRIG, SEARCH, SEARCH, SEARCH, SEARCH, SEARCH, text("done" + END_T)]) == ""
assert run("stop-check", [ASK, ROUTER, *TRIG, HELPER, text("done" + END_T)]) == ""
assert "RESEARCH ASKED" in run("router-echo", prompt="please do deep research on this")
assert "RESEARCH ASKED" not in run("router-echo", prompt="the research cache line is fine")
# 14 Dec 2026, his pick Mock A: the forced Skill check line
CHECK = text("**Skill check:** `llllloc:task-motion` yes · `llllloc:task-design` no")
# 15 Dec 2026: the app can drop the line from the record, so loaded job skills count as the check; router-only work does not
assert "no **Skill check:** line" not in run("stop-check", [HUMAN, ROUTER, MOTION, EDIT, text("done" + END)])
assert "no **Skill check:** line" in run("stop-check", [HUMAN, ROUTER, EDIT, text("done" + END)])
assert "never loaded" in run("stop-check", [HUMAN, ROUTER, CHECK, EDIT, text("done" + END)])
GOOD_END = "\n\n**Loaded:** `core` `llllloc:router` `llllloc:task-motion`\n\n**Time:** `1 min 2 s`"
assert run("stop-check", [HUMAN, ROUTER, CHECK, MOTION, EDIT, text("done" + GOOD_END)]) == ""
assert "SKILL CHECK" in run("router-echo", prompt="fix the cut")
print("quiet-on-helpers: 24 checks pass")

#!/usr/bin/env python3
"""Self-check for the memory-notes part of router-echo (6 Dec 2026). Run: python3 -I -B test_memory_notes.py"""
import json, os, subprocess, sys, tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llllloc_hooks.py")
brain = tempfile.mkdtemp()
os.makedirs(os.path.join(brain, ".claude-plugin")); os.makedirs(os.path.join(brain, "llllloc", "9_Memory"))
open(os.path.join(brain, "AGENTS.md"), "w").close(); open(os.path.join(brain, ".claude-plugin", "marketplace.json"), "w").close()
MAP = os.path.join(brain, "llllloc", "9_Memory", "_Keywords.json")
json.dump({"_Clients/Acme.md": ["acme", "lecole", "coeur"], "_Programs/Magnific.md": ["magnific"], "_Other notes/Own apps.md": ["cotabby"],
           "_Clients/Bolt.md": ["bolt"]}, open(MAP, "w"))


def run(prompt):
    r = subprocess.run([sys.executable, "-I", "-B", HOOK, "router-echo"], input=json.dumps({"prompt": prompt}),
                       capture_output=True, text=True, env={**os.environ, "LLLLLOC_BRAIN": brain})
    assert not r.stderr, r.stderr
    notes = [l for l in r.stdout.splitlines() if l.startswith("Client and program notes")]
    return notes[0] if notes else ""


assert "_Clients/Acme.md" in run("fix the ACME box"), "a client word is found, any case"
assert "_Clients/Acme.md" in run("L’École: new frames"), "curly quote and accent fold to plain letters"
assert "_Clients/Acme.md" in run("CŒUR frames"), "accents fold"
assert run("go to the bolts shop") == "", "whole words only: bolt must not match bolts"
assert run("make frames for slide 12") == "", "no keyword, no line"
assert run("<system-reminder>\nLinked sessions: test-acme = local_1 (working)\n</system-reminder>\nmake frames") == "", "app notes are not his words"
assert run("<system-reminder>x</system-reminder>\n<side-sessions-event>magnific</side-sessions-event>") == "", "a side-session event after an app note gets nothing"
line = run("cotabby and magnific for acme")
assert line.index("Acme") < line.index("Magnific") < line.index("Own apps"), "clients first, then programs, then others"
assert run("<agent-message from=\"x\"> magnific") == "", "a helper report gets nothing"
os.rename(MAP, MAP + ".off")
assert run("magnific") == "", "no map file, silent"
print("test_memory_notes: all passed")

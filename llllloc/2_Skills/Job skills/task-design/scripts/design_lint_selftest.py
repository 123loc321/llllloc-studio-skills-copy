#!/usr/bin/env python3
"""Self-test for design_lint.py: run after any change to it. Prints SELF-TEST PASS or fails an assert."""
import json, os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
def fr(name, kids): return {"name": name, "type": "FRAME", "absoluteBounds": {"x": 0, "y": 0, "width": 1000, "height": 500}, "fills": [{"type": "solid", "color": "#FFFFFF"}], "children": kids}
def t(name, x, y, w, h, fs, chars, color="#000000"): return {"name": name, "type": "TEXT", "absoluteBounds": {"x": x, "y": y, "width": w, "height": h}, "fontSize": fs, "characters": chars, "fills": [{"type": "solid", "color": color}]}
disc = {"name": "disc", "type": "FRAME", "clip": True, "absoluteBounds": {"x": 600, "y": 0, "width": 400, "height": 400}, "fills": [{"type": "solid", "color": "#000000"}], "children": [t("knock", 500, 50, 300, 100, 80, "Big", "#FFFFFF")]}
frames = [fr("SB_01", [t("title", 10, 10, 200, 40, 30, "Hi")]), fr("SB_02", [t("title", 40, 10, 200, 40, 30, "Hi")]),
          fr("A_v1", [t("title", 10, 10, 200, 40, 30, "Hi")]), fr("A_v2", [t("title", 90, 10, 200, 40, 30, "Hi")]),
          fr("K", [t("Big", 500, 50, 300, 100, 80, "Big"), disc, t("cap", 960, 450, 100, 20, 14, "cut off"), t("a", 100, 300, 100, 30, 16, "one"),
                   t("b", 150, 310, 100, 30, 16, "two"), t("side", 800, 420, 400, 40, 30, "cut at the side"), {"name": "photo", "type": "RECTANGLE", "absoluteBounds": {"x": 700, "y": 300, "width": 400, "height": 300}}])]
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(frames, f)
out = subprocess.run([sys.executable, "-I", os.path.join(here, "design_lint.py"), f.name], capture_output=True, text=True).stdout
os.unlink(f.name)
assert "DRIFT        SB_02 | title | x is 40" in out, "storyboard frames SB_01 and SB_02 are one family"
assert "DRIFT        A_v" not in out, "versions A_v1 and A_v2 are not a family"
assert "CONTRAST" not in out, "white knockout word on a black disc passes"
assert "Big + knock" not in out, "a knockout copy is not an overlap"
assert "ERROR OUT_OF_FRAME K | K/cap" in out, "small text cut off is an error"
assert "ERROR OUT_OF_FRAME K | K/side" in out, "words cut at the side are an error"
assert "WARN  OUT_OF_FRAME K | K/photo" in out, "a picture cut by the edge is a bleed warning"
assert "ERROR TEXT_OVERLAP K | K/a + b" in out, "reading text overlap is an error"
print("SELF-TEST PASS")

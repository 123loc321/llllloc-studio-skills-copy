#!/usr/bin/env python3
"""SHOTS TO OBS (14 Dec 2026): the shot records references-edit already measured -> creator_mind.py observations, keyed by
the cuts.json shot `id`. Nothing is re-measured. Standard library only.
  shots_to_obs.py <shots_read.json> --profile <editor_profile_<name>.json> --name <ref> [--eye eye.json] --out cinematography_obs.json
Mapping (thresholds stated, so a read is repeatable):
  move   push or pull when the summed scale changes 15 percent or more (scale_total >= 1.15 or <= 0.87); else pan or tilt when
         that axis moves 2 px/f or more (the larger wins); else static. Source `tool`.
  rig    from the shake class: "locked off" = tripod, "smooth" = gimbal (gimbal, slider or dolly: `~`), "handheld" = handheld.
  shot_size  the face-share size when a face was found (`tool~`); no face: left out (fill it by eye in eye.json).
  beat   the story input (never tested as a rule): first editor section = setup, last = payoff, else emotion with a face,
         detail without (`~`). eye.json {"<id>": {trait: value}} overrides any of these and adds lens_class, light_motivation..."""
import argparse, json


def move(cam):
    sc = cam.get("scale_total", 1.0) or 1.0; px, ty = abs(cam.get("pan_px_f", 0) or 0), abs(cam.get("tilt_px_f", 0) or 0)
    if sc >= 1.15: return "push"
    if sc <= 0.87: return "pull"
    if max(px, ty) >= 2.0: return "pan" if px >= ty else "tilt"
    return "static"


def rig(cam):
    s = cam.get("support", "") or ""
    return "handheld" if "handheld" in s else "tripod" if "locked" in s else "gimbal" if "smooth" in s else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots"); ap.add_argument("--profile"); ap.add_argument("--name", required=True); ap.add_argument("--eye"); ap.add_argument("--out", required=True)
    o = ap.parse_args(); S = json.load(open(o.shots))["shots"]; eye = json.load(open(o.eye)) if o.eye else {}
    secs = json.load(open(o.profile))["sections"] if o.profile else []; sec = {i: k for k, s in enumerate(secs) for i in s["shot_ids"]}
    items = []
    for r in S:
        if r.get("kind", "footage") != "footage": continue
        cam = r.get("camera", {}); T = {"move": {"v": move(cam), "src": "tool"}}
        if rig(cam): T["rig"] = {"v": rig(cam), "src": "tool~"}
        sz = r.get("size", "") or ""
        if sz and not sz.startswith("unknown"): T["shot_size"] = {"v": sz.split()[0], "src": "tool~"}
        k = sec.get(r["id"])
        if k is not None: T["beat"] = {"v": "setup" if k == 0 else "payoff" if k == len(secs) - 1 else ("emotion" if r.get("faces", 0) else "detail"), "src": "~"}
        for t, v in eye.get(str(r["id"]), {}).items(): T[t] = {"v": v, "src": "~"}
        items.append({"id": r["id"], "traits": T})
    json.dump({"schema": "llllloc.creator_mind.obs/1", "medium": "cinematography", "name": o.name, "hero": items[0]["id"], "context": {}, "items": items},
              open(o.out, "w"), indent=1)
    print(o.out, len(items), "shots")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""prproj_inventory.py: read .prproj files without Premiere open (py-premiere).

Prints, per file: sequences (size, fps, length, tracks, clips, markers,
captions, transitions, speed changes, disabled clips), project items, bins,
offline media and media missing on this Mac, effects used, MOGRTs, multicam,
subclips and proxies, as Markdown, and optionally everything as JSON.
Read-only: the .prproj is never written (the self-test proves the hash does
not change).

Run with the py-premiere tool's own Python (system python3 cannot import it):
  ~/.local/share/uv/tools/py-premiere/bin/python prproj_inventory.py A.prproj [B.prproj ...]
      [--json out.json] [--sequence "Sequence name"] [--top 30]
  ~/.local/share/uv/tools/py-premiere/bin/python prproj_inventory.py --self-test
Install once: uv tool install py-premiere
Tracks print as V1 / A1 like Premiere; the connector's track_index is that number minus 1.
"""
import argparse, gc, hashlib, json, math, os, struct, sys, tempfile, time, wave

try:
    import py_premiere
    from py_premiere import Time
except ImportError:
    sys.exit("py-premiere is missing. Install: uv tool install py-premiere\n"
             "Then run with: ~/.local/share/uv/tools/py-premiere/bin/python " + sys.argv[0])

TICKS = 254016000000  # Premiere ticks per second


def fps(timebase):
    return round(TICKS / timebase, 3) if timebase else None


def tracks(seq):
    return list(seq.video_tracks) + list(seq.audio_tracks)


def read_clip(c):
    return {"name": c.name,
            "start": round(c.start.seconds, 4), "end": round(c.end.seconds, 4),
            "in": round(c.in_point.seconds, 4), "out": round(c.out_point.seconds, 4),
            "speed": c.speed, "reversed": bool(c.is_speed_reversed), "disabled": bool(c.is_disabled),
            "effects": [comp.display_name or comp.match_name for comp in c.components],
            "keyed": sum(1 for comp in c.components for p in comp.properties if p.is_time_varying),
            "source": str(c.project_item.media_path) if c.project_item is not None and c.project_item.media_path else None}


def read_sequence(seq):
    vt, at = list(seq.video_tracks), list(seq.audio_tracks)
    clips = {"V": [], "A": []}
    for kind, group in (("V", vt), ("A", at)):
        for t in group:
            for c in t.clips:
                row = {"track": f"{kind}{t.index + 1}", **read_clip(c)}
                clips[kind].append(row)
    allc = clips["V"] + clips["A"]
    return {"name": seq.name, "id": seq.sequence_id, "size": list(seq.frame_size) if seq.frame_size else None,
            "fps": fps(seq.timebase), "seconds": round(seq.end.seconds, 3) if seq.end else 0,
            "video_tracks": len(vt), "audio_tracks": len(at),
            "muted": [f"A{t.index + 1}" for t in at if t.is_muted] + [f"V{t.index + 1}" for t in vt if t.is_muted],
            "locked": [f"V{t.index + 1}" for t in vt if t.is_locked] + [f"A{t.index + 1}" for t in at if t.is_locked],
            "clips": len(allc), "disabled": sum(c["disabled"] for c in allc),
            "speed_changes": sum(1 for c in allc if (c["speed"] not in (None, 1, 1.0)) or c["reversed"]),
            "transitions": sum(len(t.transitions) for t in vt + at),
            "markers": [{"name": m.name, "start": round(m.start.seconds, 4), "end": round(m.end.seconds, 4),
                         "color": m.color_index, "comments": m.comments} for m in seq.markers],
            "captions": [{"start": round(c.start.seconds, 4), "end": round(c.end.seconds, 4), "text": c.text}
                         for ct in seq.caption_tracks for c in ct.captions],
            "clip_rows": allc}


def inventory(path):
    t0 = time.time()
    proj = py_premiere.parse(path).project
    t1 = time.time()
    items = list(proj.root_item.walk())
    media = [i for i in items if i.media_path]
    effects = {}
    seqs = [read_sequence(s) for s in proj.sequences]
    for s in proj.sequences:
        for t in tracks(s):
            for c in t.clips:
                for comp in c.components:
                    k = comp.match_name or comp.display_name
                    effects[k] = effects.get(k, 0) + 1
    act = proj.active_sequence
    return {"file": path, "parse_s": round(t1 - t0, 2), "read_s": round(time.time() - t1, 2),
            "items": len(items), "bins": sum(1 for i in items if i.type.name == "BIN"),
            "active_sequence": act.name if act else None,
            "offline": [{"name": i.name, "path": str(i.media_path)} for i in items if i.is_offline],
            "missing_on_this_mac": [str(i.media_path) for i in media if not os.path.exists(str(i.media_path))],
            "media_files": len({str(i.media_path) for i in media}),
            "mogrt": sum(1 for i in items if i.is_mgt), "multicam": sum(1 for i in items if i.is_multicam_clip),
            "subclips": sum(1 for i in items if i.is_subclip), "proxies": sum(1 for i in items if i.has_proxy),
            "effects": dict(sorted(effects.items(), key=lambda kv: -kv[1])), "sequences": seqs}


def markdown(inv, top, seq_name):
    miss = inv["missing_on_this_mac"]
    out = [f"## {os.path.basename(inv['file'])}",
           f"{len(inv['sequences'])} sequences | {inv['items']} items | {inv['bins']} bins | "
           f"parse {inv['parse_s']} s, read {inv['read_s']} s | active: {inv['active_sequence']}",
           f"- Media files: {inv['media_files']}, offline in project: {len(inv['offline'])}, missing on this Mac: {len(miss)}"]
    out += [f"  - {m}" for m in miss[:10]]
    if len(miss) > 10:
        out.append(f"  - ... {len(miss) - 10} more in the JSON")
    out.append(f"- MOGRT {inv['mogrt']} | multicam {inv['multicam']} | subclips {inv['subclips']} | proxies {inv['proxies']}")
    out.append("- Effects (stored ones only): " + (", ".join(f"{k} x{v}" for k, v in list(inv["effects"].items())[:25]) or "none"))
    out += ["", "| Sequence | Size | fps | Sec | V/A tracks | Clips | Disabled | Speed | Transitions | Markers | Captions |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    ranked = sorted(inv["sequences"], key=lambda s: -s["clips"])
    for s in ranked[:top]:
        size = "x".join(map(str, s["size"])) if s["size"] else ""
        out.append(f"| {s['name']} | {size} | {s['fps']} | {s['seconds']} | {s['video_tracks']}/{s['audio_tracks']} | "
                   f"{s['clips']} | {s['disabled']} | {s['speed_changes']} | {s['transitions']} | {len(s['markers'])} | {len(s['captions'])} |")
    if len(ranked) > top:
        out.append(f"\n{len(ranked) - top} smaller sequences not shown (all in the JSON, or --top).")
    for s in inv["sequences"]:
        if s["name"] != seq_name:
            continue
        out += ["", f"### Clips of {s['name']}", "| Track | Start | End | In | Out | Name | Speed | Off | Effects | Keyed |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for c in s["clip_rows"]:
            out.append(f"| {c['track']} | {c['start']} | {c['end']} | {c['in']} | {c['out']} | {c['name'].replace('|', '/')} | "
                       f"{c['speed']}{' rev' if c['reversed'] else ''} | {'yes' if c['disabled'] else ''} | {', '.join(c['effects'])} | {c['keyed'] or ''} |")
        if s["markers"]:
            out += ["", "Markers: " + "; ".join(f"{m['start']} s {m['name']}" for m in s["markers"])]
    return "\n".join(out)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "tone.wav")
        with wave.open(wav, "wb") as w:  # 2 s stereo 48 kHz tone, no ffmpeg needed
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
            w.writeframes(b"".join(struct.pack("<hh", v, v) for v in
                                   (int(8000 * math.sin(i / 20)) for i in range(96000))))
        app = py_premiere.new()
        proj = app.project
        b = proj.root_item.add_bin("SOUND")
        item = proj.import_files([wav], target_bin=b)[0]
        seq = proj.add_sequence("Test_PR_V1", "1080p25")
        clip = seq.audio_tracks[0].add_clip(item, Time.from_seconds(1))
        clip.is_disabled = True
        seq.add_marker("Beat", Time.from_seconds(1.5), "note")
        path = os.path.join(tmp, "selftest.prproj")
        proj.save(path)
        before = sha(path)
        inv = inventory(path)
        assert sha(path) == before, "the .prproj changed while reading"
        s = next(x for x in inv["sequences"] if x["name"] == "Test_PR_V1")
        assert s["clips"] == 1 and s["disabled"] == 1, s
        c = s["clip_rows"][0]
        assert c["track"] == "A1" and abs(c["start"] - 1) < 1e-6 and abs(c["end"] - 3) < 1e-3, c
        assert [m["name"] for m in s["markers"]] == ["Beat"] and abs(s["markers"][0]["start"] - 1.5) < 1e-6
        assert inv["bins"] == 1 and inv["missing_on_this_mac"] == [] and inv["offline"] == [], inv
        assert s["fps"] == 25.0, s["fps"]
        markdown(inv, 30, "Test_PR_V1")
    print("self-test PASS")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", help="write everything of every file to this JSON file")
    ap.add_argument("--sequence", metavar="NAME", help="also print the clip table of this sequence")
    ap.add_argument("--top", type=int, default=30, help="sequences shown per file, biggest first")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.files:
        ap.error("give one or more .prproj files")
    gc.disable()  # faster for parse-read-exit runs; collected between files
    results, failed = [], 0
    for f in a.files:
        try:
            inv = inventory(f)
        except Exception as e:  # one bad file must not stop a batch
            failed += 1
            print(f"## {os.path.basename(f)}\nNOT READ: {type(e).__name__}: {str(e)[:200]}\n")
            continue
        results.append(inv)
        print(markdown(inv, a.top, a.sequence) + "\n", flush=True)
        gc.collect()
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(results, fh, indent=1, ensure_ascii=False)
        print(f"JSON: {a.json}")
    sys.exit(1 if failed and not results else 0)


if __name__ == "__main__":
    main()

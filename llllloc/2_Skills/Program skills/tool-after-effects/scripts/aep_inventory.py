#!/usr/bin/env python3
"""aep_inventory.py: read .aep files without After Effects open (py-aep).

Prints, per file: comps, layers, animated property count, expression count,
effects (third-party flagged), fonts and footage (missing on this Mac), as
Markdown, and optionally everything per layer as JSON. Read-only: the .aep is
never written (the self-test proves the file hash does not change).

Run with the py-aep tool's own Python (system python3 cannot import it):
  ~/.local/share/uv/tools/py-aep/bin/python aep_inventory.py A.aep [B.aep ...]
      [--json out.json] [--layers "Comp name"] [--top 30]
  ~/.local/share/uv/tools/py-aep/bin/python aep_inventory.py --self-test
Install once: uv tool install py-aep
Layer numbers: "AE#" is After Effects' 1-based index (use it with ae-mcp),
"py#" is py-aep's 0-based index.
"""
import argparse, gc, hashlib, json, os, sys, tempfile, time

try:
    import py_aep
except ImportError:
    sys.exit("py-aep is missing. Install: uv tool install py-aep\n"
             "Then run with: ~/.local/share/uv/tools/py-aep/bin/python " + sys.argv[0])

# Effects that ship with After Effects but do not start with "ADBE " or "CC ".
# Seen on his Mac, 6 Dec 2026 (181 effect names across about 80 of his files).
BUNDLED = {"APC Colorama", "APC Vegas", "Keylight 906", "VISINF Grain Implant",
           "CS Color Neutralizer", "CS CrossBlur", "CS Vignette"}
KNOWN = {"PEDG": "Deep Glow", "PEDG2": "Deep Glow 2", "VIDEOCOPILOT OpticalFlares": "Optical Flares",
         "Twixtor 45": "Twixtor", "Twixtor 45 Lite": "Twixtor Lite", "RS Motion Blur Pro A 3.x": "RSMB Pro"}
VENDOR = (("BCC", "Boris FX Continuum"), ("S_", "Sapphire"), ("PE", "Plugin Everything"),
          ("tc ", "Trapcode"))


def is_third_party(match_name):
    return not (match_name.startswith(("ADBE ", "CC ")) or match_name in BUNDLED)


def effect_label(match_name):
    if match_name in KNOWN:
        return f"{KNOWN[match_name]} ({match_name})"
    for prefix, vendor in VENDOR:
        if match_name.startswith(prefix):
            return f"{match_name} ({vendor})"
    return match_name


def walk(group, out):
    """Count keyed and expression properties under a property group."""
    for p in getattr(group, "properties", None) or []:
        if getattr(p, "properties", None) is not None and not getattr(p, "keyframes", None):
            walk(p, out)
            continue
        if p.match_name == "ADBE Marker":
            continue
        if getattr(p, "keyframes", None):
            out["animated"] += 1
        if getattr(p, "expression_enabled", False) and getattr(p, "expression", ""):
            out["expressions"] += 1
        if hasattr(p, "properties"):  # a keyed group such as a path: still look inside
            walk(p, out)


def layer_kind(L):
    t = type(L).__name__
    if t != "AVLayer":
        return t.replace("Layer", "").lower() or "layer"
    if getattr(L, "null_layer", False):
        return "null"
    if getattr(L, "adjustment_layer", False):
        return "adjustment"
    src = getattr(L, "source", None)
    st = type(src).__name__ if src is not None else ""
    if st == "CompItem":
        return "precomp"
    if src is not None and type(getattr(src, "main_source", None)).__name__ == "SolidSource":
        return "solid"
    return "footage" if src is not None else "av"


def read_layer(L):
    row = {"ae_index": L.index + 1, "py_index": L.index, "name": L.name, "kind": layer_kind(L),
           "three_d": bool(getattr(L, "three_d_layer", False)),
           "parent": L.parent.name if getattr(L, "parent", None) is not None else None,
           "animated": 0, "expressions": 0, "effects": [], "masks": 0,
           "markers": len(L.markers), "text": None, "font": None}
    counts = {"animated": 0, "expressions": 0}
    walk(L, counts)
    row.update(counts)
    fx = getattr(L, "effects", None) if row["kind"] not in ("camera", "light") else None
    if fx is not None:
        row["effects"] = [e.match_name for e in fx.properties]
    ms = getattr(L, "masks", None) if row["kind"] not in ("camera", "light") else None
    if ms is not None:
        row["masks"] = len(ms.properties)
    if row["kind"] == "text":
        doc = L.text.source_text.value
        row["text"], row["font"] = doc.text, doc.font
    return row


def inventory(path):
    t0 = time.time()
    app = py_aep.parse(path)
    proj = app.project
    t1 = time.time()
    comps = []
    for c in proj.compositions:
        layers = [read_layer(L) for L in c.layers]
        comps.append({"name": c.name, "width": c.width, "height": c.height,
                      "fps": round(c.frame_rate, 3), "duration": round(c.duration, 3),
                      "markers": len(c.markers), "layers": layers,
                      "animated": sum(l["animated"] for l in layers),
                      "expressions": sum(l["expressions"] for l in layers),
                      "three_d": sum(l["three_d"] for l in layers),
                      "text_layers": sum(l["kind"] == "text" for l in layers)})
    footage = []
    for f in proj.footages:
        fp = getattr(f, "file", None)
        if fp:
            footage.append({"name": f.name, "file": fp, "missing_on_this_mac": not os.path.exists(fp)})
    effects = sorted(set(proj.effect_names))
    return {"file": path, "ae_version": app.version, "items": len(list(proj)),
            "parse_s": round(t1 - t0, 2), "walk_s": round(time.time() - t1, 2),
            "effects": effects, "third_party": [e for e in effects if is_third_party(e)],
            "fonts": sorted({u["font"].post_script_name for u in proj.used_fonts}),
            "footage": footage, "comps": comps}


def markdown(inv, top, layers_of):
    out = [f"## {os.path.basename(inv['file'])}",
           f"AE {inv['ae_version']} | {len(inv['comps'])} comps | {inv['items']} items | "
           f"parse {inv['parse_s']} s, full read {inv['walk_s']} s",
           f"- Effects ({len(inv['effects'])}): " + (", ".join(inv["effects"]) or "none"),
           "- Third-party: " + (", ".join(effect_label(e) for e in inv["third_party"]) or "none"),
           f"- Fonts ({len(inv['fonts'])}): " + (", ".join(inv["fonts"]) or "none")]
    miss = [f for f in inv["footage"] if f["missing_on_this_mac"]]
    out.append(f"- Footage files: {len(inv['footage'])}, missing on this Mac: {len(miss)}")
    out += [f"  - {f['file']}" for f in miss[:10]]
    if len(miss) > 10:
        out.append(f"  - ... {len(miss) - 10} more in the JSON")
    out += ["", "| Comp | Size | fps | Sec | Layers | Animated props | Expressions | 3D | Text |",
            "|---|---|---|---|---|---|---|---|---|"]
    ranked = sorted(inv["comps"], key=lambda c: -len(c["layers"]))
    for c in ranked[:top]:
        out.append(f"| {c['name']} | {c['width']}x{c['height']} | {c['fps']} | {c['duration']} | "
                   f"{len(c['layers'])} | {c['animated']} | {c['expressions']} | {c['three_d']} | {c['text_layers']} |")
    if len(ranked) > top:
        out.append(f"\n{len(ranked) - top} smaller comps not shown (all in the JSON, or --top).")
    for c in inv["comps"]:
        if c["name"] != layers_of:
            continue
        out += ["", f"### Layers of {c['name']}",
                "| AE# | py# | Name | Kind | 3D | Parent | Anim | Expr | Effects | Masks | Markers | Text |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for l in c["layers"]:
            text = (l["text"] or "").replace("\r", " / ").replace("|", "/")[:40]
            if l["font"]:
                text += f" ({l['font']})"
            out.append(f"| {l['ae_index']} | {l['py_index']} | {l['name']} | {l['kind']} | {'yes' if l['three_d'] else ''} | "
                       f"{l['parent'] or ''} | {l['animated']} | {l['expressions']} | {', '.join(effect_label(e) for e in l['effects'])} | "
                       f"{l['masks']} | {l['markers']} | {text} |")
    return "\n".join(out)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def self_test():
    assert is_third_party("PEDG2") and is_third_party("S_Glow") and is_third_party("BCC_BLUR")
    assert not is_third_party("ADBE Gaussian Blur 2") and not is_third_party("CC Toner")
    assert not is_third_party("Keylight 906") and effect_label("PEDG2") == "Deep Glow 2 (PEDG2)"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "selftest.aep")
        app = py_aep.new("26.0x67")
        comp = app.project.root_folder.add_comp("Main", 1920, 1080, 1.0, 5.0, 25.0)
        txt = comp.add_text("Hello")
        txt.effects.add_property("ADBE Gaussian Blur 2")
        txt.transform.opacity.expression = "wiggle(1, 10)"
        comp.add_shape()
        nul = comp.add_null()
        nul.transform.position.set_value_at_time(0.0, [0.0, 0.0, 0.0])
        nul.transform.position.set_value_at_time(1.0, [100.0, 50.0, 0.0])
        app.project.save(path)
        before = sha(path)
        inv = inventory(path)
        assert sha(path) == before, "the .aep changed while reading"
        c = inv["comps"][0]
        kinds = sorted(l["kind"] for l in c["layers"])
        assert len(inv["comps"]) == 1 and kinds == ["null", "shape", "text"], kinds
        assert c["expressions"] == 1 and c["animated"] >= 1, (c["expressions"], c["animated"])
        t = next(l for l in c["layers"] if l["kind"] == "text")
        assert t["text"] == "Hello" and t["effects"] == ["ADBE Gaussian Blur 2"], t
        assert [l["ae_index"] for l in c["layers"]] == [1, 2, 3]
        assert inv["third_party"] == [], inv["third_party"]
        markdown(inv, 30, "Main")
    print("self-test PASS")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", help="write every layer of every file to this JSON file")
    ap.add_argument("--layers", metavar="COMP", help="also print the layer table of this comp")
    ap.add_argument("--top", type=int, default=30, help="comps shown per file, biggest first")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.files:
        ap.error("give one or more .aep files")
    gc.disable()  # py-aep docs: faster for parse-read-exit scripts
    results, failed = [], 0
    for f in a.files:
        try:
            inv = inventory(f)
        except Exception as e:  # one bad file must not stop a batch
            failed += 1
            print(f"## {os.path.basename(f)}\nNOT READ: {type(e).__name__}: {str(e)[:200]}\n")
            continue
        results.append(inv)
        print(markdown(inv, a.top, a.layers) + "\n", flush=True)
        gc.collect()  # free the parsed project before the next file (a batch reached 12 GB without it)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(results, fh, indent=1, ensure_ascii=False)
        print(f"JSON: {a.json}")
    sys.exit(1 if failed and not results else 0)


if __name__ == "__main__":
    main()

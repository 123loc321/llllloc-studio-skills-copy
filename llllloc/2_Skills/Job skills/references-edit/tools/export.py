"""EXPORT: the reference's cut as a timeline an editor opens, plus the cut table.

Usage: <work>/.venv/bin/python export.py <work> [--match <source files...>] [--name <name>]
Writes into timeline/:  edit_<name>.otio (OpenTimelineIO, the master: Resolve, Premiere 25.6+), edit_<name>.xml (FCP 7
XML: Premiere, Resolve), edit_<name>.fcpxml (Final Cut Pro, Resolve), edit_<name>.aaf (FilmCraft, Avid, Resolve),
edit_<name>.edl (CMX 3600, the fallback), edit_<name>_AE.jsx (After Effects: File > Scripts > Run Script File builds
the comp, one layer per shot, dissolves as opacity keys, a marker per cut), cut_table_<name>.csv (one row per shot).
CapCut has no timeline import (capcut.com help, Jan 2026): see handoff.md.
Media: by default every clip points at the reference file itself at its own frames, so the timeline IS the reference cut
(a skeleton to drop new footage onto, shot by shot, keeping lengths and transitions).
--match: match back. Each footage shot's middle frame is found in the given source files (his or the client's rushes,
or the selftest sources); the clip then points at that file and in-point. Unmatched shots stay on the reference.
Dissolves are OTIO Transitions (in_offset = frames before the edit, out_offset = after). Speed ramps, freezes and
beats go in as markers: OTIO, FCP XML and EDL carry no ramp curve that survives Premiere (Adobe forum, 2025).
Import into Premiere or Resolve is NOT tested by this tool: say "not import-tested" until it was opened there.
"""
import argparse, csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
import opentimelineio as otio
from common_edit import load_job, load_cuts, frames, fps, f2s


GRADUAL = ("dissolve", "dip_black", "dip_white", "fade_in", "fade_out", "wipe")


def tc(f, r): return otio.opentime.to_timecode(otio.opentime.RationalTime(f, r), r)


def match_back(job, cut, F, files, tf=None):
    T = F["thumbs"].astype(np.float32); bank = []
    for p in files:
        for i, rgb in frames(p, 256):
            bank.append((p, i, cv2.resize(rgb, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32)))
    arr = np.stack([b[2] for b in bank]) if bank else None; out = {}
    for s in cut["shots"]:
        if s["kind"] != "footage" or arr is None: continue
        tin = next((t for t in cut["transitions"] if t["between"][1] == s["id"]), None)
        clean = max(s["start"], tin["start"] + tin["frames"] if tin and tin["frames"] > 1 else s["start"])
        x = (tf or {}).get(s["id"], {}); fx = [r["start"] for r in ([x["ramp"]] if x.get("ramp") else []) + x.get("freeze", [])]
        m = min(clean + 1, s["end"] - 1) if fx else (s["start"] + s["end"] - 1) // 2   # a time effect: match before it starts
        d = np.abs(arr - T[m]).reshape(len(arr), -1).mean(1); k = int(np.argmin(d))
        if d[k] < 6:
            p, i, _ = bank[k]; out[s["id"]] = dict(path=p, in_frame=i - (m - s["start"]), err=round(float(d[k]), 2))
    return out


def ae_script(job, cut, mb, name):
    """ExtendScript for After Effects: a new comp with the reference cut rebuilt as layers (UNTESTED in AE until run)."""
    R = fps(job); N = job["frames"]; js = lambda x: json.dumps(x)
    trans = {t["between"][1]: t for t in cut["transitions"]}
    rows = []
    for s in cut["shots"]:
        m = mb.get(s["id"]); path, sin = (m["path"], m["in_frame"]) if m else (job["video"], s["start"])
        t = trans.get(s["id"]); d0 = t["edit"] - t["start"] if t and t["frames"] > 1 else 0; d1 = t["start"] + t["frames"] - t["edit"] if t and t["frames"] > 1 else 0
        rows.append(dict(id=s["id"], path=path, rin=s["start"] - d0, rout=s["end"], sin=sin - d0, fade=d0 + d1 if d0 + d1 else 0,
                         label=f"S{s['id']:03d} {s['kind']}", cut=(t or {}).get("type", "start")))
    return f"""// references-edit: rebuild of {name} as an After Effects comp. Run: File > Scripts > Run Script File.
// One layer per shot, the incoming shot above; a dissolve is an opacity ramp on the incoming layer; a marker per cut.
(function () {{
  app.beginUndoGroup("references-edit {name}");
  var fps = {R}, W = {job['width']}, H = {job['height']}, dur = {N} / fps;
  var comp = app.project.items.addComp({js(name + ' reference cut')}, W, H, 1, dur, fps);
  var shots = {js(rows)}, items = {{}};
  for (var i = 0; i < shots.length; i++) {{
    var s = shots[i];
    if (!items[s.path]) items[s.path] = app.project.importFile(new ImportOptions(new File(s.path)));
    var L = comp.layers.add(items[s.path]);
    L.name = s.label;
    L.startTime = (s.rin - s.sin) / fps;
    L.inPoint = s.rin / fps; L.outPoint = s.rout / fps;
    if (s.fade > 0) {{
      var op = L.property("ADBE Transform Group").property("ADBE Opacity");
      op.setValueAtTime(s.rin / fps, 0); op.setValueAtTime((s.rin + s.fade + 1) / fps, 100);
    }}
    var mk = new MarkerValue(s.cut + " | " + s.label);
    comp.markerProperty.setValueAtTime(s.rin / fps, mk);
  }}
  comp.openInViewer();
  app.endUndoGroup();
}})();
"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--match", nargs="*"); ap.add_argument("--name")
    o = ap.parse_args(); job = load_job(o.work); cut = load_cuts(job); R = fps(job); name = o.name or job.get("name", "ref")
    F = np.load(os.path.join(o.work, "features.npz"))
    rd = lambda n: json.load(open(os.path.join(o.work, n))) if os.path.exists(os.path.join(o.work, n)) else {}
    sr = {r["id"]: r for r in rd("shots_read.json").get("shots", [])}; tf = {r["id"]: r for r in rd("timefx.json").get("shots", [])}
    sy = rd("sync.json"); syc = {r["id"]: r for r in sy.get("cuts", [])}; cl = {r["B"]: r for r in rd("cutlogic.json").get("cuts", []) if "B" in r}
    mb = match_back(job, cut, F, o.match, tf) if o.match else {}
    rt = lambda f: otio.opentime.RationalTime(f, R)
    tl = otio.schema.Timeline(name=f"{name} (reference cut)"); tl.global_start_time = rt(0)
    tl.metadata["fcp_xml"] = {"media": {"video": {"format": {"samplecharacteristics": {          # FCP 7 XML sequence size (else 1920x1080)
        "width": str(job["width"]), "height": str(job["height"]), "pixelaspectratio": "square", "anamorphic": "FALSE"}}}}}
    tr = otio.schema.Track(name="V1 reference cut", kind=otio.schema.TrackKind.Video); tl.tracks.append(tr)
    refs = {}
    def mref(path, n):
        if path not in refs:
            refs[path] = otio.schema.ExternalReference(target_url=path, available_range=otio.opentime.TimeRange(rt(0), rt(n)))
        return refs[path]
    trans = {t["between"][1]: t for t in cut["transitions"]}
    for s in cut["shots"]:
        t_in = trans.get(s["id"])
        if t_in and t_in["frames"] > 1 and t_in["type"] in GRADUAL:      # flash effects are cuts plus an effect, not dissolves
            tr.append(otio.schema.Transition(name=t_in["type"], transition_type=otio.schema.TransitionTypes.SMPTE_Dissolve,
                                             in_offset=rt(t_in["edit"] - t_in["start"]), out_offset=rt(t_in["start"] + t_in["frames"] - t_in["edit"])))
        m = mb.get(s["id"])
        path, sin = (m["path"], m["in_frame"]) if m else (job["video"], s["start"])
        n_media = job["frames"] if not m else 10 ** 6
        c = otio.schema.Clip(name=f"S{s['id']:03d} {s['kind']}" + (f" {sr.get(s['id'], {}).get('size', '')}" if s["kind"] == "footage" else ""),
                             media_reference=mref(path, n_media), source_range=otio.opentime.TimeRange(rt(sin), rt(s["frames"])))
        notes = []
        x = tf.get(s["id"], {})
        if x.get("ramp"): notes.append(f"RAMP f{x['ramp']['start']}-{x['ramp']['end']} x{x['ramp']['ratio']} {x['ramp']['curve']}")
        for fz in x.get("freeze", []): notes.append(f"FREEZE f{fz['start']} {fz['frames']}f")
        if s["id"] in cl: notes.append("; ".join(cl[s["id"]].get("devices", [])[:2]))
        if notes:
            c.markers.append(otio.schema.Marker(name=" | ".join(notes)[:250], marked_range=otio.opentime.TimeRange(rt(sin), rt(1)), color=otio.schema.MarkerColor.RED))
        c.metadata["llllloc"] = dict(shot=s["id"], record_start=s["start"], matched=m,
                                     timefx=dict(ramp=x.get("ramp"), freeze=x.get("freeze", [])) if m and (x.get("ramp") or x.get("freeze")) else None)
        # on the reference itself the ramp and freeze are already in the frames: only a matched clip gets them conformed
        tr.append(c)
    for b in (rd("beats_edit.json") or {}).get("downbeats", [])[:400]:
        tr.markers.append(otio.schema.Marker(name="downbeat", marked_range=otio.opentime.TimeRange(rt(round(b * R)), rt(1)), color=otio.schema.MarkerColor.GREEN))
    base = os.path.join(job["timeline"], f"edit_{name}")
    otio.adapters.write_to_file(tl, base + ".otio"); written = [base + ".otio"]
    for ext, ad in ((".xml", "fcp_xml"), (".fcpxml", "fcpx_xml"), (".edl", "cmx_3600")):
        try: otio.adapters.write_to_file(tl, base + ext, adapter_name=ad); written.append(base + ext)
        except Exception as ex: print(f"{ad} not written: {ex}")
    try:                                                      # the AAF writer needs Avid metadata on transitions: cuts only
        cuts_only = otio.adapters.read_from_string(otio.adapters.write_to_string(tl, "otio_json"), "otio_json")
        for t_ in cuts_only.tracks:
            for it in [x for x in t_ if isinstance(x, otio.schema.Transition)]: t_.remove(it)
        otio.adapters.write_to_file(cuts_only, base + ".aaf", adapter_name="AAF"); written.append(base + ".aaf (dissolves as cuts at their centre)")
    except Exception as ex: print(f"AAF not written: {str(ex)[:200]}")
    open(base + "_AE.jsx", "w").write(ae_script(job, cut, mb, name)); written.append(base + "_AE.jsx")
    with open(os.path.join(job["timeline"], f"cut_table_{name}.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["shot", "kind", "start_f", "end_f", "frames", "start_tc", "start_s", "length_s", "in_transition", "trans_frames",
                                        "size", "camera", "shake_px", "subject", "beat_off_f", "down_off_f", "beats_long", "devices", "time_fx", "source"])
        for s in cut["shots"]:
            t_in = trans.get(s["id"], {}); r = sr.get(s["id"], {}); y = syc.get(t_in.get("id"), {}); x = tf.get(s["id"], {})
            bl = next((q.get("beats") for q in sy.get("shots", []) if q["id"] == s["id"]), None)
            fx = "; ".join(([f"ramp x{x['ramp']['ratio']}"] if x.get("ramp") else []) + [f"freeze {z['frames']}f" for z in x.get("freeze", [])])
            m = mb.get(s["id"])
            w.writerow([s["id"], s["kind"], s["start"], s["end"], s["frames"], tc(s["start"], R), s["start_s"], round(s["frames"] / R, 3),
                        t_in.get("type", "start"), t_in.get("frames", ""), r.get("size", ""), ", ".join(r.get("camera", {}).get("moves", [])),
                        r.get("camera", {}).get("shake_px", ""), f"{r.get('subject_start', '')}>{r.get('subject_end', '')}" if r else "",
                        y.get("beat_off_f", ""), y.get("down_off_f", ""), bl, "; ".join(cl.get(s["id"], {}).get("devices", [])), fx,
                        f"{os.path.basename(m['path'])}@{m['in_frame']}" if m else "reference"])
    print("written:", *written, f"cut_table_{name}.csv", sep="\n  ")
    if o.match: print(f"matched back: {len(mb)} of {sum(1 for s in cut['shots'] if s['kind'] == 'footage')} footage shots")
    print("import into Premiere / Resolve: not tested by this tool")


if __name__ == "__main__":
    main()

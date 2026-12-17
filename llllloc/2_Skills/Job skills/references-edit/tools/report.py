"""REPORT: merge every read into timeline/edit.json and write the draft sheet EDIT_<name>.md beside the ref folder.

Usage: <work>/.venv/bin/python report.py <work>
The draft holds only measured numbers and the devices the tools named. The read (what each choice does, why this
footage sits here, what makes it land, research) is written by Claude on top of it, in the same file, after looking at
the cut sheets and key frames. Sections: SPEC, PACE, RHYTHM, STRUCTURE (to fill), CUT TABLE, CUT LOGIC, MUSIC SYNC,
TIME, CHECKS, FILES.
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common_edit import load_job, load_cuts, save_json, fps


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("work"); o = ap.parse_args()
    job = load_job(o.work); cut = load_cuts(job); R = fps(job); name = job.get("name", "ref")
    rd = lambda n: json.load(open(os.path.join(o.work, n))) if os.path.exists(os.path.join(o.work, n)) else {}
    pace, sync, sr, cl, tf, rc = rd("pace.json"), rd("sync.json"), rd("shots_read.json"), rd("cutlogic.json"), rd("timefx.json"), rd("recreate.json")
    S = {r["id"]: r for r in sr.get("shots", [])}; C = {r["B"]: r for r in cl.get("cuts", []) if "B" in r}
    Y = {r["id"]: r for r in sync.get("cuts", [])}; TF = {r["id"]: r for r in tf.get("shots", [])}
    SB = {r["id"]: r for r in sync.get("shots", [])}
    trans_in = {t["between"][1]: t for t in cut["transitions"]}
    merged = []
    for s in cut["shots"]:
        t = trans_in.get(s["id"]); m = dict(s)
        m.update(read=S.get(s["id"]), in_transition=t, logic=C.get(s["id"]), sync=Y.get(t["id"]) if t else None, beats=SB.get(s["id"]), time=TF.get(s["id"]))
        merged.append(m)
    save_json(os.path.join(job["timeline"], "edit.json"), dict(schema="llllloc.timeline.edit/1", source=job["video"], fps=job["fps"], frames=job["frames"],
                                                               pace=pace, sync_totals=sync.get("totals"), beats_source=sync.get("beats_source"), shots=merged))
    st = pace.get("stats", {}); L = []
    L += [f"# EDIT — {name}", "", "Draft from the references-edit tools. Numbers are measured; `~` = estimate; the READ sections are written by Claude after the eye check.", "",
          "## SPEC", f"- File: `{job['video']}`", f"- {job['width']}x{job['height']}, {job['fps']['num']}/{job['fps']['den']} fps ({R:.3f}), {job['frames']} frames, {job['frames'] / R:.3f} s, VFR: {job.get('vfr')}",
          f"- Shots {st.get('shots')} (footage {st.get('footage_shots')}, flashes {st.get('flashes')}), transitions {len(cut['transitions'])}: " +
          ", ".join(f"{k} {sum(1 for t in cut['transitions'] if t['type'] == k)}" for k in sorted({t['type'] for t in cut['transitions']})),
          f"- False proposals dropped: {len(cut.get('false_proposals', []))}. Eye check list: {cut.get('eye_check')}", "",
          "## PACE", f"- ASL {st.get('asl_s')} s, MSL {st.get('msl_s')} s, MSL/ASL {st.get('msl_over_asl')}, IQR {st.get('iqr_s')} s, CV {st.get('cv')}",
          f"- Shortest {st.get('shortest')}, longest {st.get('longest')}", f"- Shots per 10 s: {pace.get('per10s')}",
          f"- Cuts per second: {pace.get('seconds', {}).get('cuts')}", f"- Energy per second (z): {pace.get('seconds', {}).get('energy')}",
          f"- Energy peaks at s {pace.get('peaks_energy_s')}, valleys at s {pace.get('valleys_energy_s')}", f"- Quarters: {pace.get('quarters')}",
          f"- Hook: {pace.get('hook')}", f"- Chart: `{os.path.join(o.work, 'pace.png')}`", "",
          "## RHYTHM", f"- Lengths (frames): {pace.get('lengths_frames')}", f"- In {pace.get('motif_unit')}: {pace.get('lengths_quantized')}",
          f"- Neighbour ratios: {pace.get('neighbour_ratios')}", f"- Autocorrelation of log length, lags 1-5: {pace.get('autocorr_log_len')}",
          f"- Accelerando runs (shot ids): {pace.get('accelerando')}; ritardando: {pace.get('ritardando')}", f"- Motifs: {pace.get('motifs')}",
          f"- Longest holds: {pace.get('longest_holds')}", "",
          "## STRUCTURE (READ: fill as time ranges with shot counts, what each part does to the viewer)", "", "",
          "## CUT TABLE", "| shot | kind | start f | frames | s | in | size | camera | beat off f | devices | time |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in merged:
        r = m.get("read") or {}; t = m.get("in_transition") or {}; y = m.get("sync") or {}; x = m.get("time") or {}
        fx = "; ".join(([f"ramp x{x['ramp']['ratio']} f{x['ramp']['start']}-{x['ramp']['end']}"] if x.get("ramp") else []) + [f"freeze {z['frames']}f" for z in x.get("freeze", [])])
        L.append(f"| {m['id']} | {m['kind']} | {m['start']} | {m['frames']} | {m['frames'] / R:.3f} | {t.get('type', 'start')}{' ' + str(t['frames']) + 'f' if t.get('frames', 1) > 1 else ''} | "
                 f"{r.get('size', '')} | {', '.join((r.get('camera') or {}).get('moves', []))} | {y.get('beat_off_f', '')} | {'; '.join((m.get('logic') or {}).get('devices', [])[:3])} | {fx} |")
    tot = sync.get("totals") or {}
    L += ["", "## CUT LOGIC (READ: why each footage sits where it does; confirm the named devices by eye)", "",
          "## MUSIC SYNC", f"- Beats from: {sync.get('beats_source')}, bpm {sync.get('bpm')}",
          f"- On the beat within 1 f: {tot.get('on_beat_1f')} (chance {tot.get('chance_1f')}); within 2 f: {tot.get('on_beat_2f')} (chance {tot.get('chance_2f')})",
          f"- Median offset {tot.get('median_off_f')} f, cut early share {tot.get('early_share')}, on the downbeat {tot.get('on_downbeat_1f')}, on hits {tot.get('on_hit')}", "",
          "## TIME", *[f"- shot {r['id']}: " + json.dumps({k: v for k, v in r.items() if k in ('freeze', 'duplicates', 'blended_frames', 'ramp') and v}) for r in tf.get("shots", []) if any(r.get(k) for k in ('freeze', 'duplicates', 'blended_frames', 'ramp'))], "",
          "## CHECKS", f"- Recreate: {rc.get('differing')} differing of {rc.get('frames_ref')} frames, runs {rc.get('runs')}" if rc else "- Recreate: not run", "",
          "## WHAT MAKES IT LAND (READ)", "", "## FILES",
          f"- `{os.path.join(job['timeline'], 'cuts.json')}`, `edit.json`, `edit_{name}.otio/.xml/.edl`, `cut_table_{name}.csv`, `shots/`",
          f"- Cut sheets: `{os.path.join(os.path.dirname(job['work']), 'Claude screenshots', 'edit')}`"]
    md = os.path.join(os.path.dirname(os.path.dirname(job["timeline"])), f"EDIT_{name}.md")
    text = "\n".join(str(x) for x in L) + "\n"
    if os.path.exists(md):                                    # a rerun keeps Claude's READ sections, refreshes the numbers
        import re
        old = open(md).read()
        for key in ("STRUCTURE", "CUT LOGIC", "WHAT MAKES IT LAND"):
            m = re.search(r"^## " + key + r" \(READ[^\n]*\n.*?(?=^## )", old, re.S | re.M)
            if m and len(m.group(0).strip().splitlines()) > 1:
                text = re.sub(r"^## " + key + r" \(READ[^\n]*\n.*?(?=^## )", lambda _: m.group(0), text, count=1, flags=re.S | re.M)
    open(md, "w").write(text); print("wrote", md); print("wrote", os.path.join(job["timeline"], "edit.json"))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""SONG ID: which songs, how many, where each starts and ends. python songid.py <timeline> [--file stems/music.wav] [--win 12 --hop 6]

Sends 12 s windows (hop 6 s) of the MUSIC stem (never the VO: no client speech leaves the Mac) to Shazam through shazamio
(MIT, unofficial reverse-engineered API: may stop working or rate-limit with 429; one window at a time, 1.5 s apart).
Groups windows by track id -> songs with first and last window, the offset Shazam gives inside the song (matches.offset, s),
which tells where in the original the edit starts. A window with no match is printed as a gap (score music, library, or too masked).
AcoustID (fpcalc) is the second route: its free key is non-commercial, allowed (task-research TOOL HUNT, 14 Dec 2026), not wired here yet.
Coarse edit map: a jump in (offset in song - window time) between two windows = a cut, loop or switch there (place known to about 6 s). Each is checked against edits.py beat-grid breaks and sections.json changes: supported or unconfirmed (Shazam can land on a repeat of the same passage). Run music.py and edits.py first.
--reuse recomputes from the saved windows without new Shazam calls. Writes <timeline>/audio/read/songs.json.
"""
import argparse, asyncio, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load, read_json, write_json, tl


async def run(path, win, hop):
    from shazamio import Shazam
    import soundfile as sf
    x, sr = load(path); sh = Shazam(); rows = []; tmp = tempfile.mkdtemp()
    for s in np.arange(0, max(1e-3, len(x) / sr - 3), hop):
        seg = x[int(s * sr): int((s + win) * sr)]
        if np.sqrt(np.mean(seg ** 2)) < 1e-3: rows.append({"t": float(s), "match": None}); continue
        p = os.path.join(tmp, "w.wav"); sf.write(p, seg, sr)
        try: r = await sh.recognize(p)
        except Exception as e: rows.append({"t": float(s), "error": str(e)[:80]}); await asyncio.sleep(5); continue
        tr = r.get("track"); m = (r.get("matches") or [{}])[0]
        rows.append({"t": float(s), "match": {"key": tr.get("key"), "title": tr.get("title"), "artist": tr.get("subtitle"), "offset_in_song_s": m.get("offset"),
                                               "isrc": tr.get("isrc"), "genre": (tr.get("genres") or {}).get("primary")} if tr else None})
        await asyncio.sleep(1.5)
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("timeline"); ap.add_argument("--file"); ap.add_argument("--win", type=float, default=12); ap.add_argument("--hop", type=float, default=6); ap.add_argument("--reuse", action="store_true", help="recompute from the saved windows, no new Shazam calls")
    a = ap.parse_args(); P = tl(a.timeline); path = a.file or os.path.join(P["stems"], "music.wav")
    prev = read_json(os.path.join(P["read"], "songs.json")) if a.reuse else None
    rows = prev["windows"] if prev else asyncio.run(run(path, a.win, a.hop)); songs = {}
    for r in rows:
        m = r.get("match")
        if m:
            s = songs.setdefault(m["key"], {**m, "first_window_s": r["t"], "last_window_s": r["t"], "windows": 0, "offsets": []})
            s["last_window_s"] = r["t"]; s["windows"] += 1; s["offsets"].append((r["t"], m["offset_in_song_s"]))
    # COARSE EDIT MAP from Shazam alone: in an uncut stretch, (offset in the song - window time) stays constant. A change of more than
    # 1 s between two windows = an edit between them (cut, loop or switch). Each window covers 12 s: the place is known to about 6 s;
    # edits.py --original finds the exact point once he has the song.
    coarse = []
    ms = [r for r in rows if r.get("match") and r["match"].get("offset_in_song_s") is not None]
    for p_, n_ in zip(ms[:-1], ms[1:]):
        d0 = p_["match"]["offset_in_song_s"] - p_["t"]; d1 = n_["match"]["offset_in_song_s"] - n_["t"]
        if p_["match"]["key"] != n_["match"]["key"]: coarse.append({"between_s": [p_["t"], n_["t"] + a.win], "kind": "switch to " + str(n_["match"]["title"])})
        elif abs(d1 - d0) > 1.0: coarse.append({"between_s": [p_["t"], n_["t"] + a.win], "kind": ("section cut (skips %.1f s)" if d1 > d0 else "loop or repeat (back %.1f s)") % abs(d1 - d0), "song_from_s": round(p_["match"]["offset_in_song_s"] + (n_["t"] - p_["t"]), 1), "song_to_s": round(n_["match"]["offset_in_song_s"], 1)})
    E = read_json(os.path.join(P["read"], "edits.json"), {}) or {}; S = read_json(P["sections"], {}) or {}
    marks = [b["t"] for b in E.get("beat_grid_breaks", [])] + [x["start"] for x in S.get("sections", [])[1:]]
    for c in coarse:                                                              # Shazam can land on a repeat of the same passage
        lo, hi = c["between_s"][0] + a.win / 2, c["between_s"][1] - a.win / 2
        near = [m for m in marks if lo - 1 <= m <= hi + 1]
        c["check"] = ("supported: a beat-grid break or section change at %s s" % ", ".join("%.1f" % m for m in near)) if near else "unconfirmed: no break or section change there (maybe a repeat of the same passage)"
    out = {"schema": "llllloc.sound.songs/1", "coarse_edits": coarse, "source": os.path.abspath(path), "windows": rows, "songs": list(songs.values()),
           "count": len(songs), "note": "edit start in the song ~ offset_in_song_s - window time; confirm edges with edits.py --original"}
    write_json(os.path.join(P["read"], "songs.json"), out)
    for s in songs.values(): print("%-40s %-25s windows %d  %.0f-%.0f s  offsets %s" % (s["title"], s["artist"], s["windows"], s["first_window_s"], s["last_window_s"] + a.win, s["offsets"][:4]))
    print("songs:", len(songs), "| unmatched windows:", sum(1 for r in rows if not r.get("match")))
    for c in coarse: print("  coarse edit between %.0f and %.0f s: %s | %s" % (c["between_s"][0], c["between_s"][1], c["kind"], c["check"]))
    if not coarse and songs: print("  no edit seen between windows (offsets run straight): the song plays uncut, or the edits sit inside 6 s")


if __name__ == "__main__":
    main()

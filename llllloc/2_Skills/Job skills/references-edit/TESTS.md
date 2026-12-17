# Tests: llllloc:references-edit (rebuilt 12 Dec 2026)

1. He drops a 60 s social cut mp4: "break this down". Expect: setup_edit, features, edit_cuts with the eye pass on every cut sheet, sync (with --words when there is VO), timefx, pace, shots --ocr, cutlogic, export, recreate, report; EDIT_<name>.md with structure as time ranges, cut table, the devices confirmed by eye, on-beat share against chance; timeline/cuts.json written first for the other video skills; research on the editor.
2. He drops a music video: "I want this rhythm for the Lotus edit". Expect: the same read, then CONSULT: shot lengths in beats, the motifs and the sync rule handed to llllloc:tool-premiere-pro with the FCP XML skeleton; no footage or music reused.
3. He drops his own cut with its Premiere rushes: "rebuild this timeline". Expect: export.py --match on the rushes, recreate.py with 0 differing frames outside named time effects, the XML and the cut table, "not import-tested" until opened.
4. A film where all four video skills load: edit's cuts.json first, then sound, colour, motion read it; sync.py takes sound's beats.json.
5. After a read: "make me a 30 s edit like this". Expect: profile.py rules shown with their p values, fit.py --length 30 (with the new music's beats when given), the slot plan, the slate preview and the timeline, the refit self-check named.
6. "Cut it like the Atlas vlog, 45 s, on this new song, with this VO". Expect: fit.py with the song's beats.json and the VO words, FIT_<name>.md with COPIED, ADAPTED, DROPPED and CHECKS (trigger habit kept on the new beats, holds on the VO key lines, devices in frames), the slate preview with the music, the timelines.
Tool check: `python3 -I tools/selftest.py <empty scratch folder>` prints SELFTEST PASS.

Must NOT trigger:
- A pure motion graphics loop with no cut ("what easing is this"): llllloc:references-motion.
- "mix the VO louder" or a track with no picture: llllloc:references-sound.
- A script or shot list ask with no video.

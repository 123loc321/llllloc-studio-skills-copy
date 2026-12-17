# Tests: llllloc:references-sound (rebuilt 12 Dec 2026)

1. He drops a 30 s brand film mp4: "copy the sound of this". Expect: references-edit cuts.json used if present, setup_read, loudness (ffmpeg agrees), stems with the null residual, music grid with two trackers, songid on the music stem only, edits.py (and a line asking for his copy of the song when one is found), levels with the VO-over-music dB and the ducking verdict, sfx spotting table with offsets to cuts, hero hits checked by ear, vo words and WPM, SOUND_<name>.md and SOUND-SPEC_<name>.md in the job, research on the music and the sound designer.
2. He drops a track and its edited ad version: "how did they cut the music". Expect: edits.py --original, every edit point with bar.beat and kind, the fade shapes, the cut-down ratio.
3. "Analyze the sound" on a trailer with heavy hits. Expect: sfx.py stacks with the estimate warning, on-beat sweeteners from the music stem, silences before hits, families and density.
4. His own mix: "is this good". Expect: loudness against the delivery target first, the ladder and ducking, the weak layer named.
5. "what chords and what reverb is on this" on a music clip. Expect: chords.py with bars and Roman numerals, space.py RT60 with its decay count and confidence, the drive profile with the timbre caution.
6. "use this reference's sound on my 30 s cut" with a new song. Expect: sound_profile.py rules with their tests, fit.py on the new song and length with --cuts, music_fit.wav, beats.json and sections.json on the film clock, the cue sheet with COPIED, ADAPTED and DROPPED.
Tool check: `python3 -I tools/selftest.py <scratch> --tier both` (reruns itself in the locked venv) prints SELFTEST PASS (17 tier-1 checks) and the tier 2 error bars; `selftest_mind.py <scratch>` prints SELFTEST MIND PASS.

Must NOT trigger:
- "write an SFX prompt for a whoosh" with no reference (llllloc:task-prompt).
- "do the sound design on my Premiere edit" with no reference (llllloc:task-sound-design).
- A silent motion graphic (llllloc:references-motion only).

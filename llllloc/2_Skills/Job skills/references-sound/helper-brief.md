# Helper brief (references-sound): read one part of a sound reference

Fill every <...> before sending. The lead runs setup, loudness and stems first (one split for everyone), then starts the helpers in one tool block: MUSIC (grid, songs, edit map), SFX (spotting, stacks, sync), MIX AND VO (ladder, ducking, words).

Goal: read the <MUSIC | SFX | MIX AND VO> of <ref> so it can be rebuilt exactly. Depth: <SKIM | FULL>. His words for this job: <quote>.

## Paths
- Timeline: `<job>/*_CLAUDE/2_References/<ref>/timeline/` (mix.wav, stems/, cuts.json if references-edit made it).
- Tools: `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-sound/tools/`, run with `$HOME/.venvs/references-sound/bin/python <tool>.py <timeline>`. Each tool says its use in its first lines: read them, do not guess flags.
- Method: `$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/references-sound/method.md`. Read THE READ ORDER and the section of your part first.
- The original song, if he has it: <path or none>.

## Steps
- MUSIC: `music.py --file <timeline>/audio/stems/music.wav`, `songid.py`, `edits.py [--original ...]`. Listen to each edit point on the music stem.
- SFX: `sfx.py --clap`. Listen to every hero hit on the effects and music stems; write heard layers beside the measured stack.
- MIX AND VO: `loudness.py --file ... --name ...` per stem, `levels.py`, `vo.py [--lang ..]`.

## Your files (write only these)
`timeline/audio/read/<your tool>.json` and your report. Never another helper's files, never `llllloc/`, never the stems (the lead made them).

## Rules
- Numbers from tools only. `~` by ear, `unknown` when nothing reads it. Observations, inferences and unknowns in separate sentences.
- One pass per measure, never chased. A miss is named with its time and cause.
- Only the music stem goes to Shazam. Never delete: move into `_CLAUDE/_DELETE/<date>_<what>/`.

## Report to the lead (under 700 words)
MUSIC: songs, BPM and the octave call, meter, sections with bars and energy, every edit point `t | bar.beat | kind | transition`, start, end. SFX: the spotting table `t | class | stack | peak | to cut ms | to beat ms`, families and density, what you heard. MIX AND VO: loudness, ladder, ducking, VO pace and tone. Then the checks and what is not done.

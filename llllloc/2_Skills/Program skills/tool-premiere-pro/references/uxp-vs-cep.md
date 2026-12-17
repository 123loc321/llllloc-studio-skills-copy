# UXP or CEP: which Premiere bridge for which job (tested 7 Dec 2026)

Contents: 1 Setup. 2 The verdict table (reads). 3 Rules. 4 Write tests on a scratch project. 5 Not tested yet. 6 Three-way: py-premiere beside UXP and CEP.

Tested live, read-only, on premiere-pro-mcp 1.32.0 (npm server), Premiere 2027 27.0.0, both bridges connected. His words, 7 Dec 2026: "any of them is better, faster, more efficient, more accurate, more reliable, more complete than the one we are using now ... let's prioritize use them".

## 1 Setup
- CEP is the older panel (Window > Extensions > MCP for Adobe Premiere Pro). It is always on and covers almost every job.
- UXP is the newer panel (Window > UXP Plugins > MCP for Adobe Premiere Pro). It needs the bridge token from `~/Library/Application Support/premiere-pro-mcp-npm/UXP-TOKEN.txt` typed into the panel once, then Connect. Check it with `verify_premiere_connection` backend `uxp` before a UXP call. Not ready: use CEP.
- Two Claude windows share one UXP port. A UXP check can fail while the other window holds it: wait, check again once.

## 2 The verdict table
| Job | Use | Why (what was seen) |
|---|---|---|
| Read a sequence that is NOT the active one | UXP `inspect_sequence_structure_uxp` with `sequence_id`, `inspect_sequence_timing_by_guid_uxp` | Read all clips of V3.6 while V3.7 stayed active. CEP must switch the active sequence first, which changes what he sees |
| Clip speed, reversed, disabled, adjustment layer, offline flags | UXP `inspect_sequence_structure_uxp` | CEP `get_active_sequence` shows none of these. UXP found speeds 1.77, 0.8, 1.33 and 20 of 24 clips disabled |
| Clip node ids, transitions, sync offsets | CEP `get_active_sequence` | UXP shows no CEP node ids and no transitions |
| Whole bin tree with color labels (bin check 4b, pink label check) | UXP `inspect_project_tree_uxp` | One call, every item with its label index (11 = pink). CEP lists one bin per call, no labels |
| Are there caption tracks | UXP `inspect_caption_tracks_uxp` | A real count. CEP says it cannot tell. Caption TEXT: still py-premiere (0b), UXP has no text |
| Sequence settings (frame rate, sample rate, channels) | CEP `get_sequence_settings` | UXP gives frame size and timebase only |
| Effect values (Scale, Position, Opacity, Blend) | CEP `list_clip_effects` | UXP lists parameter names only, never values |
| Seconds to ticks, frames, timecode | CEP `convert_timeline_time` | Same ticks as UXP, runs with no Premiere, does drop frame |
| All offline media in the project | CEP `get_offline_media` | One call with paths. UXP only per item |
| Markers | either | Both read the same. UXP adds GUIDs and type filters |
| Proxy state | either | Same answer. UXP adds the offline flag |
| Transition names | the list that matches the write tool | CEP: display names (QE, experimental). UXP: exact match names for `add_video_transition_uxp` |
| Playhead and a change counter | UXP `get_uxp_state` | Playhead 34.52 s matched his screen. `revision` rises when he edits: read it before and after to see if he touched the project |

## 3 Rules
- IDs do not cross. A UXP GUID fails in CEP tools ("Item not found") and a CEP node id fails in UXP tools. Do a whole task on one bridge, or read the item again on the other bridge.
- Speed per tool was not measured (the performance tool gives one median for all calls, about 0.14 s). Pick by completeness, not speed.
- Writes: section 4 says which bridge wins each job. A UXP write with an inspect step needs the snapshot passed back unchanged.

## 4 Write tests on a scratch project (7 Dec 2026, his "Yes, scratch test")
A py-premiere project with two ffmpeg test clips, opened beside his a client project (open_project keeps other projects open), closed without saving. His project was read before and after: same 24 clips, times, speeds, on/off states, no markers, same playhead.

| Write job | Use | What was seen |
|---|---|---|
| Copy clips between sequences WITH their effects and keyframes | UXP `copy_clips_between_sequences_uxp` (inspect, then apply) | Verified, one undo, Gaussian Blur came along. CEP has nothing like it. Trap: inspect returns the snapshot's clip keys in camelCase, apply wants snake_case (`media_type`, `source_track_index`...): convert them |
| Bins, colour labels, moving items | UXP `organize_project_items_uxp` | create_bin, set_color 11 (pink), move: each verified with a before and after read, undoable. Leave `parent_bin_id` out for the root: the root GUID fails and leaves a recovery flag |
| Markers | UXP `manage_markers_uxp` | Verified and normally undoable. CEP `add_marker` works but its undo is not verified and blocks the undo tools |
| Add a video or audio effect | UXP `manage_clip_effects_uxp` (match name from `catalog`) | Verified, undoable, official API. CEP `apply_effect` also works (QE). Enhance Speech is in neither list: by hand |
| Trim a clip | CEP `trim_clip` | Trims the linked sound too, verified. UXP `transform_track_item_uxp` trims the picture only (sync breaks), and end plus out in one call gave a wrong result (end 4 s, not 8 s) without saying failed. One field per call if UXP is ever used |
| Slip a clip | CEP `slip_edit` | Moves linked sound too, one step. UXP slip is verified but picture only and two undo steps: fine for a graphic with no sound |
| Place a clip | CEP `overwrite_clip` | Checks its own placement. UXP `edit_timeline_uxp` lands right but says not verified |
| Transitions | CEP `add_transition_to_clip` | UXP refuses on Premiere 27.0.0 (hasVideoTransition missing) |
| Export a still frame | CEP `export_frame` | UXP refuses on Premiere 27.0.0 (no frame.export) |
| Duplicate a sequence (version archive, 4b) | CEP `duplicate_sequence` | Gives the node id `move_item_to_bin` needs. UXP clone gives the same copy (names, edits, mute carried) |
| Sequence in and out | either | UXP snaps to the nearest frame and says so (9.5 s became 9.52 s) |
| Track rename | either | Both verified |
| Track mute | either | UXP also reads the mute of a non-active sequence |

## 5 Not tested yet
- Need an approved workspace folder (Choose folder in the UXP panel, his click, chosen once and remembered): save_project_uxp, import_project_media_uxp, relink, import_transcript, metadata fields. Skipped on 7 Dec 2026 by his choice ("let's just skip it for now"): saves and imports stay on CEP and py-premiere. A test folder with a test project waits at ~/Documents/Premiere UXP workspace.
- Exports: encode_media_uxp, AAF, interchange.
- AI and slow: transcribe_clip_uxp, scene and object-mask detection. Transcript read and search: no clip with a transcript yet.
- Edits not tried: ripple delete, split edit, slide, duplicate_track_item, subclip, proxies, growing media, colour conformance, sequence settings, work area.
- Never on his machine without his word: manage_app_preferences_uxp (it changes Premiere for every project).

## 6 Three-way: py-premiere beside UXP and CEP (7 Dec 2026, his words: "do this")
Tested on a copy of his saved a client .prproj (file hash unchanged before and after). The saved file was from 11:49 and had no V3.7: that sequence was unsaved work, visible only to UXP and CEP.

| Job | Winner | What was seen |
|---|---|---|
| Anything not saved yet (the sequence he is cutting now, edits since the last save) | UXP or CEP (sections 2 and 4) | py-premiere sees only the saved file: V3.7 did not exist for it |
| A sequence that is not active, speeds, disabled clips | UXP when the project is open in Premiere (unsaved work counts); py-premiere for a project file not open (skill 0b) | V3.6 from py-premiere matched UXP live to the frame: same 9 V1 clips, speeds 1.77, 0.8, 1.33, 20 clips off |
| The whole bin tree with colour labels | UXP (project open), py-premiere (file not open) | py-premiere: all 372 items with labels in 0.09 s. UXP: one call, up to 512 items (my test asked for 60) |
| Caption text and times | py-premiere | The only tool that reads caption text (1,990 cues on a client). UXP counts caption tracks only, CEP reads none |
| Many projects at once, or Premiere closed or busy | py-premiere | 206 projects in 18 s earlier today |
| Effect values that were never changed (default Motion, Opacity) | CEP | py-premiere does not store untouched defaults (V3 clip showed no components) |
| Writes in a closed file (markers, bins, labels, imports across files) | py-premiere | Next version file, never over the original (skill 0b) |
| Writes in the open project | UXP or CEP per section 4 | py-premiere never writes a file Premiere has open |

Speed, read: py-premiere parsed the whole project and answered every question above in 0.09 s. UXP and CEP speed per tool was not measured (section 3); they see the live state.

# APP HOMES

Where a project lives in each app. Part of `llllloc:task-create-new-project-folder` EVERY APP. Read the row of the app, then only its section.

| App | Home (his area) | Job folder | Work file | How it is made |
|---|---|---|---|---|
| Figma | `Office Work` or `Personal work`, his call | `YYMMDD_Client_Project` | Design, FigJam or Slides file | `figma_folder.py`, then connector |
| Magnific | project `loc`, always | inside `loc` | space | connector |
| RunningHub | My Projects | at the root | canvas | Ego Lite, then connector |
| ComfyUI | Workflows panel | `<Client>/<Job>/<Model>` | workflow | `push_to_panel.py` |
| Atlas_Rust (replaces Atlas, 12 Dec 2026) | the app's own `Libraries/` folder (`~/Library/Application Support/Atlas_Rust/Libraries/`): it makes libraries only there | one library named `YYMMDD_Client_Project` | one library | Atlas_Rust connector `lib.create {name}` (tested on a test copy 12 Dec 2026); its path goes in the job's map row. Never `lib.open` while he works in the app |
| A Mac program (Premiere, AE, Cavalry, DaVinci and so on) | the Mac project folder | `*_PROJECT FILES/` | its own subfolder | its tool skill |

## FIGMA

Connector rules: `llllloc:tool-figma`. Script: `python3 -I "$HOME/Desktop/Claude/llllloc/2_Skills/Job skills/task-create-new-project-folder/figma_folder.py"`. It clicks in Ego Lite and reads the place numbers from the map. The connector cannot make folders.

```
- [ ] 1 Existing folder looked for
- [ ] 2 Place said by him or confirmed
- [ ] 3 Folder id in hand (EXISTS or MADE)
- [ ] 4 File made inside it, seen with --files
- [ ] 5 Map rows and link file written
```

1. Look in the LINKS rows, then `office --list` and `personal --list`. Compare the client and project words: his Figma date can differ from the Mac folder's. Found: use it, its id is in its link, or `--make` with its exact name returns `EXISTS` (a name with no date: open it in Ego). Maybe the same job: ask.
2. No folder: `Office Work` or `Personal work` is his call, like TOP RULE 2. One box together with the Mac place when both are new.
3. `<place> --make "<name>"`, the Mac folder's exact name. Run it with a 2 min limit.
   - `MADE` / `EXISTS`: go on.
   - `LOGIN`: Ego Lite is signed out. Open it, he signs in as the the studio account, then run again. Never type or submit his login.
   - `STOP`: read the cause. After "Create was clicked" or a time-out, `--list` first, never a blind second run. Two failed runs: he makes the folder and pastes the link. Never leave the file loose in Drafts.
   - `--empty-ok` only when the place truly holds no folder yet.
4. Load `figma-create-new-file`, check `whoami` shows his Pro team, then `create_new_file` with `projectId` = the folder id. Only the type he asked for. Name: his word, else `Client_Project` with no date, plus ` board` for FigJam or ` deck` for Slides. `<folder id> --files` must show it, else tell him.
5. LINKS rows for the folder and each file, and the `.webloc` (`llllloc:tool-figma` section 12). Reply with both links.

## MAGNIFIC

1. `account_profile` first: the map row says which account holds the job. The account is shared. Touch only the project `loc`, never another person's project.
2. `folders_list` with `depth: 2`. His older folders have no date: match by words and use the one he has. None: `folders_create` with the Mac folder's name and `parentReference` = `loc`. List again, the folder must show inside `loc`.
3. `spaces_list` with `query`. No space: `spaces_create` with `folderReference` = the job folder. Name: the Mac folder's name. A second space of the job: `<YYMMDD_Client_Project>_<Part>`.
4. Check the new space's `projectReference` is the job folder, not `loc` or Personal.

## RUNNINGHUB

1. Connector `canvas_list` (personal root). A folder with the job's words: use its id.
2. None: Ego Lite, `https://rhtv.runninghub.ai/projects/canvas/me`, button `New Folder`, fill the box `Enter folder name` with the Mac folder's name, `Confirm`. The connector has no folder tool. Read the id with `canvas_list`. Signed out: he signs in.
3. `canvas_project_create` with `folderId`, one fresh `operationId`, `billingScope` personal. First canvas: the Mac folder's name. More canvases: `<CODE>_<Part>_V<n>`, `CODE` = the job's short code.
4. `canvas_list` with `folderId` must show it.

## COMFYUI

1. `comfy --where cloud --json cloud status` first: it renews the sign-in. Without it the panel list answers 401 (1 Dec 2026).
2. Folder: `<Client>/<Job>/<Model>`, his layout (`llllloc:tool-comfyui` PANEL). Client name with no date, `llllloc` for his own work. List the panel first and reuse his spelling of the client: today one client can sit under two names.
3. An empty folder cannot exist here. The folder appears with the first workflow the push script saves. No placeholder workflow to hold a folder.

## ADD A ROW

When a new app's home works: one row above, one section only if a step was not obvious, the same turn, delivered by `llllloc:task-skill-creator` DELIVER. No account name, id or link in this file: those go in the map.

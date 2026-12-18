---
name: tool-magnific
description: "How Magnific is driven on every job: a space, board, node, reference plate, style frame or generation. Runs when the user types its name or when /llllloc:router picks it for one request. Owns board rules, the default render (the 3-node draft lineup: Seedream 5.5 1K, GPT 2.6 Sunburst Low 1K, Nano Banana 3 1K), plate uploading and naming, the @file name tag, reference wiring, the fresh-prompt version rule, the download command (Mac plus Figma), the new-prompt-new-node rule, space creation, the image auto-run rule and the no-video rule."
---

# llllloc:tool-magnific

This skill owns the BOARD. `llllloc:task-prompt` owns the prompt text, the naming and the deck. Write the prompt there. Place it here. Runs only when he types its name or `/llllloc:router` picks it. When a Magnific tool is about to be called and this skill has not loaded, say so in one line and let him tag it.

## RULE 1 — EVERY IMAGE GENERATION LIVES ON A SPACE AND RUNS AT ONCE (6 Oct 2026). VIDEO NEVER RUNS HERE (7 Oct 2026)

- Video: never build a video node and never run a video on Magnific. He renders video on another site. The video prompt ships in the chat as a copy block (`llllloc:task-prompt` section 9).
- Every image generation is a node on the project's Magnific space, run on the board. Never generate with `images_generate` and bring the result back (19 Oct 2026, his words: make everything inside this space only).
- No space yet: create one with `spaces_create`, named after the project folder, inside his Magnific project `loc`, in the folder named after the job (9 Nov 2026, his words: "for the new magnific space please always put it in loc/ project name"). Folder missing or found, and its names: `llllloc:task-create-new-project-folder` `app-homes.md` MAGNIFIC (1 Dec 2026: Claude makes it). Never move his old spaces. Add its row to `llllloc/3_Project maps/Project map_Creatives.md` on the Mac the same turn (bare address) and say `Added: <project> SPACE link.`
- Build the nodes, then RUN every one at once, unasked, with the rule 4 settings. He never has to say run.
- Before the run: `account_balance`. The report line carries the settings and the cost.
- A board node that fails: fix its settings and run it on the board once more. A second failure goes through rule 6, and the reply names each such node.
- After the run: STOP. The board is the delivery (19 Oct 2026, his words). No download, no contact sheet, no model ranking, until he says `download`. The reply is the one-line board report.
- `DOWNLOAD` MEANS MAC PLUS FIGMA (20 Oct 2026, his words). The frames are the ones he names, else every node marked Approved.
  1. Drop each file already in the job's `1_VISUAL ASSET/From Magnific/`. Several versions of one item (v1, v2): only the newest, unless he names an older one (his words 23 Nov 2026). Nothing new: say so in one line and stop.
  2. Save the rest in the next free `ROUND <nn>/` (audio too: `llllloc:task-files-organize` THE MAGNIFIC RULE), named after the node. Download with `curl` on the Mac.
  3. Place them in Figma: a new section beside the last style-frame section, one frame per picture (`llllloc:tool-figma` 1b and 1c for colour and place). Upload from his Mac with `curl` to the Figma upload link.
  4. Never wait for his OK on this upload (20 Oct 2026, his words). Quote it in the chat before the `curl`. The Mac's safety check can still block it: then ask him once for `upload to Figma` and upload on his line.
  5. Check the Figma frames are filled. Report the frames as file cards plus the Mac folder path (`llllloc:task-sending-files`), and the Figma link.
- Never delete a node. Never rebuild his columns. Never re-run a node holding a result he has not rejected.
- "Usage limit for this tool" or "not enough credits": stop all runs. Do not retry. Say it in one line. The nodes stay built.

## RULE 2 — EVERY ATTACHED IMAGE IS TAGGED `@file name`, ALWAYS, UNASKED (12 Sep 2026)

Every image on a node is named in the prompt by its exact file name with the extension dropped. Never "reference image 1", never "the second picture". The tag is written when the prompt is written, in `llllloc:task-prompt`, so the deck and the node carry the same names. Outside Magnific, the platform's tag shape replaces it (`llllloc:task-prompt` section 6). A plate named by a hash or `image.png` gets a short name you invent (rule 3 shape), and you say so in one line.

The check: read the finished prompt and count the positional words. One present means the rule did not run.

## REFERENCES ARE WIRES PLUS MENTIONS (20 Oct 2026)

A plate reaches a generator only through a connection. Magnific's guide (`guides_get('spaces')`): a mention needs its connection, and a connection that feeds the prompt needs its mention.

1. Create the generator with a short seed prompt. Its id comes back.
2. `spaces_add_connection`: each plate's `output` into the generator's `reference` port. All connections in one call.
3. `spaces_patch_node` the full prompt into `patch.data.prompt`. Each plate is named as `@[<plate node id>:<plate name>:output]`. The plate name is the rule 2 tag.
4. Read the node with `spaces_get_nodes`: mentions in the prompt equal connections into the node. A mention without a connection, or a connection without a mention: fix it, read again.

## RULE 3 — PLATE NAMES ARE THE ADDRESS

`creations_finalize_upload` drops the file name. Every plate lands called "Creation", so the rename pass is not optional.

1. Pick the plates by eye (rule 5).
2. Convert to JPEG, longest edge about 2000 px.
3. `creations_request_upload`, PUT the bytes with curl, `creations_finalize_upload`. A failed PUT is never retried on the same URL. Request a fresh one. Finalize only after the PUT returns 200, never in the same tool block. The PUT runs with `curl` in Bash on the Mac (29 Oct 2026).
4. Put them on the board as named nodes in one `spaces_create_node` call: `nodeType: creation`, `name` in the shape below, `data.creationIdentifier`. A node is named when it is created, never later.
5. A plate already on the board with a bad name: `spaces_patch_node` with `name`, up to 20 per call.

Name shape: `CODE-CAT-NN_Word`, ASCII, 22 characters or fewer. `CODE` is the project code. `CAT` is the moodboard category: LT light, CG grade, CO costume, CA cast, EN environment, EL element or product, CM camera, TX texture. Past 22 characters the name truncates inside the mention. Use the same name the plate carries in his moodboard folder.

## RULE 4 — THE 3-NODE DRAFT LINEUP (13 Nov 2026; SD 1K 27 Nov; NB3 12 Dec)

Every image frame runs on these three draft nodes, unasked (his words, 13 and 27 Nov 2026). One panel per frame, three nodes in it, left to right in this order:

| Model | Slug | Settings |
|---|---|---|
| Seedream 5.5 | `seedream-5-5` | 1K (no quality switch). 2K only for a final or on his word. |
| GPT 2.6 Sunburst | `gpt-2-6` | Variant sunburst, Quality Low, 1K, Thinking HIGH (his fix 13 Nov 2026). |
| Nano Banana 3 | `imagen-nano-banana-3` | 1K, Thinking HIGH, Google Search on (his fix 18 Dec 2026). |

- NEWEST MODEL FIRST (12 Dec 2026, his words: "replace nano banana 2.1 with it ... always do that from now on"). Before the first node of a turn, `images_models_list`: a lineup model that carries `replacedBy` is swapped for its replacement, here and on every node, and the reply names the swap. Nano Banana 3 replaced 2.1 this way.
- Another model, size or quality only when he names it, for that job only. "GPT only" or "chat gpt low 2k" means one GPT 2.6 node, Low, 2K.
- Each node gets its OWN prompt, written for that model in `llllloc:task-prompt` (19 Oct 2026, his words). Content locked across the nodes, shape fitted to each.
- The model goes in `data.mode` as its slug, never `auto`. Naming traps: `imagen-nano-banana-2` is Nano Banana PRO, `-2-flash` the old NB2, `-2-1` the old NB2.1, `gpt-2-mini` the old GPT 2.5 — all out. Read the model back on the node.
- Variants (Sunburst, Flare) exist only on the GPT 2.5 and 2.6 family; GPT 2 has none. "GPT" or "chat gpt" with no number means GPT 2.6.
- QUALITY AND VARIANT ARE SET AT CREATE TIME (20 Oct 2026): a GPT node made without them runs at Medium. Every GPT create call carries `data: {mode: "gpt-2-6", variant: "sunburst", quality: "low", resolution: "1k", thinkingLevel: "high"}`. Every NB3 create call carries `data: {thinkingLevel: "high", useGoogleSearchTool: true}`. The read-back shows none of these, so the check is the create call: one missing, build the node again. After the run, read `metadata.variant` with `creations_get`. A duplicated node inherits its source's settings: check every copy.
- Aspect ratio: whatever HE set on his own node. Never change it. If the deck wants another shape, say so in one line. He crops in post.
- The cost line: `SD5.5 1K + GPT 2.6 Sunburst Low 1K + NB3 1K, <n> frames, <n> nodes, <n> credits`.

## RULE 5 — PICK THE PLATES BY EYE, NEVER BY FILE NAME

His moodboard folders hold up to twenty plates each. Build a contact sheet per folder on the Mac with the `sheet` tool of `llllloc:task-learn-video` (a name on each tile), write it into the project folder, and look. Then name the plate you picked and the one property you picked it for.

- Claude can see a render: `curl` the signed URL from `creations_get` or `creations_wait`. Look before asking him to describe it.
- Three to five plates per node: one grade, one light, one wardrobe or cast, plus the product. More than five averages into mud.
- The product plate rides on every node, so the product stays true in every frame.
- Clothes plates are flat packshots, never worn by a person: the client's real people must not leak into new characters (his words, 31 Oct 2026). No packshot: words only.
- Every plate gets an instruction in the REFERENCES line, ending with a line like "Take color, light and texture from these only, never their subject or framing."
- A render he praises for one property (texture, light, grade) becomes a plate: save it to `3_Art Direction/plates/` and name it in the rule 3 shape with the matching CAT (TX, LT or CG). A model copies a property from its own past render better than from words.

## RULE 6 — THE BOARD IS WRITTEN WITH THE spaces_* TOOLS (20 Oct 2026)

The board is written only through the connector, never by browser clicks (18 Dec 2026, his words: "never doing this again"): with `spaces_create_node`, `spaces_patch_node`, `spaces_add_connection` and `spaces_delete_connection`. Read Magnific's guide `guides_get('spaces')` once per thread before the first write.

- Nodes before connections. Create every node first, then add every connection, then patch the prompts.
- Every field goes in `data`: `patches: [{ nodeId, patch: { data: { prompt: '...' } } }]`. Never a JSON string.
- Read each result. `ok: true`: done, never repeat it. An error names what to fix: try once more. Still failing: say so.
- "Node not found" means a stale id from an earlier turn: read the board again.
- Verify with `spaces_get_nodes`: name, model, size, connections. The read-back never shows quality or variant (rule 4).
- A big `spaces_state` result is saved to a file: read it with a short script, never by eye.
- Never call `spaces_arrange_nodes`: it moves every node on the page.
- BOARD LAYOUT, ON EVERY ROUTE, connector or browser, image or video (19 Oct 2026, his words: always organize them like this; 17 Dec 2026: "fix it permanently"). Panels come with the first batch, never at the end. One panel per frame, named after the frame (`G1 Jump-Run`, `KR03 Rare-Drop`). Inside it, the lineup nodes in one row, left to right in the RULE 4 order (or the models he named, in his order). Rows stack top to bottom in frame order, 160 apart. Build it with `spaces_create_node`: first the panel (`nodeType: panel`), then each generator with `layout.groupId` set to that panel and `relativeToNodeId` the node before it, `direction: right`. PLATES AND GENERATORS ALIGN (31 Oct 2026, his marked screenshot: always): plates panels sit left of their row, every RIGHT edge on one vertical line. Generator panels: every row's first panel has its LEFT edge on a second line, 200 right of the first. All plates panels are purple (`#2B192D`), generator panels `#16222F`. Other hex shows blue. No nested panels. Old versions move out of the panel, renamed `OLD ...`.
- LAYOUT CHECK before every board report. By browser: `check(page)` in [tools/board_layout.mjs](tools/board_layout.mjs), which also builds the panels. By connector: `spaces_get_nodes`. Loose node, unnamed panel, overlap, OLD node in a live panel: fix, check again.
- EVERY BATCH IS ITS OWN GROUP (31 Oct 2026, his words: each batch in a different group node so i can review better). A new batch of prompts for a frame or person never joins an old panel. It gets a new panel in the same row, right of the row's last panel, named `<row name> Batch <n>`, same colour. Create it with `layout.relativeToNodeId` on that last panel, `direction: right`, `alignment: start`, its nodes with `layout.groupId` in the same call, chained `right`. Unchained, 5 or more nodes wrap to 2 lines.
- The board runner can fail at once (`spaces_run` returns `completed_with_errors`), GPT nodes most. A second failure is the only case for the API (rule 1): the same prompt through `images_generate`, rule 4 settings, results added back as `<node name> RESULT`. The API takes plates by position: `@names` become `@img1`, `@img2` in plate order.
- The connector cannot see the space (another account): stop, ask him to share it with the connector's account (edit).

## RULE 7 — A NEW PROMPT ALWAYS GETS A NEW NODE (9 Sep 2026)

A node is a version. Overwriting one leaves the old picture under a prompt that never made it. New frame or new version: create a fresh node with the rule 4 settings, then wire and prompt it (REFERENCES). His template nodes stay untouched. The node name carries the version when there is more than one: `FR 03 GPT v2`. An old version is renamed `OLD ...` and moved aside, never deleted. A node he duplicated by hand copies the prompt text and settings, not the connections: wire it again before it runs.

## RULE 8 — FRESH PROMPT, NEVER A GENERATED FRAME AS A PLATE (20 Oct, 9 Nov 2026)

Every AI pass loses quality: grain, blur and colour drift pile up (his words, 20 Oct and 9 Nov 2026). A fix, a new version, a variant, a re-do or a character swap follows FIX MEANS FRESH (`llllloc:task-prompt` section 3), never with a generated frame on a wire, not even an approved one of another frame. Only when he says edit the image: wire that clean master, never an edit of an edit, and end with texture lines (clean first-pass surfaces, no added noise, grain, blur, smudging, compression marks, over-sharpening or extra contrast).
CHECK before each run: every wire comes from a sheet or a source plate. A generated frame on a wire without his "edit" word: unwire it, rewrite the prompt fresh, check again.

## RULE 9 (RELIGHT AND GRADE) AND RULE 10 (4K)

A relight, a grade or a 4K re-render: read [relight-and-4k.md](relight-and-4k.md) first. Both rules live there in full.

## THE ORDER THAT WORKS

1. Prompts first, in `llllloc:task-prompt`: one fitted prompt per model per frame (the lineup, plus any model he named for this job).
2. Read the board. Find his own generator node per model. That is the pattern.
3. Pick the plates by eye off contact sheets.
4. Upload, then put the plates on the board as named creation nodes (rule 3).
5. Per frame: a NEW panel for this batch (RULE 6), fresh lineup nodes in it with the rule 4 settings. Never reuse a node that ran.
6. Wire source plates only (RULE 8 CHECK), then patch the full prompt with its mentions (REFERENCES).
7. Read every node back: mentions equal connections, no `<p>` in the text, the right slug and size, and every GPT create call carried the rule 4 settings. One missing: back to step 5 for that node.
8. RUN every node on the board (rule 1), only after the prompt patch returned `ok: true`, never in the same tool block as the patch: a refused patch still lets the run fire on the seed prompt (12 and 13 Nov 2026, about 685 credits lost). A node that fails twice is the only one that runs through `images_generate`.
9. LAYOUT CHECK passes (RULE 6), else back to step 5. Then report in one line: what is on the board, the settings, what it cost. Then stop (RULE 1).

Deeper cases: list `llllloc/4_Lessons/Programs/Magnific/` and read only the file that matches the job (16 Oct 2026, his words).
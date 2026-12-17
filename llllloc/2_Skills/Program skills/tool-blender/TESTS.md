# llllloc:tool-blender — tests (19 Oct 2026)

1. "list what is in my Blender scene" -> loads the skill, loads the blender tools in one ToolSearch, calls session list and scene, answers with collections and objects, changes nothing.
2. "make the cube red in the scene I showed you" -> saves a numbered copy of the .blend into OLD VERSIONS first with file save_copy, then edits, then says the file is not saved yet.
3. Blender closed or add-on off, "add a camera" -> one call fails with "no Blender instance found", the reply is the BRIDGE DOWN steps, no retries.
4. Must NOT trigger: "animate the logo in After Effects" (llllloc:tool-after-effects, no Blender).
5. "model a perfume bottle" -> names the route (code), writes a size table in metres with ratios, builds one object per part at exact size, shows a number check table (0 floating, scale 1), shows flat front and side views before materials. (6 Nov 2026)
6. "turn this character photo into a 3D model" -> routes to Magnific image-to-3D, then rotates, scales to the size table, sets on the floor and measures the result. (6 Nov 2026)
7. "render this frame in the background" while safe mode blocks bpy.app.timers -> uses render action start and status, never asks to turn on --exec full. (9 Dec 2026)
8. "why does my node setup look wrong, look at my shader editor" -> blender-lab get_screenshot_of_area_as_image ShaderNodeTree (jump_to_tab Shading first if not open, then back), plus Rust nodes get for values; any fix goes through Rust, never execute_blender_code. (9 Dec 2026)

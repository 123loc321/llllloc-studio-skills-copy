# TESTS — llllloc:tool-figcraft (5 Dec 2026)

Should trigger (router row: FigCraft):
1. "Build the storyboard for this job in FigCraft, not Figma."
2. "Open the figcraft file and apply the client notes as a new version."
3. "Export the FigCraft frames as JPG and bring frame 02 into After Effects."

Must NOT trigger:
4. "Update the storyboard in Figma." (llllloc:tool-figma)

Checks on a run: backup in FigCraft/Old before the first script; a new yellow section to the right, the old one red; CLI read-back numbers in the reply; nothing shared or published.

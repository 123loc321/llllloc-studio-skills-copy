#!/usr/bin/env python3
"""Find or make a folder in his Figma team through Ego Lite (his signed-in browser).

  figma_folder.py <place> --list
  figma_folder.py <place> --make "<YYMMDD_Client_Project>"
                                           (--empty-ok: the place really holds no folder yet)
  figma_folder.py <place> --files          files inside that folder

<place>: office, personal, or a Figma folder number. Never renames, moves, shares or deletes.
Prints one last line: LIST, FILES, EXISTS <id> <link>, MADE <id> <link>, LOGIN <space> or STOP <reason>.
"""
import json, os, re, subprocess, sys, time

# team and place numbers come from the LINKS rows "Office Work" and "Personal work" (the map stays on the Mac)
MAP = os.path.expanduser("~/Desktop/Claude/llllloc/3_Project maps/Project map_Creatives.md")
PLACES = {}
TEAM = ""
try:
    for key, row in (("office", "Office Work"), ("personal", "Personal work")):
        m = re.search(r"\| " + row + r", Figma team folder .*?/team/(\d+)/folder/(\d+)", open(MAP, encoding="utf-8").read())
        if m:
            TEAM, PLACES[key] = m.groups()
except OSError:
    pass

JS = r"""
const A = __ARGS__;
const url = id => `https://www.figma.com/files/team/${A.team}/folder/${id}`;
const task = await createTaskSpace(A.space); const page = task.page("p1");
const stop = async m => { await task.finish({ keep: [] }).catch(()=>{}); console.log("STOP " + m); process.exit(0); };
const names = () => page.evaluate(() => [...document.querySelectorAll('[role=group][aria-label*=", folder icon color:"]')]
  .map(e => e.getAttribute("aria-label").split(", folder icon color:")[0]));
const settled = async () => { let a = -1; for (let i = 0; i < 8; i++) { await page.waitForTimeout(1500);
  const b = (await names()).length; if (b === a && b > 0) return; a = b; } };
const idNow = async () => ((await page.url()).match(/folder\/(\d+)/) || [])[1];
try {
  await page.goto(url(A.parent)); await page.waitForTimeout(4000);
  if (/\/login/.test(await page.url())) { await task.handOff(); console.log("LOGIN " + task.spaceId); process.exit(0); }
  await page.waitForSelector("loc=role:button[name='Create']", { state: "visible", timeout: 20000 });
  if ((await idNow()) !== A.parent) await stop("Figma did not open the place folder");
  const parentName = (await page.title()).replace(/ [–-] Figma$/, "").trim();
  if (A.mode === "files") { await page.waitForTimeout(4000);
    const f = await page.evaluate(() => [...document.querySelectorAll('[role=list] button[aria-label]')].map(e => e.getAttribute("aria-label")).filter(t => /(Design|FigJam|Slides|Make|Spec|Buzz|Site) file$/.test(t)));
    await task.finish({ keep: [] }); console.log("FILES " + JSON.stringify({ folder: parentName, files: [...new Set(f)] })); process.exit(0); }
  await settled();
  // Figma adverts open as a box over the page: Escape closes them
  for (let i = 0; i < 3 && await page.evaluate(() => !!document.querySelector("[role=dialog]")); i++) { await page.keyboard.press("Escape"); await page.waitForTimeout(1000); }
  const all = await names();
  if (A.mode === "list") { await task.finish({ keep: [] }); console.log("LIST " + JSON.stringify({ place: parentName, folders: all })); process.exit(0); }
  if (!all.length && !A.emptyOk) await stop("no folder read in " + parentName + ", so a double cannot be ruled out");
  const same = all.filter(n => n.toLowerCase() === A.name.toLowerCase());
  if (same.length > 1) await stop(same.length + " folders already have this name");
  if (same.length === 1) {
    const at = await page.evaluate(n => { const g = document.querySelector(`[role=group][aria-label^="${n}, folder icon color:"]`);
      const h = g.querySelector("h1,h2,h3,h4,[role=heading]"); h.scrollIntoView({ block: "center" }); const r = h.getBoundingClientRect(); return [r.x + 20, r.y + r.height / 2]; }, same[0]);
    await page.waitForTimeout(800);
    await page.mouse.click(at[0], at[1], { label: "open the existing folder", clickCount: 2 });
    await page.waitForTimeout(4000);
    const id = await idNow(); if (!id || id === A.parent) await stop("the folder exists but did not open");
    await task.finish({ keep: [] }); console.log("EXISTS " + id + " " + url(id)); process.exit(0);
  }
  await page.click("loc=role:button[name='Create']", { label: "open Create menu" });
  await page.waitForSelector("loc=role:menuitem[name='Folder']", { state: "visible", timeout: 8000 });
  await page.click("loc=role:menuitem[name='Folder']", { label: "choose Folder" });
  const box = "[role=dialog] input[placeholder^='Ex.']";
  await page.waitForSelector("loc=css:" + box, { state: "visible", timeout: 8000 });
  // the last name of the Location line must be the place
  let where = ""; for (let i = 0; i < 10 && where !== parentName; i++) { await page.waitForTimeout(700);
    where = await page.evaluate(() => { const d = [...document.querySelectorAll("[role=dialog]")].find(e => /^Create new folder/.test(e.innerText));
      const m = d && d.innerText.match(/Location\s+([\s\S]*?)\s+Who has access/); return m ? m[1].split("\n").map(x => x.trim()).filter(x => x && x !== "/").pop() : ""; }); }
  if (where !== parentName) await stop("the dialog shows the place " + where + ", not " + parentName);
  await page.fill("loc=css:" + box, A.name);
  await page.click("loc=role:button[name='Continue']", { label: "continue to step 2" });
  const make = "xpath=//*[@role='dialog']//button[normalize-space(.)='Create']";
  await page.waitForSelector(make, { state: "visible", timeout: 8000 });
  await page.click(make, { label: "create the folder" });
  let id; for (let i = 0; i < 10; i++) { await page.waitForTimeout(1500); id = await idNow(); if (id && id !== A.parent) break; }
  if (!id || id === A.parent) await stop("Create was clicked but the new folder did not open: look before any retry");
  await page.waitForTimeout(2000);
  const t = (await page.title()).replace(/ [–-] Figma$/, "").trim();
  if (t !== A.name) await stop("opened a folder named " + t + ", id " + id);
  await task.finish({ keep: [] }); console.log("MADE " + id + " " + url(id));
} catch (e) { await stop("page error: " + String(e.message).slice(0, 300)); }
"""

def main(a):
    empty_ok = "--empty-ok" in a
    a = [x for x in a if x != "--empty-ok"]
    if len(a) < 2 or a[1] not in ("--list", "--make", "--files") or (a[1] == "--make" and len(a) != 3):
        print(__doc__); return 2
    if not TEAM:
        print("STOP the Office Work row is missing in " + MAP); return 1
    parent = PLACES.get(a[0].lower(), a[0])
    if not re.fullmatch(r"\d+", parent):
        print("STOP unknown place: " + a[0]); return 1
    name = a[2].strip() if a[1] == "--make" else ""
    if a[1] == "--make" and not re.fullmatch(r"\d{6}_[A-Za-z0-9][A-Za-z0-9 _&.()-]*", name):
        print("STOP name must be YYMMDD_Client_Project in plain letters"); return 1
    args = json.dumps({"team": TEAM, "parent": parent, "mode": a[1][2:], "name": name, "emptyOk": empty_ok,
                       "space": "figma folder %d" % int(time.time())})
    env = dict(os.environ, PATH=os.path.expanduser("~/.local/bin") + ":" + os.environ.get("PATH", ""))
    try:
        r = subprocess.run(["ego-browser", "nodejs"], input=JS.replace("__ARGS__", args), text=True,
                           capture_output=True, timeout=110, env=env)
    except subprocess.TimeoutExpired:
        print("STOP timed out: look in Figma before any retry"); return 1
    except FileNotFoundError:
        print("STOP ego-browser is not installed on this Mac"); return 1
    out = [l for l in (r.stdout + "\n" + r.stderr).splitlines() if re.match(r"(LIST|FILES|EXISTS|MADE|LOGIN|STOP) ", l)]
    print(out[-1] if out else "STOP no answer from Ego Lite: " + (r.stderr or r.stdout)[-300:])
    return 0 if out and not out[-1].startswith("STOP") else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

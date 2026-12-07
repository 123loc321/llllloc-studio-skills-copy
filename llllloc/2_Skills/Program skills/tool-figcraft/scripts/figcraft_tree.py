# Reads a FigCraft frame's full layer tree with figcraft-cli node.get, one batch per depth level.
import json, subprocess, sys
F, root, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
def get(ids):
    json.dump([{"command":"node.get","params":{"id":i}} for i in ids], open("_get.json","w"))
    lines = subprocess.run(["figcraft-cli","run","_get.json","--in",F],capture_output=True,text=True).stdout.splitlines()
    return [json.loads(l)["result"] for l in lines]
nodes = {}; level = [root]; calls = 0
while level:
    res = get(level); calls += 1; nxt = []
    for n in res:
        nodes[n["id"]] = n
        nxt += [c["id"] for c in (n.get("children") or []) if c["id"] not in nodes]
    level = nxt
def build(i):
    n = dict(nodes[i]); n["children"] = [build(c["id"]) for c in (n.get("children") or [])]; return n
json.dump(build(root), open(out,"w"), indent=1); print("cli calls", calls, "nodes", len(nodes))

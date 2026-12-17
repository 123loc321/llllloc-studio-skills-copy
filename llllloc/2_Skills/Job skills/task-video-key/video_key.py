"""Key a video on Comfy Cloud: transparent MOV, matte MP4 and green MP4 at the clip's own size, fps and frame count (7 Dec 2026).

Two modes, tested on 4 clips on 7 Dec 2026 (people with hair, two people and a swing, a CG kart with sparks, a diver):
  ltx   (default) LTX Video AlphaGen partner node. Best edges and hair, keeps EVERYTHING in front, no words.
        The node takes at most 10 s, so longer clips run in parts and are joined. About 30 credits a second up to 1080p.
  sam3  SAM 3.1 tracker started from words on the first frame, SDMatte for the edge. Keeps only what the words name.
        --seed-only first (about 1.3 credits): it saves the first-frame mask to look at before the full run.

Usage: ~/ComfyUI-Installs/loc/ComfyUI/.venv/bin/python video_key.py <clip> --out <folder> --name <short> [--mode ltx|sam3]
       [--words "man, girl, swing"] [--seed-only] [--panel "<Client>/<Job>/Video Keying"] [--resume <id,id,...>]
       --self-test   no cloud, no cost
Prints one JSON line at the end. Never overwrites a file.
"""
import argparse, json, math, os, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
import cv2
import numpy as np

SECRETS = os.path.expanduser("~/Library/Application Support/comfy-cli/secrets.json")
COMFY_BIN = os.path.expanduser("~/.local/bin/comfy")
PUSH = os.path.expanduser("~/Desktop/Claude/llllloc/2_Skills/Program skills/tool-comfyui/scripts/push_to_panel.py")
FFMPEG = next((p for p in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg") if os.path.exists(p)), "ffmpeg")
FFPROBE = FFMPEG.replace("ffmpeg", "ffprobe")
LTX_MAX_S = 10.0          # the LTX node refuses more than 10 seconds of video
SAM3_MAX_FRAMES = 300     # longest SAM 3.1 run tested well under this (72 frames); longer: cut the clip first
BAND = 9                  # px band around the SAM mask where the SDMatte edge is used (a client kart test, 30 Nov 2026)


def run(cmd, **k):
    r = subprocess.run(cmd, capture_output=True, **k)
    if r.returncode: sys.exit(f"{os.path.basename(cmd[0])} failed: {(r.stderr or b'')[-600:].decode(errors='replace')}")
    return r.stdout


def comfy(*a, timeout=300):
    r = subprocess.run([COMFY_BIN, "--where", "cloud", "--json", *a], capture_output=True, text=True, timeout=timeout)
    try:
        d = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        sys.exit(f"comfy gave no JSON for {a[0]}: {r.stdout[-300:]} {r.stderr[-300:]}")
    if not d.get("ok"): sys.exit(f"comfy {' '.join(a[:2])} failed: {json.dumps(d.get('error'))[:600]}")
    return d["data"]


class NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):   # never send his token to the storage site
        return urllib.request.Request(newurl)


def api(path, raw=False):
    for _ in range(3):
        s = json.load(open(SECRETS))["cloud_session"]
        req = urllib.request.Request(s["base_url"].rstrip("/") + path, headers={"Authorization": "Bearer " + s["tokens"]["access_token"]})
        try:
            b = urllib.request.build_opener(NoAuthRedirect).open(req, timeout=300).read()
            return b if raw else json.loads(b, strict=False)
        except urllib.error.HTTPError as e:
            if e.code != 401: sys.exit(f"Comfy Cloud answered {e.code} on {path}")
            comfy("cloud", "status")                  # renews the sign-in
        except OSError:
            time.sleep(5)
    sys.exit("could not reach Comfy Cloud, or the sign-in did not renew (NOT SIGNED IN)")


def probe(path):
    o = json.loads(run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_read_frames,color_space", "-of", "json", path]))["streams"][0]
    n, d = o["r_frame_rate"].split("/")
    return int(o["width"]), int(o["height"]), float(n) / float(d), o["r_frame_rate"], int(o["nb_read_frames"]), o.get("color_space", "unknown")


def parts(frames, fps, max_s=LTX_MAX_S):
    """[(start, count)]: full parts of a whole number of seconds (LTX bills every started second, 7 Dec 2026),
    the rest in the last part, which is kept at 1 s or more by borrowing from the part before."""
    per = max(1, math.floor(max(1, math.floor(max_s)) * fps))
    counts = [per] * (frames // per) + ([frames % per] if frames % per else [])
    one = max(1, round(fps))
    if len(counts) > 1 and counts[-1] < one:
        counts[-2] -= one - counts[-1]; counts[-1] = one
    out, s = [], 0
    for c in counts: out.append((s, c)); s += c
    return out


def graph_ltx(video, prefix):
    return {"1": {"class_type": "LoadVideo", "inputs": {"file": video}},
            "2": {"class_type": "LtxApiVideoAlphaGen", "inputs": {"video": ["1", 0], "seed": 42}},
            "3": {"class_type": "SaveVideo", "inputs": {"video": ["2", 0], "filename_prefix": prefix, "format": "auto", "format.codec": "auto"}}}


def graph_sam3(video, words, prefix, seed_only):
    g = {"1": ("LoadVideo", {"file": video}), "2": ("GetVideoComponents", {"video": ["1", 0]}),
         "3": ("CheckpointLoaderSimple", {"ckpt_name": "sam3.1_multiplex_fp16.safetensors"}),
         "5": ("ImageFromBatch", {"image": ["2", 0], "batch_index": 0, "length": 1})}
    last = None
    for i, w in enumerate(words):              # one SAM3_Detect per word on frame 1, joined with "or"
        t, d = f"t{i}", f"d{i}"
        g[t] = ("CLIPTextEncode", {"text": w, "clip": ["3", 1]})
        g[d] = ("SAM3_Detect", {"threshold": 0.4, "refine_iterations": 2, "individual_masks": False, "model": ["3", 0], "image": ["5", 0], "conditioning": [t, 0]})
        if last is None: last = [d, 0]
        else:
            g[f"o{i}"] = ("MaskComposite", {"destination": last, "source": [d, 0], "x": 0, "y": 0, "operation": "or"}); last = [f"o{i}", 0]
    g["7"] = ("MaskToImage", {"mask": last}); g["8"] = ("SaveImage", {"images": ["7", 0], "filename_prefix": prefix + "_seed"})
    if not seed_only:
        vid = lambda src, p: ("VHS_VideoCombine", {"images": src, "frame_rate": ["2", 2], "loop_count": 0, "filename_prefix": p, "format": "video/h264-mp4",
                                                   "pix_fmt": "yuv420p", "crf": 4, "save_metadata": False, "trim_to_audio": False, "pingpong": False, "save_output": True})
        g["9"] = ("SAM3_VideoTrack", {"detection_threshold": 0.5, "max_objects": 1, "detect_interval": 1, "images": ["2", 0], "model": ["3", 0], "initial_mask": last})
        g["10"] = ("SAM3_TrackToMask", {"object_indices": "", "track_data": ["9", 0]})
        g["11"] = ("MaskToImage", {"mask": ["10", 0]}); g["12"] = vid(["11", 0], prefix + "_sam")
        g["13"] = ("AILab_SDMatte", {"model": "SDMatte", "device": "Auto", "process_res": 1024, "transparent_object": False, "mask_refine": True, "sensitivity": 0.9,
                                     "mask_blur": 0, "mask_offset": 0, "invert_output": False, "background": "Alpha", "image": ["2", 0], "mask": ["10", 0]})
        g["14"] = ("MaskToImage", {"mask": ["13", 1]}); g["15"] = vid(["14", 0], prefix + "_sdm")
    return {k: {"class_type": c, "inputs": i} for k, (c, i) in g.items()}


def panel(api_graph, path_api, folder):
    """Write the UI file beside the run file and push it to his Workflows panel (llllloc:tool-comfyui PANEL)."""
    oi = api("/api/object_info")
    ops = [{"op": "add_node", "class_type": n["class_type"], "as": "n" + k, "allow_deprecated": True} for k, n in api_graph.items()]
    for k, n in api_graph.items():
        for i, v in n["inputs"].items():
            if isinstance(v, list): ops.append({"op": "connect", "from": f"n{v[0]}.{oi[api_graph[v[0]]['class_type']]['output_name'][v[1]]}", "to": f"n{k}.{i}"})
            elif "." not in i and i not in ("pix_fmt", "crf", "save_metadata", "trim_to_audio", "x", "y"): ops.append({"op": "set_widget", "node": "n" + k, "widget": i, "value": v})
    ui = path_api.replace("_api.json", "_comfy-ui.json"); opsf = path_api.replace("_api.json", "_ops.json")
    json.dump({"nodes": [], "links": [], "groups": [], "config": {}, "extra": {}, "version": 0.4, "last_node_id": 0, "last_link_id": 0}, open(ui, "w"))
    json.dump(ops, open(opsf, "w")); comfy("workflow", "apply", ui, "--ops", opsf); os.remove(opsf)
    r = subprocess.run([sys.executable, "-I", PUSH, ui, folder], capture_output=True, text=True)
    return (r.stdout.strip().splitlines() or ["NOT LISTED"])[-1]


def wait(pid, ids=""):
    end = time.time() + 1800
    while True:
        j = api(f"/api/jobs/{pid}")
        st = j.get("status")
        if st == "completed": return j
        if st in ("failed", "error", "cancelled"): sys.exit(f"run {pid} {st}: {json.dumps(j.get('execution_error') or j)[:600]}. Runs so far: {ids}")
        if time.time() > end: sys.exit(f"still waiting. Do not start again. Finish with --resume {ids or pid}")
        time.sleep(6)


def fetch(job, node, dest):
    o = (job.get("outputs") or {}).get(node) or {}
    f = next((x for key in ("images", "gifs", "videos", "video", "animated") for x in (o.get(key) or []) if isinstance(x, dict)), None)
    if not f: sys.exit(f"node {node} saved nothing. Outputs: {json.dumps(job.get('outputs'))[:500]}")
    open(dest, "wb").write(api("/api/view?" + urllib.parse.urlencode({k: f.get(k, "") for k in ("filename", "subfolder", "type")}), raw=True))
    return dest


def read_gray(path, w, h):
    return np.frombuffer(run([FFMPEG, "-nostdin", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=bicubic,format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"]), np.uint8).reshape(-1, h, w)


def band(sam, sdm):
    """SDMatte only near the SAM edge: solid inside, empty outside (sam, sdm are 0..255 uint8 frames)."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (BAND, BAND))
    out = np.empty_like(sam)
    for i in range(len(sam)):
        out[i] = np.minimum(np.maximum(sdm[i], cv2.erode(sam[i], k)), cv2.dilate(sam[i], k))
    return out


def write_outputs(clip, matte, w, h, rate, base, cs="unknown"):
    """Streams the clip frame by frame into the three encoders, so a long 4K clip never fills the memory."""
    n = len(matte)
    tags = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    inm = "bt709" if cs in ("bt709", "unknown", None) else "auto"     # untagged HD is Rec. 709; ffmpeg would guess 601
    enc = lambda pix, f, codec: subprocess.Popen([FFMPEG, "-v", "error", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{w}x{h}", "-r", rate, "-i", "pipe:0",
                                                  "-vf", "scale=out_color_matrix=bt709,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709", *codec, *tags, f], stdin=subprocess.PIPE)
    h264 = ["-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p"]
    outs = [enc("rgba", base + "_alpha.mov", ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]),
            enc("gray", base + "_matte.mp4", h264), enc("rgb24", base + "_green.mp4", h264)]
    dec = subprocess.Popen([FFMPEG, "-nostdin", "-v", "error", "-i", clip, "-vf", f"scale=in_color_matrix={inm}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    green = np.array([0, 255, 0], np.float32); sheet = set(np.linspace(0, n - 1, min(n, 12)).astype(int).tolist())
    tiles, soft, kept, area, done = [], 0, 0, [], 0
    for i in range(n):
        buf = dec.stdout.read(w * h * 3)
        if len(buf) < w * h * 3: break
        f = np.frombuffer(buf, np.uint8).reshape(h, w, 3); m = matte[i]
        outs[0].stdin.write(np.dstack([f, m]).tobytes()); outs[1].stdin.write(m.tobytes())
        a = m[..., None].astype(np.float32) / 255
        g = (f * a + green * (1 - a) + .5).astype(np.uint8); outs[2].stdin.write(g.tobytes())
        if i in sheet: tiles.append(cv2.resize(g[..., ::-1], (320, round(320 * h / w))))
        soft += int(((m > 25) & (m < 230)).sum()); kept += int((m > 25).sum()); area.append(float((m > 127).mean())); done += 1
    dec.stdout.close(); dec.wait()
    for o in outs:
        o.stdin.close()
        if o.wait(): sys.exit("ffmpeg could not write an output file")
    if done != n: sys.exit(f"the clip gave {done} frames, the matte has {n}")
    rows = [np.hstack(tiles[r:r + 6] + [np.zeros_like(tiles[0])] * (6 - len(tiles[r:r + 6]))) for r in range(0, len(tiles), 6)]
    cv2.imwrite(base + "_check.jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    return done, round(soft / max(1, kept), 3), round(min(area), 3), round(max(area), 3)


def self_test():
    for frames, fps in ((72, 24), (240, 24), (241, 24), (750, 25), (1, 30), (600, 23.976), (2399, 23.976)):
        p = parts(frames, fps)
        assert sum(c for _, c in p) == frames and all(c <= LTX_MAX_S * fps for _, c in p) and p[0][0] == 0, (frames, p)
        assert all(p[i][0] + p[i][1] == p[i + 1][0] for i in range(len(p) - 1))
        assert len(p) == 1 or p[-1][1] >= round(fps), (frames, p)
    assert [c for _, c in parts(600, 24)] == [240, 240, 120] and [c for _, c in parts(241, 24)] == [217, 24]
    assert [c for _, c in parts(72, 24, 1.5)] == [24, 24, 24]   # a 1.5 s limit becomes whole 1 s parts
    sam = np.zeros((2, 60, 60), np.uint8); sam[:, 20:40, 20:40] = 255; sdm = np.full_like(sam, 128)
    b = band(sam, sdm)
    assert b[0, 30, 30] == 255 and b[0, 2, 2] == 0 and b[0, 20, 30] == 128, "inside solid, outside empty, edge from SDMatte"
    g = graph_sam3("x.mp4", ["man", "girl", "swing"], "k", False)
    assert sum(n["class_type"] == "SAM3_Detect" for n in g.values()) == 3 and g["9"]["inputs"]["initial_mask"] == ["o2", 0]
    print("self-test passed")


def main():
    if sys.argv[1:] == ["--self-test"]: return self_test()
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("--out", required=True); ap.add_argument("--name", required=True)
    ap.add_argument("--mode", choices=("ltx", "sam3"), default="ltx"); ap.add_argument("--words", default="")
    ap.add_argument("--seed-only", action="store_true"); ap.add_argument("--panel"); ap.add_argument("--resume")
    ap.add_argument("--max-seconds", type=float, default=LTX_MAX_S, help=argparse.SUPPRESS)   # test hook: force parts
    a = ap.parse_args()
    if not os.path.isfile(a.clip): sys.exit(f"no such clip: {a.clip}")
    if not os.path.isdir(a.out): sys.exit(f"no such folder: {a.out}")
    words = [w.strip() for w in a.words.split(",") if w.strip()]
    if a.mode == "sam3" and not words: sys.exit("sam3 mode needs --words, one per part to keep, for example \"man, girl, swing\"")
    w, h, fps, rate, frames, cs = probe(a.clip)
    if a.mode == "ltx" and (max(w, h) > 3840 or min(w, h) > 2160): sys.exit(f"{w}x{h} is over 4K: LTX takes at most 3840x2160")
    if a.mode == "sam3" and frames > SAM3_MAX_FRAMES: sys.exit(f"{frames} frames: cut the clip to at most {SAM3_MAX_FRAMES} for sam3 mode")
    stem = os.path.splitext(os.path.basename(a.clip))[0]
    base = os.path.join(a.out, f"{stem}_KEY_{a.name}_{a.mode.upper()}")
    for ext in (("_seed.png",) if a.seed_only else ("_alpha.mov", "_matte.mp4", "_green.mp4")):
        if os.path.exists(base + ext): sys.exit(f"already there, not overwritten: {base + ext}. Use a new --name")
    st = comfy("cloud", "status"); before = st.get("credit_balance_credits")
    sub = st.get("subscription") or {}
    if sub.get("tier") != "PRO" or not sub.get("is_active"): sys.exit("Comfy Cloud is not an active PRO account: billing is his, at cloud.comfy.org/billing")
    tmp = tempfile.mkdtemp(prefix="video_key_"); t0 = time.time(); wf = os.path.join(a.out, "_workflows"); os.makedirs(wf, exist_ok=True)
    spans = parts(frames, fps, a.max_seconds) if a.mode == "ltx" else [(0, frames)]
    pids = a.resume.split(",") if a.resume else []          # ids of parts already run, in order; the rest start now
    if len(pids) > len(spans): sys.exit(f"--resume has {len(pids)} ids, the clip has {len(spans)} parts")
    panel_line = None
    for i, (s, c) in enumerate(spans):
        if i < len(pids): continue
        part = os.path.join(tmp, f"part{i}.mp4")
        run([FFMPEG, "-nostdin", "-v", "error", "-i", a.clip, "-vf", f"trim=start_frame={s}:end_frame={s + c},setpts=PTS-STARTPTS",
             "-an", "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p", "-r", rate, part])
        up = comfy("upload", part)["uploads"][0]["cloud_name"]
        g = graph_ltx(up, f"VKey/{a.name}_{i}") if a.mode == "ltx" else graph_sam3(up, words, f"VKey/{a.name}", a.seed_only)
        gf = os.path.join(wf, f"{stem}_KEY_{a.name}_{a.mode.upper()}_part{i + 1}_api.json"); json.dump(g, open(gf, "w"), indent=1)
        if a.panel and panel_line is None: panel_line = panel(g, gf, a.panel)
        pids.append(comfy("run", "--allow-spend", "--workflow", gf)["prompt_id"])
        print(f"run started: {pids[-1]}", file=sys.stderr, flush=True)
    mattes = []
    for i, pid in enumerate(pids):
        job = wait(pid, ",".join(pids))
        if a.mode == "ltx":
            m = read_gray(fetch(job, "3", os.path.join(tmp, f"m{i}.mp4")), w, h)
            if len(m) != spans[i][1]: sys.exit(f"part {i + 1}: LTX gave {len(m)} frames, the part has {spans[i][1]}: nothing written. Runs {','.join(pids)}")
            mattes.append(m)
        elif a.seed_only:
            seed = fetch(job, "8", base + "_seed.png"); after = comfy("cloud", "status").get("credit_balance_credits")
            print(json.dumps({"seed": seed, "credits": None if None in (before, after) else round(before - after, 1), "prompt_id": pid, "panel": panel_line})); return
        else:
            if not os.path.exists(base + "_seed.png"): fetch(job, "8", base + "_seed.png")   # keep the seed he already checked
            mattes.append(band(read_gray(fetch(job, "12", os.path.join(tmp, "sam.mp4")), w, h), read_gray(fetch(job, "15", os.path.join(tmp, "sdm.mp4")), w, h)))
    matte = np.concatenate(mattes)
    if len(matte) != frames: sys.exit(f"the matte has {len(matte)} frames, the clip {frames}: nothing written. Runs {','.join(pids)}")
    n, soft, amin, amax = write_outputs(a.clip, matte, w, h, rate, base, cs)
    after = comfy("cloud", "status").get("credit_balance_credits")
    print(json.dumps({"alpha": base + "_alpha.mov", "matte": base + "_matte.mp4", "green": base + "_green.mp4", "check": base + "_check.jpg",
                      "size": [w, h], "fps": rate, "frames": n, "parts": len(spans),
                      "ltx_billed_seconds": sum(math.ceil(c / fps - 1e-6) for _, c in spans) if a.mode == "ltx" else None, "seconds": round(time.time() - t0),
                      "credits": None if None in (before, after) else round(before - after, 1), "soft_share": soft,
                      "kept_share_min_max": [amin, amax], "prompt_ids": pids, "panel": panel_line}))


if __name__ == "__main__":
    main()

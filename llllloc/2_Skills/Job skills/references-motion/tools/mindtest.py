#!/usr/bin/env python3
"""MIND SELF-TEST with known answers for mind.py and refit.py. Run after any change: python3 -I mindtest.py <empty scratch folder>

A  A designed system as moves (2 shots, 1920x1080, 30 fps, 120 f): 6 cards enter left to right (x, gap 3 f, 18 f, (.16,1,.3,1)), 5 cards
   enter top to bottom (y, gap 4 f, 16 f), opacity leads each card by 2 f, a title pops with overshoot, 2 badges (a group of 2), every
   exit accelerates (.7,0,.84,0) for 10 f and ends on the cut, 5 noise moves with random curves and times.
   Must find: entrances decelerate and exits accelerate (rule), exits shorter (rule), both cascades even (rule) and ordered, opacity
   leads by 2 f (rule), exits end on the cut (rule), the badge pair not testable, the noise "follows the material".
   Refit: the same target gives back every key (0 f); 2x duration keeps every duration in ms, family and stagger gap and doubles the
   shots; --timing scale doubles every duration; 9 cards in a 1080x1920 column run top to bottom on the 3 f gap.
B  The failing case: the same moves with curves shuffled at random across roles: no easing rule may pass.
C  Through the real tools: a drawn clip (5 squares, x, gap 4 f, 18 f, (.16,1,.3,1)) read by setup_read, measure, curves, then mind.
   Must find: gap 4 +- 0.3 f, even, left to right, the house curve's move within 2 px of the true positions (1 percent of the travel).
"""
import json, math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lockvenv import reexec; reexec(os.path.dirname(os.path.abspath(__file__)))
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
from system import bez

DEC, ACC, OVR = [.16, 1, .3, 1], [.7, 0, .84, 0], [.34, 1.56, .64, 1]
U = np.linspace(0, 1, 101)


def system_moves(shuffle=False, seed=1):
    rng = np.random.default_rng(seed); M = []
    def mv(i, el, prop, v0, v1, s, f, b): M.append(dict(id=i, element=el, prop=prop, v0=v0, v1=v1, start=s, frames=f, model="bezier", bezier=b))
    for i in range(6):
        x = 200 + 300 * i; s = 6 + 3 * i
        mv(f"c{i}_x", f"c{i}", "x", x - 200, x, s, 18, DEC); mv(f"c{i}_o", f"c{i}", "opacity", 0, 1, s - 2, 12, [.2, .8, .2, 1])
        mv(f"c{i}_exit", f"c{i}", "x", x, x + 300, 50, 10, ACC)
    mv("title_s", "title", "scale", 0.6, 1, 30, 20, OVR)
    for i in range(5):
        y = 150 + 180 * i; s = 64 + 4 * i
        mv(f"d{i}_y", f"d{i}", "y", y + 150, y, s, 16, DEC); mv(f"d{i}_o", f"d{i}", "opacity", 0, 1, s - 2, 12, [.2, .8, .2, 1])
        mv(f"d{i}_exit", f"d{i}", "y", y, y - 300, 110, 10, ACC)
    for i in range(2): mv(f"b{i}_s", f"b{i}", "scale", 0.5, 1, 90 + 5 * i, 14, DEC)
    for i in range(5):                                    # noise: random curve, length and start, a property nothing else uses
        b = [float(rng.uniform(0, 1)), float(rng.uniform(-0.3, 1.3)), float(rng.uniform(0, 1)), float(rng.uniform(-0.3, 1.3))]
        mv(f"n{i}", f"noise{i}", "rotation", 0, float(rng.uniform(-40, 40)), float(rng.uniform(62, 95)), float(rng.uniform(5, 25)), b)
    roles = {f"noise{i}": {"role": "emphasis"} for i in range(5)}
    if shuffle:
        curves = [m["bezier"] for m in M]; rng.shuffle(curves)
        for m, b in zip(M, curves): m["bezier"] = b
    return dict(fps=30.0, width=1920, height=1080, frames=120, cuts=[60], moves=M), roles


def run(*a):
    r = subprocess.run([PY, *map(str, a)], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-2000:])
    return r.stdout


def rule(P, rid): return next((r for r in P["rules"] if r["id"] == rid), {})


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "mindtest_out"); os.makedirs(root, exist_ok=True); res = {}
    # ---------------- A
    J, roles = system_moves(); jp = os.path.join(root, "A_moves.json"); json.dump(J, open(jp, "w")); rp = os.path.join(root, "A_roles.json"); json.dump(roles, open(rp, "w"))
    run(os.path.join(HERE, "mind.py"), "--name", "A", "--out", root, "--moves", jp, "--roles", rp); P = json.load(open(os.path.join(root, "motion_profile_A.json")))
    st = {r["id"]: r["status"] for r in P["rules"]}
    res["A entrances decelerate: rule"] = st.get("E-enter") == "rule" and rule(P, "E-enter")["family"] == "decelerate"
    res["A exits accelerate: rule"] = st.get("E-exit") == "rule" and rule(P, "E-exit")["family"] == "accelerate"
    res["A exits shorter: rule"] = st.get("T2") == "rule"
    g0 = next(g for g in P["stagger"] if g["group"].startswith("shot0-enter-x")); g1 = next(g for g in P["stagger"] if g["group"].startswith("shot1-enter-y"))
    res["A cascade 1: 6, gap 3 f, even, left to right"] = g0["n"] == 6 and abs(np.mean(g0["gaps_f"]) - 3) < 1e-6 and g0["status"] == "rule" and g0["order"] == "left to right"
    res["A cascade 2: 5, gap 4 f, even, top to bottom"] = g1["n"] == 5 and abs(np.mean(g1["gaps_f"]) - 4) < 1e-6 and g1["status"] == "rule" and g1["order"] == "top to bottom"
    lead = [r for r in P["rules"] if r["id"].startswith("C-lead-opacity vs")]
    res["A opacity leads by 2 f (67 ms): rule"] = bool(lead) and all(r["status"] == "rule" and r["leader"] == "opacity" and abs(r["lead_ms"] - 66.7) < 1 for r in lead)
    res["A exits end on the cut: rule"] = st.get("C-cut") == "rule"
    res["A badge pair: not testable"] = any(g["n"] == 2 and g["elements"] == ["b0", "b1"] and g["status"] == "not testable" for g in P["stagger"])
    res["A noise: follows the material"] = st.get("E-emphasis") == "follows the material"
    prof = os.path.join(root, "motion_profile_A.json"); R = lambda n: json.load(open(os.path.join(root, f"refit_{n}.json")))
    run(os.path.join(HERE, "refit.py"), prof, "--out", root, "--name", "same"); S = R("same")
    res["A refit same target: 0 f (within the 0.001 f rounding)"] = max(S["check"]["copy_error_frames"].values()) <= 0.001
    ref = {m["id"]: m for m in P["moves"]}
    run(os.path.join(HERE, "refit.py"), prof, "--out", root, "--name", "x2", "--duration", 8); X = R("x2")
    ok_d = all(abs(r["frames"] - ref[r["ref"]]["frames"]) <= 0.001 and r["family"] == ref[r["ref"]]["family"] for r in X["rows"])
    st0 = {r["ref"]: r["start_f"] for r in X["rows"]}
    ok_gap = all(abs((st0[f"c{i + 1}_x"] - st0[f"c{i}_x"]) - 3) <= 0.002 for i in range(5))
    ok_cut = all(abs(st0[f"d{i}_exit"] + 10 - 240) <= 0.002 for i in range(5)) and min(st0[f"d{i}_y"] for i in range(5)) >= 120 - 1e-6
    shot_of = {m["id"]: m["shot"] for m in P["moves"]}; ok_in = all(r["start_f"] + r["frames"] <= (shot_of[r["ref"]] + 1) * 120 + 1e-3 for r in X["rows"])
    res["A refit 2x: durations, families, gaps kept; exits on the cut; no move past its new cut"] = ok_d and ok_gap and ok_cut and ok_in
    run(os.path.join(HERE, "refit.py"), prof, "--out", root, "--name", "x2s", "--duration", 8, "--timing", "scale"); Y = R("x2s")
    res["A refit 2x scale: every duration x2"] = all(abs(r["frames"] - 2 * ref[r["ref"]]["frames"]) <= 0.002 for r in Y["rows"])
    lay = os.path.join(root, "A_layout.json"); json.dump({g0["group"]: [[0.5, 0.1 + 0.1 * i] for i in range(9)][::-1]}, open(lay, "w"))
    run(os.path.join(HERE, "refit.py"), prof, "--out", root, "--name", "portrait", "--size", "1080x1920", "--count", f"{g0['group']}=9", "--layout", lay); Z = R("portrait")
    xs = sorted([r for r in Z["rows"] if r["prop"] == "x" and r["role"] == "enter"], key=lambda r: r["start_f"])
    ys = [r["to"] for r in xs]
    res["A refit 9 cards, portrait column: top to bottom, gap 3 f"] = (len(xs) == 9 and all(abs(b["start_f"] - a["start_f"] - 3) <= 0.002 for a, b in zip(xs, xs[1:]))
                                                                       and any("reading order" in a for a in Z["adapted"]))
    # ---------------- B
    J, roles = system_moves(shuffle=True); json.dump(J, open(jp, "w")); json.dump(roles, open(rp, "w"))
    run(os.path.join(HERE, "mind.py"), "--name", "B", "--out", root, "--moves", jp, "--roles", rp); PB = json.load(open(os.path.join(root, "motion_profile_B.json")))
    res["B shuffled curves: no easing rule"] = not any(r["group"] == "easing" and r["status"] == "rule" for r in PB["rules"])
    # ---------------- D  should-fail cases from the lead's check
    rng = np.random.default_rng(7); M = []
    for i in range(8):                                    # no role hint at all: the 5 that end on the cut get labelled by it
        f = float(rng.uniform(6, 14)); s0 = 60 - f if i < 5 else float(rng.uniform(5, 30))
        M.append(dict(id=f"r{i}", element=f"r{i}", prop="rotation", v0=0, v1=30, start=s0, frames=f, model="bezier", bezier=[.4, 0, .6, 1]))
    json.dump(dict(fps=30.0, width=1920, height=1080, frames=120, cuts=[60], moves=M), open(jp, "w"))
    run(os.path.join(HERE, "mind.py"), "--name", "D1", "--out", root, "--moves", jp); PD = json.load(open(os.path.join(root, "motion_profile_D1.json")))
    res["D1 exits labelled by the cut: no 'exits end on the cut' rule"] = rule(PD, "C-cut").get("status") != "rule"
    M = []
    for i in range(14):                                   # 14 named exits, 5 end on the cut (36 percent): beats chance, no majority
        f = 10.0; s0 = 50.0 if i < 5 else 8.0 + 2 * i
        M.append(dict(id=f"e{i}_exit", element=f"e{i}", prop="x", v0=500, v1=900, start=s0, frames=f, model="bezier", bezier=[.7, 0, .84, 0]))
    json.dump(dict(fps=30.0, width=1920, height=1080, frames=120, cuts=[60], moves=M), open(jp, "w"))
    run(os.path.join(HERE, "mind.py"), "--name", "D2", "--out", root, "--moves", jp); PD = json.load(open(os.path.join(root, "motion_profile_D2.json")))
    r = rule(PD, "C-cut")
    res[f"D2 5 of 14 exits on the cut (p {r.get('p', 1):.3f}): not a rule without a majority"] = r.get("p", 1) < 0.05 and r.get("status") != "rule"
    # ---------------- C
    import cv2
    fr = os.path.join(root, "C_png"); os.makedirs(fr, exist_ok=True); X0 = [400 + 180 * i for i in range(5)]
    for f in range(1, 61):
        im = np.full((720, 1280, 3), 40, np.uint8)
        for i in range(5):
            x = X0[i] - 200 + 200 * float(bez(np.clip((f - (10 + 4 * i)) / 18, 0, 1), *DEC)); y = 60 + 130 * i; xi = int(x)
            im[y:y + 80, xi + 1:xi + 81] = 235; im[y:y + 80, xi] = int(40 + 195 * (1 - (x - xi)))
        cv2.imwrite(os.path.join(fr, f"s_{f:04d}.png"), im)
    vid = os.path.join(root, "C.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(fr, "s_%04d.png"), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", vid], check=True)
    work = os.path.join(root, "C", "motion_read"); subprocess.run([PY, os.path.join(HERE, "setup_read.py"), vid, work], check=True, capture_output=True)
    wpy = os.path.join(work, ".venv", "bin", "python")
    for i in range(5):
        y = 60 + 130 * i + 40
        subprocess.run([wpy, "measure.py", "edges", "--name", f"sq{i}", "--row", str(y), "--x", str(X0[i] - 230), str(X0[i] + 110)], cwd=work, capture_output=True)
        subprocess.run([wpy, "curves.py", f"tracks/sq{i}.json", "--key", "left", "--name", f"sq{i}", "--from", str(10 + 4 * i - 4), "--to", str(10 + 4 * i + 30)], cwd=work, capture_output=True)
    run(os.path.join(HERE, "mind.py"), "--name", "C", "--out", root, "--work", work); PC = json.load(open(os.path.join(root, "motion_profile_C.json")))
    g = PC["stagger"][0] if PC["stagger"] else {}
    hc = PC["house_curves"].get("enter", {}); cerr = 9                # the house curve's own move, drawn against the true positions (px)
    if hc.get("bezier"):
        m = next(x for x in PC["moves"] if x["id"] == hc["from_move"]); i = int(m["element"][2:]); f = np.arange(1, 61)
        pred = m["v0"] + (m["v1"] - m["v0"]) * bez((f - m["start"]) / m["frames"], *hc["bezier"])
        true = X0[i] - 200 + 200 * bez(np.clip((f - (10 + 4 * i)) / 18, 0, 1), *DEC) - 0.5
        cerr = float(np.abs(pred - true).max())
    res[f"C drawn clip: gap {np.mean(g.get('gaps_f', [0])):.2f} f even, {g.get('order')}, house curve off the truth {cerr:.2f} px"] = (
        g.get("n") == 5 and abs(np.mean(g["gaps_f"]) - 4) <= 0.3 and g["pattern"] == "even" and g["order"] == "left to right" and cerr <= 2)
    for k, v in res.items(): print(("PASS " if v else "FAIL ") + k)
    print("MINDTEST", "PASS" if all(res.values()) else "FAIL", f"{sum(res.values())}/{len(res)}")


if __name__ == "__main__":
    main()

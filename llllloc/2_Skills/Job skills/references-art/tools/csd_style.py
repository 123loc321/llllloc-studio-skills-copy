#!/usr/bin/env python3
"""CSD STYLE (14 Dec 2026): is this set one maker's style? CSD (Contrastive Style Descriptors, Somepalli et al. 2024,
github.com/learn2phoenix/CSD, MIT code, CC-BY weights) gives a style vector per picture that ignores the subject.
  ~/.venvs/csd/bin/python -I csd_style.py coherence <set files or folder> --baseline <other makers' files or folder> [--trials 2000]
  ~/.venvs/csd/bin/python -I csd_style.py embed <files...> --out vectors.json
coherence = mean cosine between every pair of the set. Null: the same number on random sets of the same size drawn from the
baseline (other makers of the genre). Reports the set's coherence, the baseline mean, the percentile and p (one-sided).
p < 0.05: the set holds one style beyond the genre (the creator mind has a maker to read). Else: a curator's mix or one genre.
Install once (no repo code is run; weights become safetensors):
  uv venv --python 3.12 ~/.venvs/csd && uv pip install --python ~/.venvs/csd/bin/python torch==2.5.1 torchvision==0.20.1 openai-clip==1.0.1 setuptools==69.5.1 safetensors==0.4.5 pillow numpy
  curl -L -C - -o ~/.cache/llllloc_csd/csd_vitl.bin https://huggingface.co/tomg-group-umd/CSD-ViT-L/resolve/main/pytorch_model.bin
  then `csd_style.py convert` (a safe weights-only load, once) writes ~/.cache/llllloc_csd/csd_vitl.safetensors."""
import argparse, glob, json, os, random, sys
import numpy as np, torch
from PIL import Image

W = os.path.expanduser("~/.cache/llllloc_csd/csd_vitl.safetensors"); EXT = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp")
MEAN, STD = (0.48145466, 0.4578275, 0.40821073), (0.26862954, 0.26130258, 0.27577711)


def convert():
    import argparse as ap_, numpy as np_
    from numpy._core import multiarray as ma
    def scalar(*a): return ma.scalar(*a)
    scalar.__module__ = "numpy.core.multiarray"   # the checkpoint was pickled under numpy 1 names: data types only
    torch.serialization.add_safe_globals([scalar, np_.dtype, type(np_.dtype("float64")), type(np_.dtype("int64")), ap_.Namespace])
    ck = torch.load(W.replace(".safetensors", ".bin"), map_location="cpu", weights_only=True)
    sd = {k.replace("module.", ""): v.contiguous() for k, v in ck["model_state_dict"].items() if hasattr(v, "shape")}
    from safetensors.torch import save_file; save_file(sd, W); print(W)


def model():
    from clip.model import VisionTransformer
    from safetensors.torch import load_file
    sd = load_file(W); m = VisionTransformer(input_resolution=224, patch_size=14, width=1024, layers=24, heads=16, output_dim=768)
    m.load_state_dict({k[9:]: v for k, v in sd.items() if k.startswith("backbone.") and k != "backbone.proj"}, strict=False); m.proj = None
    return m.eval().float(), sd["last_layer_style"].float()


def prep(path):
    im = Image.open(path).convert("RGB"); w, h = im.size; s = 224 / min(w, h)
    im = im.resize((max(224, round(w * s)), max(224, round(h * s))), Image.BICUBIC); w, h = im.size
    im = im.crop(((w - 224) // 2, (h - 224) // 2, (w - 224) // 2 + 224, (h - 224) // 2 + 224))
    x = (np.asarray(im, np.float32) / 255 - MEAN) / STD; return torch.from_numpy(x.transpose(2, 0, 1)).float()


def embed(paths, M=None):
    m, P = M or model(); out = []
    with torch.no_grad():
        for i in range(0, len(paths), 8):
            f = m(torch.stack([prep(p) for p in paths[i:i + 8]])); out.append(torch.nn.functional.normalize(f @ P, dim=1))
    return torch.cat(out).numpy()


def coh(E):
    S = E @ E.T; n = len(E); return float((S.sum() - n) / (n * (n - 1)))


def files(args):
    F = []
    for p in args: F += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(EXT)) if os.path.isdir(p) else [p]
    return F


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("convert"); t = sp.add_parser("selftest"); t.add_argument("pictures", nargs="+", help="8+ varied pictures"); a = sp.add_parser("coherence"); a.add_argument("set", nargs="+"); a.add_argument("--baseline", nargs="+", required=True); a.add_argument("--trials", type=int, default=2000)
    b = sp.add_parser("embed"); b.add_argument("paths", nargs="+"); b.add_argument("--out", required=True)
    o = ap.parse_args()
    if o.cmd == "convert": return convert()
    if o.cmd == "selftest":   # known answer: 6 crops of one picture hold one style; 6 of the varied pictures do not beat the rest
        F = files(o.pictures); M = model(); EB = embed(F, M); im = Image.open(F[0]).convert("RGB"); w, h = im.size; tmp = []
        import tempfile; d = tempfile.mkdtemp()
        for i in range(6):
            c = im.crop((int(w * 0.04 * i), int(h * 0.03 * i), int(w * (0.8 + 0.03 * i)), int(h * (0.8 + 0.02 * i)))); q = os.path.join(d, f"c{i}.png"); c.save(q); tmp.append(q)
        same = coh(embed(tmp, M)); rng = random.Random(0); null = [coh(EB[rng.sample(range(len(EB)), 6)]) for _ in range(500)]
        p_same = (1 + sum(x >= same for x in null)) / 501; mix = coh(EB[:6]); p_mix = (1 + sum(x >= mix for x in null)) / 501
        ok = p_same < 0.05 and p_mix > 0.05; print(f"{'PASS' if ok else 'FAIL'} crops of one picture p {p_same:.4f} (< 0.05), 6 varied pictures p {p_mix:.4f} (> 0.05)"); return
    if o.cmd == "embed":
        F = files(o.paths); json.dump({os.path.basename(f): e.round(5).tolist() for f, e in zip(F, embed(F))}, open(o.out, "w")); return print(o.out, len(F))
    S, B = files(o.set), files(o.baseline); M = model(); ES, EB = embed(S, M), embed(B, M); n = len(ES)
    if len(EB) < n: sys.exit(f"baseline needs {n}+ pictures, has {len(EB)}")
    c = coh(ES); rng = random.Random(0); null = [coh(EB[rng.sample(range(len(EB)), n)]) for _ in range(o.trials)]
    p = (1 + sum(x >= c for x in null)) / (1 + len(null))
    print(json.dumps({"n": n, "coherence": round(c, 4), "baseline_mean": round(float(np.mean(null)), 4), "baseline_p95": round(float(np.percentile(null, 95)), 4),
                      "p": round(p, 4), "verdict": "one style beyond the genre" if p < 0.05 else "no style beyond the genre (a mix or the genre itself)"}))


if __name__ == "__main__":
    main()

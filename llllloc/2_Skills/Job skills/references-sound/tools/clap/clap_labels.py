#!/usr/bin/env python3
"""MS-CLAP 2023 zero-shot labels in msclap's own locked venv (14 Dec 2026). Called by sfx.py --clap, never by hand:
  <~/.venvs/references-sound-clap python> clap_labels.py '<labels as JSON list>' <clip.wav> [...]
Prints one JSON line: the softmax similarity of every clip to every label. msclap needs numpy<2 and librosa<0.11,
so it lives apart from the main references-sound venv (code MIT; weights licence contested: internal reads only)."""
import json, sys
from msclap import CLAP
labels, paths = json.loads(sys.argv[1]), sys.argv[2:]
cl = CLAP(version="2023", use_cuda=False); te = cl.get_text_embeddings(labels)
sim = cl.compute_similarity(cl.get_audio_embeddings(paths), te).softmax(-1).detach().cpu().numpy()
print(json.dumps(sim.tolist()))

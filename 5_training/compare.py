"""Marks every saved run on the whole choosing side. python compare.py [names...]"""
import sys
from pathlib import Path
import numpy as np
from judge import by_weights, line, mark, score, tables
from train import RUNS, answers, give_prior
import json

rows = tables("own", "rcaeval", side="choose")
w = np.array(json.loads((Path.home() / "data/refit.json").read_text()))
out = mark(rows, [by_weights(t, w) for t in rows])
print(f"{'today, learning side only':28} right {score(out):.4f} first {score(out, 'first'):.4f}\n     {line(out)}")
from export import load
import linear
done = []
for f in sorted(RUNS.glob("*.npz")):
    if sys.argv[1:] and not any(f.name.startswith(a) for a in sys.argv[1:]) or "_both" in f.name:
        continue
    if f.name.startswith("linear"):
        continue
    net, d = load(f.stem)
    if net.shape["prior"]:
        give_prior(rows, w)
    out = mark(rows, answers([net], rows, d["use"], d["mid"], d["scale"]))
    done.append((score(out), f.stem, score(out, "first"), line(out)))
for s, name, first, l in sorted(done, reverse=True):
    print(f"{name:28} right {s:.4f} first {first:.4f}\n     {l}")

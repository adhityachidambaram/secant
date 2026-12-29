"""The chosen way: cap 1.5, our own recordings count as two systems, floor .005, pull .01. Writes the points for the engine, and those with one system left out. Round 2's 240 recordings (own2) are never learned from."""
import json, numpy as np, learn5b as B
from pathlib import Path
from learn5b import *
if __name__ == "__main__":
    B.ROWS = table(); out = Path.home() / "data/r3/points"; out.mkdir(exist_ok=True)
    for s in ("Hot", "Pet", "Soc", "Tea", "TkD", "own2"):
        r, w = B.job((s, 2, .005, .01)); d = {k: round(float(v), 3) for k, v in zip(NAMES, w[1:])}
        (out / ("all.json" if s == "own2" else f"without_{s}.json")).write_text(json.dumps(dict(belief=round(float(w[0]), 3), points={k: v for k, v in d.items() if v >= .02}), indent=1)); print(s, r)
    print((out / "all.json").read_text())

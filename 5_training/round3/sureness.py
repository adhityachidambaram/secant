"""Does stated belief match how often it is right? Reads the final answers; changes nothing. Belief of a named cause against its being right, in ten steps (ECE) and squared (Brier).
python sureness.py <folder of final answers>"""
import json
import sys
from pathlib import Path

import numpy as np

here = Path(sys.argv[1])
for which in ("live", "teastore"):
    for places in ("signs", "network"):
        rows = []
        for f in sorted(here.glob(f"{which}_{places}_*.json")):
            rows += [(c["confidence"] or 0, c["right"], c["band"]) for c in json.loads(f.read_text())["cases"] if c["named"]]
        if not rows:
            continue
        said, right = np.array([r[0] for r in rows], float), np.array([r[1] for r in rows], float)
        said = said / 100 if said.max() > 1 else said
        box = np.minimum((said * 10).astype(int), 9)
        ece = sum(abs(said[box == b].mean() - right[box == b].mean()) * (box == b).mean() for b in range(10) if (box == b).any())
        print(f"{which} {places}: named {len(rows)}, right {right.mean():.1%}, said on average {said.mean():.1%}, ECE {ece:.3f}, Brier {((said - right) ** 2).mean():.3f}")
        for b in range(10):
            if (box == b).any():
                print(f"   said {b * 10}-{b * 10 + 10}%: {int((box == b).sum())} answers, {right[box == b].mean():.0%} right")
        for band in ("LOW", "MEDIUM", "HIGH"):
            i = [k for k, r in enumerate(rows) if r[2].upper() == band]
            if i:
                print(f"   {band}: {len(i)} answers, {right[i].mean():.1%} right")

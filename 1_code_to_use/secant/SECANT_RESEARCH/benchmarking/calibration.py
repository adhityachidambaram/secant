"""Part L, uncertainty: does the belief in the first service mean what it says? Brier score, expected calibration error (10 bins) and
abstention (how often certainty was claimed, and how often it was right), per group of recordings, with the live weights.

python SECANT_RESEARCH/benchmarking/calibration.py --rows rows/learn.json rows/final.json --out SECANT_RESEARCH/reports/calibration.json"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent), str(ROOT / "benchmarking")]
import train_ranker as tr  # noqa: E402
from secant_court.signs import sure_from, weights  # noqa: E402


def part(seed: int) -> str:
    return "learning (fitted on these)" if seed < 2000 else "second test" if seed < 3000 else "third test" if seed < 4000 else "fourth test"


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--rows", type=Path, nargs="+", required=True)
    ask.add_argument("--out", type=Path, required=True)
    a = ask.parse_args()
    w, limit = np.array(weights()), sure_from()
    groups = defaultdict(list)
    for file in a.rows:
        for r in json.loads(file.read_text(encoding="utf-8")):
            if r["source"] != "systems" or r["has"] != "all" or not r["right"] or not r["speaks"]:
                continue
            names, belief = tr.ranked(r, w)
            groups[part(int(r["case"][1:5]))].append((belief, tr.place(names, r["right"]) == 1, tr.certain(r, names, belief, limit)))
    out = {}
    for g, found in sorted(groups.items()):
        p, y = np.array([f[0] for f in found]), np.array([f[1] for f in found], float)
        bins = np.minimum((p * 10).astype(int), 9)
        ece = sum(abs(p[bins == b].mean() - y[bins == b].mean()) * (bins == b).sum() for b in range(10) if (bins == b).any()) / len(p)
        sure = [f for f in found if f[2]]
        out[g] = dict(cases=len(found), right=int(y.sum()), mean_belief=round(float(p.mean()), 3), brier=round(float(((p - y) ** 2).mean()), 4), ece=round(float(ece), 4),
                      certain=len(sure), certain_and_right=sum(f[1] for f in sure), abstained=len(found) - len(sure), right_when_abstaining=sum(f[1] for f in found if not f[2]))
        print(g, out[g])
    a.out.write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Do the two signs added after the last training change anything on the learning recordings? The shipped weights are used as they are; the new
signs count with their starting weight, or not at all (as shipped since the third test). Learning seeds only.

python SECANT_RESEARCH/benchmarking/new_signs_check.py rows/own_learn_v2.json"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarking")]
import train_ranker as tr  # noqa: E402
from secant_court.signs import NAMES, STARTING, weights  # noqa: E402


def main() -> None:
    rows = [r for r in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if r["source"] == "systems" and r["has"] == "all"]
    assert all(int(r["case"][1:5]) < 2000 for r in rows), "learning recordings only"
    without = np.array(weights())
    with_new = np.array([STARTING.get(n, w) for n, w in zip(NAMES, without)])
    sure = json.loads((ROOT.parent / "secant_court/signs.json").read_text(encoding="utf-8"))["sure_from"]
    out = {}
    for name, w in (("without the new signs", without), ("with them", with_new)):
        c = Counter()
        for r in rows:
            names, belief = tr.ranked(r, w)
            right = bool(r["right"]) and tr.place(names, r["right"]) == 1
            g = "healthy" if not r["right"] else "faults"
            c[g, "cases"] += 1
            c[g, "right"] += right
            c[g, "sure"] += tr.certain(r, names, belief, sure)
            c[g, "sure and wrong"] += tr.certain(r, names, belief, sure) and not right
        out[name] = {f"{g}, {k}": v for (g, k), v in sorted(c.items())}
        print(name, out[name])
    changed = [r["case"] for r in rows if tr.ranked(r, with_new)[0][:1] != tr.ranked(r, without)[0][:1]]
    print("first service changed in", len(changed), changed[:10])


if __name__ == "__main__":
    main()

"""RCAEval with a whole system left out at a time: all its parts together, not one part after the other as in train_ranker.py.

python SECANT_RESEARCH/benchmarking/left_out_by_system.py <files of signs written by `train_ranker.py look`>"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import train_ranker as T

KEPT = T.ROOT.parent / "secant_court/signs.json"


def system(source: str) -> str | None:
    found = re.fullmatch(r"re[123]-?(ob|ss|tt)", source)
    return found[1] if found else None


def judge(job: tuple[list[str], str]) -> dict[str, dict]:
    files, left = job
    rows = [r for f in files for r in json.load(open(f, encoding="utf-8")) if r["right"]]
    kept, count = json.loads(KEPT.read_text(encoding="utf-8")), defaultdict(lambda: dict(cases=0, right=0, sure=0, sure_and_right=0))
    w = T.fit([r for r in rows if system(r["source"]) != left and r["speaks"]], kept["strength"], np.ones(len(T.NAMES)), np.array([T.MEANING.get(n, 0.0) for n in T.NAMES]))
    for r in (r for r in rows if system(r["source"]) == left):
        names, belief = T.ranked(r, w)
        right, sure, c = T.place(names, r["right"]) == 1, bool(r["speaks"] and T.certain(r, names, belief, kept["sure_from"])), count[f"{r['source']}, {r['has']}"]
        c["cases"], c["right"], c["sure"], c["sure_and_right"] = c["cases"] + 1, c["right"] + right, c["sure"] + sure, c["sure_and_right"] + (sure and right)
    return dict(count)


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        found = {k: v for part in pool.map(judge, [(sys.argv[1:], s) for s in ("ob", "ss", "tt")]) for k, v in sorted(part.items())}
    (T.ROOT / "reports/rcaeval_by_system.json").write_text(json.dumps(found, indent=1), encoding="utf-8", newline="\n")
    print(*(f"{k}: {v}" for k, v in found.items()), sep="\n")

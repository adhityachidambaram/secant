"""Fit a calibration map from Secant's rule-based confidence to the share of answers that were right.
Isotonic regression (pool adjacent violators) on the main test sets; tested on blind batches it never saw.
python -m secant_court.calibrate results/*.json  ->  secant_court/calibration.json"""
from __future__ import annotations

import json
import sys
from pathlib import Path

OUT = Path(__file__).with_name("calibration.json")


def pav(points):
    """points: [(x, y)]. Returns blocks [(x_lo, x_hi, mean_y, n)] whose means never fall as x rises."""
    groups = {}
    for x, y in points:
        g = groups.setdefault(x, [0.0, 0])
        g[0] += y; g[1] += 1
    merged = []
    for x in sorted(groups):
        tot, n = groups[x]
        merged.append([x, x, tot / n, n])
        while len(merged) > 1 and merged[-2][2] > merged[-1][2]:
            b2 = merged.pop(); b1 = merged.pop()
            n = b1[3] + b2[3]
            merged.append([b1[0], b2[1], (b1[2] * b1[3] + b2[2] * b2[3]) / n, n])
    return [tuple(m) for m in merged]


def fit(rows):
    pts = [(r["secant_conf"], 1.0 if r["secant"] else 0.0) for r in rows if r.get("type") == "incident" and r.get("secant_conf") is not None]
    blocks = pav(pts)
    # shrink each block toward 0.5 by one pseudo-count each way, so a block of 40 right never reads as certainty
    return [dict(lo=lo, hi=hi, p=round((m * n + 1) / (n + 2), 4), n=n) for lo, hi, m, n in blocks]


def lookup(table, c):
    if c is None or not table:
        return None
    best = min(table, key=lambda b: 0 if b["lo"] <= c <= b["hi"] else min(abs(c - b["lo"]), abs(c - b["hi"])))
    return best["p"]


def main(argv=None):
    files = (argv or sys.argv[1:])
    rows = [r for f in files for r in json.load(open(f))]
    table = fit(rows)
    OUT.write_text(json.dumps(dict(fitted_on=[Path(f).name for f in files], n=len(rows), method="isotonic, +1/+1 shrink", table=table), indent=1))
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()

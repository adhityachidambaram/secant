"""Opens the final test once: the whole of Secant with the network against the whole of Secant with today's weights, on the same bundles.

Written before the test was opened. python final.py run --set live|teastore, then python final.py read"""
from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

import numpy as np

HOME = Path.home()
SETS = {"live": HOME / "data/final/live", "teastore": HOME / "data/final/teastore"}
OUT = HOME / "data/final/results"
KEEPS = (1.0, 0.5, 0.25, 0.1)
NEW = ("frozen", "handles_run_out", "breaker_stuck", "background_job", "one_tenant", "second_quota")


def exact(won: int, lost: int) -> float:
    n = won + lost
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(won, lost) + 1)) / 2 ** n) if n else 1.0


def wilson(k: int, n: int) -> tuple[float, float]:
    if not n:
        return 0.0, 1.0
    z, p = 1.96, k / n
    mid, half = (p + z * z / 2 / n) / (1 + z * z / n), z * (p * (1 - p) / n + z * z / 4 / n / n) ** 0.5 / (1 + z * z / n)
    return mid - half, mid + half


def spread(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    """How far the difference would move with other outages of the same sort: 95 of 100 redraws."""
    r = np.random.default_rng(0)
    d = b.astype(float) - a.astype(float)
    got = [d[r.integers(0, len(d), len(d))].mean() for _ in range(4000)]
    return float(np.quantile(got, 0.025)), float(np.quantile(got, 0.975))


def run(which: str) -> None:
    jobs = [(p, k) for k in KEEPS for p in ("signs", "network")]
    procs = [subprocess.Popen([sys.executable, "product.py", "--recordings", str(SETS[which]), "--places", p, "--keep", str(k), "--out", str(OUT / f"{which}_{p}_{k}.json"), "--workers", "1"], cwd=Path(__file__).parent) for p, k in jobs]
    for p in procs:
        p.wait()


def read() -> None:
    for which in SETS:
        for k in KEEPS:
            files = [OUT / f"{which}_{p}_{k}.json" for p in ("signs", "network")]
            if not all(f.exists() for f in files):
                continue
            old, new = ({c["case"]: c for c in json.loads(f.read_text())["cases"]} for f in files)
            names = sorted(old)
            groups = defaultdict(list)
            for n in names:
                kind = old[n]["kind"]
                g = "healthy" if old[n]["healthy"] else "two at once" if kind == "two" else "never seen by anyone" if kind in NEW else "known kinds"
                groups[g if which == "live" else ("healthy" if old[n]["healthy"] else "all")].append(n)
                if not old[n]["healthy"]:
                    groups["OUTAGES"].append(n)
            print(f"\n== {which}, {k:.0%} of the evidence")
            for g, its in sorted(groups.items()):
                a, b = np.array([old[n]["right"] for n in its]), np.array([new[n]["right"] for n in its])
                won, lost = int((b & ~a).sum()), int((a & ~b).sum())
                lo, hi = spread(a, b)
                sure = [sum(bool(v[n]["sure_wrong"]) for n in its) for v in (old, new)]
                wrong = [sum(v[n]["named"] and not v[n]["right"] for n in its) for v in (old, new)]
                print(f"{g:22} n {len(its):3}  today {a.sum():3} ({a.mean():.0%})  network {b.sum():3} ({b.mean():.0%})  won {won} lost {lost} p {exact(won, lost):.4f}  difference {b.mean() - a.mean():+.1%} [{lo:+.1%}, {hi:+.1%}]  wrong name {wrong[0]}->{wrong[1]}  sure and wrong {sure[0]}->{sure[1]}")
            kinds = defaultdict(lambda: [0, 0, 0])
            for n in names:
                x = kinds[old[n]["kind"]]
                x[0] += 1
                x[1] += old[n]["right"]
                x[2] += new[n]["right"]
            print("   ", " ".join(f"{kk} {b}->{c}/{a}" for kk, (a, b, c) in sorted(kinds.items())))
            crash = [sum(v[n]["verdict"] == "CRASH" for n in names) for v in (old, new)]
            if any(crash):
                print("    crashes", crash, {v[n]["error"] for v in (old, new) for n in names if v[n]["error"]})


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    run(sys.argv[3]) if sys.argv[1] == "run" else read()

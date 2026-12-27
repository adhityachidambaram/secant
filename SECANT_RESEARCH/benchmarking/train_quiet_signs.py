"""Learns what the quiet signs are worth (what one request costs a service), and leaves every weight learned before as it is.

So nothing that Secant got right through the older signs is learned anew. The weights begin at what the signs mean and move only as far as the recordings
say. They are judged twice, each time on systems that were left out: once with the kind of fault among the learned ones and once without it, which
is how a kind nobody has seen looks. A service counts as named only with more than half of the belief, as in the product.

Learning: every drawn system of the tests that are opened (seeds below 7000) and the public recordings. Rows come from `train_ranker.py look`.

python SECANT_RESEARCH/benchmarking/train_quiet_signs.py --own rows/own.json --outside rows/outside.json rows/logs.json [--write]"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import train_ranker as tr
from scipy.optimize import minimize

from secant_court.signs import FILE, NAMES, QUIET
from secant_court.where import SPEAKS

FIRST_CLOSED_SEED = 7000
SYSTEMS_LEFT_OUT = 3  # parts; each is left out in turn
STRENGTH = 0.01
MEANING = {"asks again and again": 3.0, "answers, then its asker fails": 3.0, "works harder for one request": 3.0, "blamed by those that fail after its answers": 12.0, "asked by one that asks differently": -6.0}
USUAL_MEANING = 6.0
OLD = {n: w for n, w in json.loads(FILE.read_text(encoding="utf-8"))["weights"].items() if n not in QUIET}
START = np.array([OLD[n] if n in OLD else MEANING.get(n, USUAL_MEANING) for n in NAMES])
FREE = np.array([i for i, n in enumerate(NAMES) if n in QUIET])


def fit(rows: list[dict]) -> np.ndarray:
    """The chance of each service is its share of exp(score) within its own incident. A kind of fault counts by the square root of its size."""
    rows = [r for r in rows if r["speaks"] and any(n in r["right"] for n in r["rule"])]
    size = Counter((r["source"], r["kind"]) for r in rows)
    data, c = [tr.table(r) for r in rows], np.array([size[r["source"], r["kind"]] ** -0.5 for r in rows])
    c /= c.sum()
    start = np.concatenate([[0], np.cumsum([len(y) for _, y in data])])[:-1]
    x, y = np.vstack([d[0] for d in data]), np.concatenate([d[1] for d in data]).astype(float)
    of, fixed = np.repeat(np.arange(len(data)), [len(d[1]) for d in data]), x @ np.where(np.isin(np.arange(len(NAMES)), FREE), 0.0, START)
    x = x[:, FREE]

    def loss(w: np.ndarray) -> tuple[float, np.ndarray]:
        z = fixed + x @ w
        p = np.exp(z - np.maximum.reduceat(z, start)[of])
        p /= np.add.reduceat(p, start)[of]
        inside = np.maximum(np.add.reduceat(p * y, start), 1e-12)
        return STRENGTH * ((w - START[FREE]) ** 2).sum() - c @ np.log(inside), 2 * STRENGTH * (w - START[FREE]) - x.T @ (c[of] * (p * y / inside[of] - p))
    out = START.copy()
    out[FREE] = minimize(loss, START[FREE], jac=True, method="L-BFGS-B", options=dict(maxiter=500)).x
    return out


def _judged(job: tuple) -> list[tuple]:
    learn, test = job
    w = fit(learn)
    return [(r["source"], r["has"], r["kind"], bool(r["right"]), *_said(r, w)) for r in test]


def _said(r: dict, w: np.ndarray) -> tuple[bool, bool]:
    """(named, and the first is the right one)"""
    names, belief = tr.ranked(r, w)
    return bool(names) and r["speaks"] and belief > SPEAKS, bool(names) and names[0] in r["right"]


def _part(r: dict) -> int:
    return int(r["case"][1:5]) % SYSTEMS_LEFT_OUT


def count(found: list[tuple]) -> dict:
    c = defaultdict(Counter)
    for source, has, kind, fault, named, first in found:
        for g in ((f"{source}, {has}",) if source != "systems" else ("faults" if fault else "healthy", kind)):
            c[g].update(cases=1, right=named and first, named_and_wrong=named and not first, first=first)
    return {g: dict(v) for g, v in sorted(c.items())}


def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--own", type=Path, required=True)
    ask.add_argument("--outside", type=Path, nargs="*", default=[])
    ask.add_argument("--out", type=Path, default=tr.ROOT / "reports/quiet_signs.json")
    ask.add_argument("--write", action="store_true", help="put the weights into secant_court/signs.json")
    ask.add_argument("--together", type=int, default=5)
    a = ask.parse_args()
    own = [r for r in json.loads(a.own.read_text(encoding="utf-8")) if r["source"] == "systems" and r["has"] == "all" and int(r["case"][1:5]) < FIRST_CLOSED_SEED]
    outside = [r for f in a.outside for r in json.loads(f.read_text(encoding="utf-8")) if r["right"]]
    learn, before = [r for r in own if r["right"]] + outside, np.where(np.isin(np.arange(len(NAMES)), FREE), 0.0, START)
    known = [([r for r in learn if r["source"] != "systems" or _part(r) != k], [r for r in own if _part(r) == k]) for k in range(SYSTEMS_LEFT_OUT)]
    unseen = [([r for r in learn if r["source"] != "systems" or (r["kind"] != kind and _part(r) != k)], [r for r in own if _part(r) == k and r["kind"] == kind]) for kind in sorted({r["kind"] for r in own}) for k in range(SYSTEMS_LEFT_OUT)]
    others = [([r for r in learn if r["source"] != s], [r for r in outside if r["source"] == s]) for s in sorted({r["source"] for r in outside})]
    with ProcessPoolExecutor(a.together) as pool:
        out = [[x for found in pool.map(_judged, jobs) for x in found] for jobs in (known, unseen, others)]
    result = dict(own_systems=len(own), public_rows=len(outside), before=count([(r["source"], r["has"], r["kind"], bool(r["right"]), *_said(r, before)) for r in own + outside]),
                  kind_known_system_left_out=count(out[0]), kind_and_system_left_out=count(out[1]), public_source_left_out=count(out[2]))
    w = fit(learn)
    result["weights"] = {NAMES[i]: round(float(w[i]), 4) for i in FREE}
    a.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    for part in ("before", "kind_known_system_left_out", "kind_and_system_left_out"):
        print(f"{part:30}", {g: result[part][g] for g in ("faults", "healthy")})
    for g, v in result["public_source_left_out"].items():
        print(f"  {g:22} first {result['before'][g]['first']} -> {v['first']} of {v['cases']}, named and wrong {result['before'][g]['named_and_wrong']} -> {v['named_and_wrong']}")
    print(result["weights"])
    if a.write:
        kept = json.loads(FILE.read_text(encoding="utf-8"))
        kept["weights"] = OLD | result["weights"]
        kept["quiet_signs_learned_from"] = f"{len(own)} drawn systems of the opened tests and {len(outside)} public rows; the older weights are unchanged"
        FILE.write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

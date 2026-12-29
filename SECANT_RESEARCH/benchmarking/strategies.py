"""Phase 7: which way of handling kinds of fault never learned works best? Measured on the learning recordings only.

Every kind of fault of the drawn systems is left out in turn: the weights are fitted without it and its systems are ordered by them (track C,
unseen kinds). Every system is also left out with its kind still learned (track A, known kinds). Healthy systems are ordered by weights fitted on
all faults: a healthy system named with certainty is a false alarm. Seeds from 2000 on (the second test) are never read here.

Strategies change two things: how the services are ordered (the learning) and when the first is named with certainty (the guard).

python SECANT_RESEARCH/benchmarking/strategies.py --signs rows/own_learn.json --out SECANT_RESEARCH/reports/strategies.json"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "benchmarking")]
import train_ranker as tr  # noqa: E402

SURE_FROM = json.loads((ROOT.parent / "secant_court/signs.json").read_text(encoding="utf-8"))["sure_from"]
STRENGTH = json.loads((ROOT.parent / "secant_court/signs.json").read_text(encoding="utf-8"))["strength"]


def pattern(signs: list[float]) -> tuple[int, ...]:
    """Which signs speak at all: the shape of the evidence, not its size."""
    return tuple(int(x >= 0.5) for x in signs)


def familiar_patterns(rows: list[dict]) -> set[tuple[int, ...]]:
    return {pattern(r["signs"][n]) for r in rows if r["speaks"] for n in r["right"] if n in r["signs"]}


def nearest(rows: list[dict]) -> np.ndarray:
    return np.array([r["signs"][n] for r in rows if r["speaks"] for n in r["right"] if n in r["signs"]], float)


GUARDS = ("as shipped", "stricter belief 0.98", "familiar pattern", "familiar distance", "familiar pattern and distance")


def guard(name: str, row: dict, names: list[str], belief: float, seen: set, cloud: np.ndarray, reach: float) -> bool:
    if name == "stricter belief 0.98":
        return tr.certain(row, names, belief, 0.98)
    sure = tr.certain(row, names, belief, SURE_FROM)
    if not sure or name == "as shipped":
        return sure
    top = row["signs"][names[0]]
    near = float(np.min(np.abs(cloud - np.array(top)).sum(axis=1))) <= reach if len(cloud) else False
    if name == "familiar pattern":
        return pattern(top) in seen
    if name == "familiar distance":
        return near
    return pattern(top) in seen and near


def reach_of(cloud: np.ndarray) -> float:
    """How far the evidence of one learned case lies from its nearest other: the 95th of these is as far as 'familiar' goes."""
    if len(cloud) < 3:
        return 0.0
    d = np.abs(cloud[:, None, :] - cloud[None, :, :]).sum(axis=2)
    np.fill_diagonal(d, np.inf)
    return float(np.quantile(d.min(axis=1), 0.95))


def one_fold(job: tuple) -> list[dict]:
    rows, test, learn_name, strength, track = job
    use, begin = np.ones(len(tr.NAMES)), np.array([tr.MEANING.get(n, 0.0) for n in tr.NAMES]) * (learn_name != "without meaning")
    learned = [r for r in rows if r["speaks"]]
    w = tr.fit(learned, strength, use, begin)
    seen, cloud = familiar_patterns(learned), nearest(learned)
    reach = reach_of(cloud)
    out = []
    for r in test:
        names, belief = tr.ranked(r, w)
        out.append(dict(case=r["case"], kind=r["kind"], track=track, healthy=not r["right"], top1=bool(r["right"]) and tr.place(names, r["right"]) == 1,
                        sure={g: guard(g, r, names, belief, seen, cloud, reach) for g in GUARDS}))
    return out


def jobs_for(rows: list[dict], learn_name: str, strength: float) -> list[tuple]:
    systems = [r for r in rows if r["source"] == "systems" and r["has"] == "all"]
    faults, healthy = [r for r in systems if r["right"]], [r for r in systems if not r["right"]]
    every = [r for r in rows if r["right"] and r["has"] == "all"]
    jobs = []
    for kind in sorted({r["kind"] for r in faults}):
        jobs.append(([r for r in every if r["kind"] != kind], [r for r in faults if r["kind"] == kind], learn_name, strength, "C unseen kinds"))
    for fold in sorted({r["fold"] for r in faults}):
        jobs.append(([r for r in every if r["fold"] != fold], [r for r in faults if r["fold"] == fold], learn_name, strength, "A known kinds"))
    jobs.append((every, healthy, learn_name, strength, "healthy"))
    return jobs


def summary(found: list[dict]) -> dict:
    out = {}
    for track in ("A known kinds", "C unseen kinds", "healthy"):
        mine = [f for f in found if f["track"] == track]
        entry = dict(cases=len(mine))
        if track != "healthy":
            entry["top1"] = sum(f["top1"] for f in mine)
        for g in GUARDS:
            sure = [f for f in mine if f["sure"][g]]
            entry[g] = dict(sure=len(sure), sure_and_wrong=sum(not f["top1"] for f in sure))
        out[track] = entry
    by_kind = defaultdict(lambda: [0, 0])
    for f in found:
        if f["track"] == "C unseen kinds":
            by_kind[f["kind"]][0] += f["top1"]
            by_kind[f["kind"]][1] += 1
    out["C by kind (right, cases)"] = dict(sorted(by_kind.items()))
    return out


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--signs", type=Path, required=True)
    ask.add_argument("--out", type=Path, required=True)
    a = ask.parse_args()
    rows = [r for r in json.loads(a.signs.read_text(encoding="utf-8"))]
    assert all(r["source"] != "systems" or int(r["case"][1:5]) < 2000 for r in rows), "the second test is never read here"
    learnings = [("with meaning", s) for s in (STRENGTH, 0.01, 0.05)] + [("without meaning", STRENGTH)]
    result = {}
    with ProcessPoolExecutor(4) as pool:
        for name, s in learnings:
            found = [f for part in pool.map(one_fold, jobs_for(rows, name, s)) for f in part]
            result[f"{name}, strength {s}"] = summary(found)
            print(name, s, json.dumps(result[f"{name}, strength {s}"]), flush=True)
    a.out.write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

"""How soon is a fault seen, and how often does a healthy day raise an alarm? The detectors of secant_court/ against two common ones.

Every series is made up: a level with a weekly pattern, growth and noise. The faults are the ones a data platform has: one day that is
wrong, a level that moves for good, and a drift of 0.2% a day, which no single day gives away.

  three_sigma       the day against the mean and spread of the last 28 days
  isolation_forest  scikit-learn's detector on the day's ratio to its weekday, to the day before and to the last week
  secant            health.level for single days, trend.creep for slow drift

python -m bench.detection --seed 9001 --series 200 --out docs/results/detection.json"""
from __future__ import annotations

import argparse
import json
import statistics
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from bench.stats import wilson
from bench.suite import WORKERS
from secant_court.health import level
from secant_court.trend import creep

START, HISTORY, HEALTHY, WATCHED = date(2026, 1, 5), 84, 90, 30
KINDS: dict[str, dict] = {
    "report against ledger": dict(noise=0.0005, weekly=0.0, growth=0.0, may_grow=False),
    "report against ledger, noisy": dict(noise=0.005, weekly=0.0, growth=0.0, may_grow=False),
    "table volume": dict(noise=0.03, weekly=0.12, growth=0.001, may_grow=True),
    "table mean": dict(noise=0.01, weekly=0.03, growth=0.0, may_grow=True),
}
FAULTS: dict[str, Callable[[int], float]] = {
    "one bad day (-20%)": lambda i: 0.8 if i == 0 else 1.0,
    "level moves (+5%)": lambda i: 1.05,
    "slow drift (0.2% a day)": lambda i: 1 + 0.002 * (i + 1),
}
Detector = Callable[[dict[str, float], str, bool], bool]


def _series(rng: np.random.Generator, days: int, kind: dict, fault: Callable[[int], float] | None) -> dict[str, float]:
    week, begins = 1 + kind["weekly"] * rng.normal(size=7), HISTORY if fault else days
    return {str(START + timedelta(i)): float(1000 * week[i % 7] * (1 + kind["growth"] * i) * (fault(i - begins) if fault and i >= begins else 1.0) * (1 + kind["noise"] * rng.normal()))
            for i in range(days)}


def three_sigma(series: dict[str, float], day: str, may_grow: bool) -> bool:
    past = [v for d, v in sorted(series.items()) if d < day][-28:]
    return abs(series[day] - statistics.fmean(past)) > 3 * statistics.stdev(past)


def isolation_forest(series: dict[str, float], day: str, may_grow: bool) -> bool:
    from sklearn.ensemble import IsolationForest
    values = [v for d, v in sorted(series.items()) if d <= day]
    rows = np.array([[v / statistics.median(values[max(0, i - 28):i:7][:4]), v / values[i - 1], v / statistics.fmean(values[i - 7:i])] for i, v in enumerate(values) if i >= 28])
    return bool(IsolationForest(n_estimators=50, contamination=0.01, random_state=0).fit(rows[:-1]).predict(rows[-1:])[0] == -1)


def secant(series: dict[str, float], day: str, may_grow: bool) -> bool:
    known = {d: v for d, v in series.items() if d <= day}
    return bool(level(known, day)) or creep(known, day, may_grow) is not None


DETECTORS: dict[str, Detector] = {"three_sigma": three_sigma, "isolation_forest": isolation_forest, "secant": secant}


def _alarms(detector: Detector, series: dict[str, float], may_grow: bool, days: int) -> Iterator[int]:
    ordered = sorted(series)
    return (i for i in range(days) if detector(series, ordered[HISTORY + i], may_grow))


def _trial(job: tuple[int, str, str | None, str]) -> list[int]:
    """The days with an alarm, counted from 1: all of them on a healthy series, the first one after a fault."""
    seed, kind_name, fault, name = job
    kind, detector = KINDS[kind_name], DETECTORS[name]
    rng = np.random.default_rng(seed)
    if fault is None:
        return [i + 1 for i in _alarms(detector, _series(rng, HISTORY + HEALTHY, kind, None), kind["may_grow"], HEALTHY)]
    first = next(_alarms(detector, _series(rng, HISTORY + WATCHED, kind, FAULTS[fault]), kind["may_grow"], _window(fault)), None)
    return [] if first is None else [first + 1]


def _window(fault: str) -> int:
    return 1 if fault.startswith("one bad day") else WATCHED


def run(seed: int, series: int) -> list[dict]:
    """The slow detector gets fewer series, and the table says how many."""
    out, jobs = [], []
    for k, kind in enumerate(KINDS):
        for f, fault in enumerate((None, *FAULTS)):
            for name in DETECTORS:
                n = max(series // 10, 10) if name == "isolation_forest" else series
                jobs.append(((kind, fault, name), [(seed + 1_000_003 * k + 10_007 * f + i, kind, fault, name) for i in range(n)]))
    with ProcessPoolExecutor(WORKERS) as pool:
        found = iter(list(pool.map(_trial, [j for _, part in jobs for j in part], chunksize=8)))
    healthy: dict[tuple[str, str], list[list[int]]] = {}
    for (kind, fault, name), part in jobs:
        results = [next(found) for _ in part]
        row = dict(series=kind, fault=fault or "none", detector=name, n=len(part))
        if fault is None:
            healthy[kind, name] = results
            row.update(false_alarms_per_100_days=round(100 * sum(map(len, results)) / (HEALTHY * len(part)), 2), series_without_any=round(sum(not r for r in results) / len(part), 3))
        else:
            seen, quiet = [r[0] for r in results if r], healthy[kind, name]
            row.update(seen=round(len(seen) / len(part), 3), seen_95=[round(x, 3) for x in wilson(len(seen), len(part))], median_day=statistics.median(seen) if seen else None,
                       alarm_without_the_fault=round(sum(any(d <= _window(fault) for d in r) for r in quiet) / len(quiet), 3))
        out.append(row)
    return out


def _cell(r: dict) -> str:
    if r["fault"] == "none":
        return str(r["false_alarms_per_100_days"])
    return f"{100 * r['seen']:.0f}%" + (f", day {r['median_day']:g}" if r["median_day"] and _window(r["fault"]) > 1 else "")


def table(rows: list[dict]) -> str:
    """One line per series and fault: the share seen, and the day it was seen on in the middle case. What a detector hits by luck is `alarm_without_the_fault` in the results."""
    found = {(r["series"], r["fault"], r["detector"]): r for r in rows}
    head = [f"{name.replace('_', ' ').capitalize()}, {next(r['n'] for r in rows if r['detector'] == name)} series" for name in DETECTORS]
    lines = ["| Series | What happens | " + " | ".join(head) + " |", "|---|---|" + "--:|" * len(head)]
    return "\n".join(lines + [f"| {kind} | {'nothing: false alarms per 100 days' if fault == 'none' else fault} | " + " | ".join(_cell(found[kind, fault, name]) for name in DETECTORS) + " |"
                              for kind in KINDS for fault in ("none", *FAULTS)])


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--series", type=int, default=200)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    rows = run(a.seed, a.series)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(dict(seed=a.seed, history_days=HISTORY, healthy_days=HEALTHY, rows=rows), indent=1), encoding="utf-8", newline="\n")
    print(table(rows))


if __name__ == "__main__":
    main()

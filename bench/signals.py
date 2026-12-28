"""How often do healthy servers raise a signal, and how soon is a fault seen? The live detector of service/watching.py against two common rules.

Every server is made up: a day with quiet nights and busy hours, noise that lingers, spikes of a minute or two, and a backup every night at two.
The first three days a server is watched there is nothing to compare an hour with, so these days are counted apart.

  fixed_limit  over 90% for three minutes; for the other measures nobody has a number
  three_sigma  the last three minutes against the mean and spread of the last six hours
  secant       limit, usual range with what is known of this hour, and steady growth

python -m bench.signals --seed 20270418 --servers 60 --out docs/results/signals.json
python -m bench.signals --write    fills the tables of docs/live_signals.md from that file"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from bench.stats import wilson
from bench.suite import WORKERS
from service.readings import HOUR, about
from service.watching import GAP, LATELY, LOOK_BACK, OVER_AFTER, judge

DOCS = Path(__file__).resolve().parent.parent / "docs"
PAGE, RESULT = DOCS / "live_signals.md", DOCS / "results" / "signals.json"
STEP, LOOK, DAY = 30, 120, 24 * HOUR
LEARNING, WATCHED = 3, 2
#           quiet level, busy level, noise, height of a spike, height of the backup
MEASURES = {"cpu": (12, 34, 0.12, 40, 30), "mem": (52, 58, 0.01, 0, 2), "disk": (61, 61, 0.0005, 0, 0), "latency": (4, 7, 0.18, 30, 3), "net-in": (2e5, 3e6, 0.25, 6e6, 0), "disk-write": (3e5, 2e6, 0.3, 2e7, 4e7)}
FAULTS: dict[str, tuple[str, float, Callable[[np.ndarray, np.ndarray], np.ndarray]]] = {
    "A process takes the whole processor": ("cpu", HOUR, lambda v, age: np.full_like(v, 98.0) + np.sin(age) * 1.5),
    "Processor use up by 15 points": ("cpu", HOUR, lambda v, age: v + 15),
    "Answers take four times as long": ("latency", HOUR, lambda v, age: v * 4),
    "Answers take one and a half times as long": ("latency", HOUR, lambda v, age: v * 1.5),
    "Incoming traffic stops": ("net-in", HOUR, lambda v, age: v * 0),
    "Memory leaks, 5 points an hour": ("mem", 6 * HOUR, lambda v, age: np.minimum(v + 5 * age / HOUR, 100)),
    "A disk fills up, 2 points an hour": ("disk", 6 * HOUR, lambda v, age: np.minimum(v + 2 * age / HOUR, 100)),
}
Detector = Callable[[str, list[tuple[float, float]], float, list[tuple[float, float]], float | None], bool]


def _server(rng: np.random.Generator, measure: str, days: int) -> tuple[np.ndarray, np.ndarray]:
    quiet, busy, noise, spike, backup = MEASURES[measure]
    n, scale = days * DAY // STEP, rng.uniform(0.6, 1.5) if measure not in ("mem", "disk") else rng.uniform(0.8, 1.15)
    t = np.arange(n) * STEP
    hour, wander = t / HOUR % 24, np.zeros(n)
    kicks = rng.normal(0, noise, n)
    for i in range(1, n):
        wander[i] = 0.9 * wander[i - 1] + kicks[i] * 0.44
    v = (quiet + (busy - quiet) * np.clip(np.sin((hour - 7) / 13 * np.pi), 0, None) ** 0.7) * scale * (1 + wander)
    v[(hour >= 2) & (hour < 2.25)] += backup * scale
    for at in rng.integers(0, n, size=int(days * 4)):
        v[at:at + rng.integers(1, 5)] += spike * scale * rng.uniform(0.4, 1)
    return t, np.clip(v, 0, 100 if about(measure).unit == "%" else None)


def fixed_limit(measure: str, points: list, now: float, *_: object) -> bool:
    lately = [v for t, v in points if t > now - LATELY]
    return about(measure).unit == "%" and bool(lately) and min(lately) >= 90


def three_sigma(measure: str, points: list, now: float, *_: object) -> bool:
    before, lately = [v for t, v in points if t < now - GAP], [v for t, v in points if t > now - LATELY]
    return len(before) >= 30 and bool(lately) and abs(statistics.fmean(lately) - statistics.fmean(before)) > 3 * max(statistics.stdev(before), 1e-9)


def secant(measure: str, points: list, now: float, earlier: list, open_since: float | None) -> bool:
    return judge(measure, points, now, earlier, open_since) is not None


DETECTORS: dict[str, Detector] = {"fixed_limit": fixed_limit, "three_sigma": three_sigma, "secant": secant}


def _openings(detector: Detector, measure: str, t: np.ndarray, v: np.ndarray, start: float, end: float) -> list[float]:
    """When a signal would have opened. It closes, as in the service, once nothing was found for five minutes."""
    points = list(zip(t.tolist(), v.tolist()))
    hours = np.sort(v[:len(v) // 120 * 120].reshape(-1, 120), axis=1)
    low, high = hours[:, 6], hours[:, -7]
    opened, last = [], None
    for now in np.arange(start, end, LOOK).tolist():
        hour, still = int(now // HOUR), opened[-1] if last is not None and now - last <= OVER_AFTER else None
        earlier = [(low[h - 1:h + 2].min(), high[h - 1:h + 2].max()) for h in range(hour - 24, 0, -24)]
        found = detector(measure, points[max(0, int(((still or now) - LOOK_BACK) // STEP)):int(now // STEP) + 1], now, earlier, still)
        if found:
            if last is None or now - last > OVER_AFTER:
                opened.append(now)
            last = now
    return opened


def _healthy(job: tuple[int, int, str, str]) -> tuple[str, str, int, int]:
    seed, server, measure, name = job
    t, v = _server(np.random.default_rng([seed, server, list(MEASURES).index(measure)]), measure, LEARNING + WATCHED)
    opened = _openings(DETECTORS[name], measure, t, v, HOUR, (LEARNING + WATCHED) * DAY)
    return name, measure, sum(o < LEARNING * DAY for o in opened), sum(o >= LEARNING * DAY for o in opened)


def _faulty(job: tuple[int, int, str, str]) -> tuple[str, str, float | None]:
    seed, server, fault, name = job
    measure, within, change = FAULTS[fault]
    rng = np.random.default_rng([seed + 1, server, list(FAULTS).index(fault)])
    t, v = _server(rng, measure, LEARNING + 2)
    began = LEARNING * DAY + float(rng.integers(0, 24 * 60)) * 60
    hit = t >= began
    v[hit] = change(v[hit], t[hit] - began)
    opened = _openings(DETECTORS[name], measure, t, v, began, began + within)
    return fault, name, (opened[0] - began) / 60 if opened else None


def measure(seed: int, servers: int) -> dict:
    with ProcessPoolExecutor(WORKERS) as pool:
        quiet = list(pool.map(_healthy, [(seed, s, m, d) for s in range(servers) for m in MEASURES for d in DETECTORS], chunksize=8))
        faulty = list(pool.map(_faulty, [(seed, s, f, d) for s in range(servers) for f in FAULTS for d in DETECTORS], chunksize=8))
    healthy = [dict(detector=d, first_days=round(sum(r[2] for r in quiet if r[0] == d) / servers / LEARNING, 2), later=round(sum(r[3] for r in quiet if r[0] == d) / servers / WATCHED, 2),
                    by_measure={m: round(sum(r[3] for r in quiet if r[:2] == (d, m)) / servers / WATCHED, 2) for m in MEASURES}) for d in DETECTORS]
    faults = []
    for f, (m, within, _) in FAULTS.items():
        for d in DETECTORS:
            seen = [r[2] for r in faulty if r[:2] == (f, d)]
            times = [x for x in seen if x is not None]
            faults.append(dict(fault=f, measure=m, within_minutes=int(within / 60), detector=d, n=len(seen), seen=len(times), seen_95=[round(x, 3) for x in wilson(len(times), len(seen))], median_minutes=round(statistics.median(times), 1) if times else None))
    return dict(seed=seed, servers=servers, measures=len(MEASURES), learning_days=LEARNING, watched_days=WATCHED, healthy=healthy, faults=faults)


NAMES = {"fixed_limit": "A limit of 90%", "three_sigma": "Three times the spread", "secant": "Secant"}


def tables(found: dict) -> dict[str, str]:
    def rows(head: list[str], body: list[list[object]]) -> str:
        return "\n".join(f"| {' | '.join(map(str, r))} |" for r in [head, ["---"] * len(head), *body])

    def cell(f: dict) -> str:
        return f"{f['seen']} of {f['n']}" + (f", after {f['median_minutes']:.0f} minutes" if f["seen"] else "")
    by = {(f["fault"], f["detector"]): f for f in found["faults"]}
    return dict(healthy=rows(["Signals a day on one healthy server", f"First {found['learning_days']} days", "After that"], [[NAMES[h["detector"]], h["first_days"], h["later"]] for h in found["healthy"]]),
                faults=rows(["Fault", "Looked for", *NAMES.values()], [[f, f"{hours:.0f} hour{'s' * (hours != 1)}", *(cell(by[f, d]) for d in NAMES)] for f, hours in {f["fault"]: f["within_minutes"] / 60 for f in found["faults"]}.items()]))


def filled(page: str, found: dict) -> str:
    return put(page, tables(found))


def put(page: str, made: dict[str, str]) -> str:
    for name, table in made.items():
        page = re.sub(rf"(<!-- measured {name} -->\n).*?(<!-- end -->)", lambda m, table=table: f"{m.group(1)}\n{table}\n\n{m.group(2)}", page, count=1, flags=re.S)
    return page


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--servers", type=int, default=60)
    ap.add_argument("--out", type=Path, default=RESULT)
    ap.add_argument("--write", action="store_true", help="fill the tables of docs/live_signals.md, measure nothing")
    a = ap.parse_args()
    if a.write:
        PAGE.write_text(filled(PAGE.read_text(encoding="utf-8"), json.loads(RESULT.read_text(encoding="utf-8"))), encoding="utf-8", newline="\n")
        return
    if a.seed is None:
        ap.error("--seed is needed, so that somebody else can measure the same servers")
    found = measure(a.seed, a.servers)
    a.out.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(found, indent=1))


if __name__ == "__main__":
    main()

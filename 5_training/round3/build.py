"""Turns outages into tables and keeps them: python build.py sim 1-20000 | own | rcaeval

Every outage gives its whole table, tables thinned to 50, 25 and 10 percent, and a few damaged copies. The copy's name says what was done to it."""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import pickle
import random
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import data
import numpy as np
from features import damage, table, thin
from simulate import outage

OUT = Path.home() / "data/tables2"
warnings.filterwarnings("ignore")


def copies(o, damaged: int, thinned=(0.5, 0.25, 0.1)) -> list[dict]:
    r = random.Random(f"copies {o.source} {o.name}")
    rows = [table(o) | dict(copy="whole")]
    for keep in thinned:
        rows.append(table(thin(o, keep, r)) | dict(copy=f"thin {keep}"))
    for _ in range(damaged):
        found, what = damage(o, r)
        rows.append(table(found) | dict(copy="damaged", what=what))
    if o.source in ("practice2",) and o.series:
        rows.append(table(only_readings(o, r)) | dict(copy="damaged", what=["only readings"]))
    return [x for x in rows if len(x["nodes"]) > 1 and np.isfinite(x["x"]).all()]


def only_readings(o, r: random.Random):
    """Nothing but a few readings of every service, often far apart: what a metrics page exports."""
    step = r.choice((1, 1, 2, 5))
    if len(o.times) // step < 12:
        step = 1
    kinds = sorted({c.rpartition("_")[2] for c in o.series})
    kept = set(kinds) if r.random() < 0.4 else set(r.sample(kinds, min(len(kinds), r.choice((2, 3, 3, 4)))))
    short = r.choice((3, 4, 6, 100))  # readings after the start
    at = list(range(0, len(o.times), step))
    after = [i for i in at if o.times[i] >= o.since]
    at = [i for i in at if o.times[i] < o.since] + after[:short]
    return replace(o, spans=[], lines=[], times=[o.times[i] for i in at], series={k: [v[i] for i in at] for k, v in o.series.items() if k.rpartition("_")[2] in kept})


def _sims(job: tuple[int, int]) -> str:
    a, b = job
    out = OUT / f"sim_{a:06d}.pkl"
    if not out.exists():
        rows = []
        for seed in range(a, b):
            o = outage(seed)
            if seed >= 200_000 and seed % 2:
                bare = table(only_readings(o, random.Random(f"readings {seed}")))
                rows += [bare | dict(copy="damaged", what=["only readings"])] if len(bare["nodes"]) > 1 and np.isfinite(bare["x"]).all() else []
            rows += copies(o, 1 + (seed % 2), (0.25, 0.1) if seed >= 200_000 else ())
        for r in rows:
            r["x"] = r["x"].astype(np.float16)
        out.write_bytes(pickle.dumps(rows, 5))
    return out.name


def compact(o):
    """Lines of one shape from one service within a minute are kept once, with the first one's time and their count: that is how they are counted anyway.
    Where the requests are many, 20,000 spans of them drawn at random are enough."""
    from secant_court.said import shape
    seen, kept = {}, {}
    for at, node, level, text, n in o.lines:
        if text not in seen:
            seen[text] = shape(text)
        key = ((at - o.since) // 60, node, level, seen[text])
        old = kept.get(key)
        kept[key] = (min(at, old[0]), node, level, old[3], n + old[4]) if old else (at, node, level, text, n)
    spans = o.spans
    if len(spans) > 20_000:
        r = random.Random(f"fewer {o.name}")
        held = {t for t in sorted({s.trace for s in spans}) if r.random() < 20_000 / len(spans)}
        spans = [s for s in spans if s.trace in held]
    return replace(o, lines=list(kept.values()), spans=spans)


def calm(o):
    """The quiet minutes before a real fault, with a made-up alarm in their middle: nothing is wrong, and nobody may be named."""
    first, stop = max(o.times[0], o.since - 590), o.since - 20
    middle = (first + stop) / 2
    at = [i for i, x in enumerate(o.times) if first <= x < stop]
    opened = {}
    for s in o.spans:
        opened[s.trace] = min(opened.get(s.trace, s.start), s.start)
    return replace(o, since=middle, right=[], times=[o.times[i] for i in at], series={k: [v[i] for i in at] for k, v in o.series.items()}, lines=[x for x in o.lines if first <= x[0] < stop], spans=[s for s in o.spans if first <= opened[s.trace] < stop])


def _calm(job: tuple[int, list[Path], str]) -> str:
    i, files, name = job
    out = OUT / f"{name}_{i:04d}.pkl"
    if not out.exists():
        rows = []
        for f in files:
            o = compact(pickle.loads(f.read_bytes()))
            if o.since - o.times[0] > 200:
                rows += copies(calm(o), 1, (0.25,))
        out.write_bytes(pickle.dumps(rows, 5))
    return out.name


def _kept(job: tuple[int, list[Path]]) -> str:
    i, files, name = job
    out = OUT / f"{name}_{i:04d}.pkl"
    if not out.exists():
        rows = []
        for f in files:
            o = compact(pickle.loads(f.read_bytes()))
            rows += copies(o, 4 if o.source != "rcaeval" else 3)
        out.write_bytes(pickle.dumps(rows, 5))
    return out.name


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    what, workers = sys.argv[1], int(os.environ.get("WORKERS", 3))
    with ProcessPoolExecutor(workers) as pool:
        if what == "sim":
            a, b = map(int, sys.argv[2].split("-"))
            for x in pool.map(_sims, [(i, min(i + 100, b + 1)) for i in range(a, b + 1, 100)]):
                print(x, flush=True)
        else:
            outside = what in ("rcaeval", "rcaevalcalm")
            first = ("teastore", "oldfinal", "practice2")
            files = sorted(f for f in data.CACHE.glob("*.pkl") if (f.name.startswith(what) if what in first else f.name.startswith("rcaeval") == outside and not f.name.startswith(first)))
            step = 5 if outside or what == "teastore" else 20 if what in first else 40
            if outside and len(sys.argv) > 2:
                files = [f for f in files if any(p in f.name for p in sys.argv[2:])]
            name = what if len(sys.argv) < 3 else what + "_" + "_".join(sys.argv[2:])
            for x in pool.map(_calm if what == "rcaevalcalm" else _kept, [(i, files[i:i + step], name) for i in range(0, len(files), step)]):
                print(x, flush=True)


if __name__ == "__main__":
    main()

"""Variations of the measured test runs. Each one starts from readings that were really taken and changes them in one stated way, with a seed.
They are evidence level 6: useful to find where a method breaks, never proof of how it does on real incidents.

python SECANT_RESEARCH/synthetic_scenarios/vary.py"""
from __future__ import annotations

import csv
import json
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS, OUT = ROOT / "reconstructed_incidents/runs", ROOT / "synthetic_scenarios/cases"
Table = dict[str, list[float | None]]


def read(folder: Path) -> tuple[Table, dict]:
    with (folder / "telemetry.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return {c: [float(r[c]) if r[c] else None for r in rows] for c in rows[0]}, json.loads((folder / "truth.json").read_text(encoding="utf-8"))


def nodes(t: Table) -> list[str]:
    return sorted({c.rpartition("_")[0] for c in t if c != "time"})


def usual(t: Table, column: str, at: float) -> float:
    return statistics.median([v for x, v in zip(t["time"], t[column]) if x < at and v is not None] or [0.0])


def noise(t, truth, rng):
    size = rng.uniform(0.1, 0.4)
    return {c: v if c == "time" else [x if x is None else x * rng.lognormvariate(0, size) for x in v] for c, v in t.items()}, dict(noise=round(size, 3)), {}


def sampling(t, truth, rng):
    step = rng.choice([2, 3])
    return {c: v[::step] for c, v in t.items()}, dict(every=step), {}


def gaps(t, truth, rng):
    share = rng.uniform(0.1, 0.35)
    return {c: v if c == "time" else [None if rng.random() < share else x for x in v] for c, v in t.items()}, dict(lost=round(share, 3)), {}


def weaker(t, truth, rng):
    keep = rng.uniform(0.15, 0.5)
    out = {"time": t["time"]}
    for c, v in t.items():
        if c != "time":
            level = usual(t, c, truth["fault_on"])
            out[c] = [x if x is None or x0 < truth["fault_on"] else level + keep * (x - level) for x0, x in zip(t["time"], v)]
    return out, dict(strength=round(keep, 3)), {}


def bigger_system(t, truth, rng):
    out, copies = dict(t), rng.choice([2, 4])
    for n in range(copies):
        for c, v in t.items():
            if c != "time":
                held = [x for x0, x in zip(t["time"], v) if x0 < truth["fault_on"]]
                out[f"copy{n}-{c}"] = [rng.choice(held) if held else None for _ in v]
    return out, dict(healthy_copies=copies), {}


def misleading(t, truth, rng):
    others = [n for n in nodes(t) if n not in (truth["node"], *truth["also"]) and f"{n}_cpu" in t]
    node, times = rng.choice(others), rng.uniform(1.5, 2.5)
    early = truth["fault_on"] - rng.uniform(6, 12)
    out = dict(t)
    out[f"{node}_cpu"] = [x if x is None or x0 < early else x * times for x0, x in zip(t["time"], t[f"{node}_cpu"])]
    return out, dict(busier=node, times=round(times, 2), seconds_before_fault=round(truth["fault_on"] - early, 1)), {}


def hidden(t, truth, rng):
    gone = truth["node"] or rng.choice(nodes(t))
    return {c: v for c, v in t.items() if c.rpartition("_")[0] != gone}, dict(no_readings_from=gone), dict(answerable=False) if truth["node"] else {}


def renamed(t, truth, rng):
    names = nodes(t)
    new = {n: f"svc-{i:02d}" for i, n in enumerate(rng.sample(names, len(names)))}
    return {c if c == "time" else f"{new[c.rpartition('_')[0]]}_{c.rpartition('_')[2]}": v for c, v in t.items()}, dict(names=new), dict(node=new.get(truth["node"]), also=[new[a] for a in truth["also"]])


CHANGES = dict(noise=noise, sampling=sampling, gaps=gaps, weaker=weaker, bigger_system=bigger_system, misleading=misleading, hidden=hidden, renamed=renamed)


def compound(first: tuple[Table, dict], second: tuple[Table, dict]) -> tuple[Table, dict]:
    """The second run's departures from its own usual level are added to the first run, moment by moment after the fault."""
    (a, ta), (b, tb) = first, second
    start_a, start_b = (next(i for i, x in enumerate(t["time"]) if x >= truth["fault_on"]) for t, truth in (first, second))
    out = {"time": a["time"]}
    for c, v in a.items():
        if c == "time":
            continue
        level, other = usual(b, c, tb["fault_on"]) if c in b else 0.0, b.get(c, [])
        moved = lambda i: other[j] - level if 0 <= (j := i - start_a + start_b) < len(other) and i >= start_a and other[j] is not None else 0.0
        out[c] = [x if x is None else max(x + moved(i), 0.0) for i, x in enumerate(v)]
    return out, dict(together=[ta["run"], tb["run"]])


def write(name: str, t: Table, truth: dict) -> None:
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(t)
        w.writerows([["" if v is None else round(v, 6) for v in row] for row in zip(*t.values())])
    (folder / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8", newline="\n")


def main() -> None:
    made, runs = [], {f.name: read(f) for f in sorted(RUNS.iterdir()) if (f / "truth.json").exists()}
    for name, (t, truth) in runs.items():
        for change, how in CHANGES.items():
            seed = f"{name}/{change}"
            table, setting, override = how(t, truth, random.Random(seed))
            about = truth | dict(run=f"{name}__{change}", parent=name, change=change, setting=setting, change_seed=seed, measured=False, evidence_level=6, telemetry_provenance="changed copy of measured readings", answerable=True) | override
            write(about["run"], table, about)
            made.append(about)
    singles = [n for n, (_, x) in runs.items() if x["node"] and not x["also"]]
    rng = random.Random("compound")
    for i in range(40):
        a, b = rng.sample([n for n in singles if n.endswith(f"_{i % 3 + 1}")], 2)
        if runs[a][1]["node"] == runs[b][1]["node"]:
            continue
        table, setting = compound(runs[a], runs[b])
        about = runs[a][1] | dict(run=f"compound_{i:02d}", kind="compound", parent=a, change="compound", setting=setting, change_seed=f"compound/{i}", also=[runs[b][1]["node"]], measured=False, evidence_level=6, telemetry_provenance="sum of two measured runs", answerable=True)
        write(about["run"], table, about)
        made.append(about)
    print(len(made), "variations of", len(runs), "runs")


if __name__ == "__main__":
    main()

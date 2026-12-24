"""Failures in a made-up microservice system, written in the file layout of RCAEval. They check that the reader and the scorer work.
They are not evidence of how well either does on real systems. A caller's time includes the time of every service that it waits for."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

FAULTS = ("cpu", "mem", "disk", "delay", "loss")
_NAMES = ("frontend", "cart", "checkout", "payment", "email", "shipping", "currency", "catalog", "adservice", "recommendation")
_BEFORE = _AFTER = 300


def build(out: Path, seed: int, fault: str, run: int = 1) -> tuple[Path, str]:
    """One case under out/<service>_<fault>/<run>. Returns the folder and the faulty service."""
    rng = np.random.default_rng(seed)
    n, steps, t0 = len(_NAMES), _BEFORE + _AFTER, _BEFORE
    callers = {i: [int(rng.integers(0, i))] + ([int(rng.integers(0, i))] if i > 3 and rng.random() < 0.4 else []) for i in range(1, n)}
    guilty = int(rng.integers(1, n))
    load = 100 * (1 + 0.1 * np.sin(np.arange(steps) / 60)) * (1 + 0.03 * rng.normal(size=steps))
    columns = {}
    for i, name in enumerate(_NAMES):
        share = rng.uniform(0.3, 1.0)
        columns |= {f"{name}_workload": load * share * (1 + 0.03 * rng.normal(size=steps)), f"{name}_cpu": 0.2 * share * load / 100 * (1 + 0.05 * rng.normal(size=steps)),
                    f"{name}_mem": 2e8 * share * (1 + 0.01 * rng.normal(size=steps)), f"{name}_disk": 1e4 * share * (1 + 0.1 * rng.normal(size=steps)),
                    f"{name}_latency": 0.05 * share * (1 + 0.1 * rng.normal(size=steps)), f"{name}_error": np.clip(0.02 * rng.normal(size=steps), 0, None)}
    for i in range(n - 1, 0, -1):
        for up in callers[i]:
            columns[f"{_NAMES[up]}_latency"] = columns[f"{_NAMES[up]}_latency"] + columns[f"{_NAMES[i]}_latency"]
    ramp = np.clip((np.arange(steps) - t0) / rng.integers(2, 20), 0, 1)
    name = _NAMES[guilty]
    if fault in ("cpu", "mem", "disk"):
        columns[f"{name}_{fault}"] = columns[f"{name}_{fault}"] * (1 + rng.uniform(1.5, 4) * ramp)
    if fault == "loss":
        columns[f"{name}_error"] = columns[f"{name}_error"] + 0.3 * ramp
    slower, reached, front = {"cpu": 1.0, "mem": 0.4, "disk": 0.8, "delay": 4.0, "loss": 2.0}[fault] * rng.uniform(0.7, 1.3), {guilty: 0}, [guilty]
    while front:
        for up in callers.get(front.pop(0), []):
            if up not in reached:
                reached[up] = max(reached.values()) + int(rng.integers(1, 6))
                front.append(up)
    for i, lag in reached.items():
        columns[f"{_NAMES[i]}_latency"] = columns[f"{_NAMES[i]}_latency"] + 0.05 * slower * np.roll(ramp, lag) * (np.arange(steps) >= t0 + lag) * rng.uniform(0.7, 1.0)
    folder = out / f"{name}_{fault}" / str(run)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "data.csv").open("w", newline="", encoding="utf-8") as f:
        table = csv.writer(f)
        table.writerow(["time", *columns])
        table.writerows([1_700_000_000 + i, *(round(float(c[i]), 6) for c in columns.values())] for i in range(steps))
    (folder / "inject_time.txt").write_text(str(1_700_000_000 + t0), encoding="utf-8")
    return folder, name

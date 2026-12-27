"""Is something wrong, and since when? For a bundle that holds readings of services but no alert that says when it began.

Every reading of every service is compared with its first readings (the usual): how far it stands from their median, in units of their spread,
where the spread is never taken smaller than half their standard deviation or a twentieth of their median, so that a reading that hardly moved is
not judged by a spread of nothing. Each kind of reading (cpu, memory, errors, latency, workload, connections, pool) has a limit of its own,
learned from healthy recordings so that at most one healthy system in twenty raises an alarm (detect.json, written by
SECANT_RESEARCH/benchmarking/detect_services.py). An alarm needs two readings in a row beyond the limit. The first alarm names the moment."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

FILE = Path(__file__).with_name("detect.json")
USUAL, IN_A_ROW = 12, 2  # readings that set the usual; readings in a row that make an alarm


@dataclass(frozen=True)
class Alarm:
    at: float
    node: str
    measure: str
    how_far: float


@lru_cache(maxsize=1)
def limits() -> dict[str, float]:
    return json.loads(FILE.read_text(encoding="utf-8"))["limits"]


def kind_of(column: str) -> str:
    return column.rpartition("_")[2]


def standing(x: np.ndarray) -> np.ndarray:
    """For each reading and moment, how far it stands from its usual, in units of the usual spread. x: moments by readings, gaps already filled."""
    base = x[:USUAL]
    med = np.median(base, axis=0)
    mad = 1.4826 * np.median(np.abs(base - med), axis=0)
    spread = np.maximum.reduce([mad, 0.5 * base.std(axis=0), 0.05 * np.abs(med), np.full_like(med, 1e-9)])
    return np.abs(x - med) / spread


def filled(x: np.ndarray) -> np.ndarray:
    """A missing reading takes the last one before it; one missing from the start takes the first one there is."""
    x = x.copy()
    for j in range(x.shape[1]):
        col, seen = x[:, j], ~np.isnan(x[:, j])
        if not seen.any():
            col[:] = 0.0
            continue
        last = col[seen][0]
        for i in range(len(col)):
            last = col[i] = last if np.isnan(col[i]) else col[i]
    return x


def first_alarm(times: list[float], columns: list[str], x: np.ndarray, known: dict[str, float] | None = None) -> Alarm | None:
    if len(times) < USUAL + IN_A_ROW:
        return None
    known = known or limits()
    z = standing(filled(x))
    held = np.minimum(z[:-1], z[1:])
    best = None
    for j, column in enumerate(columns):
        limit = known.get(f"robust {kind_of(column)}")
        if limit is None:
            continue
        over = np.where(held[USUAL:, j] > limit)[0]
        if len(over):
            i = USUAL + over[0]
            if best is None or times[i + 1] < best.at:
                best = Alarm(times[i + 1], column.rpartition("_")[0], kind_of(column), float(held[i, j]))
    return best


def from_csv(text: str) -> Alarm | None:
    """The first alarm in the text of a telemetry.csv (a column `time` in seconds or ISO text, one column <service>_<measure> per reading)."""
    from .paths import moment
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or "time" not in rows[0]:
        return None
    head, t = rows[0], rows[0].index("time")
    body = sorted((r for r in rows[1:] if len(r) == len(head) and r[t]), key=lambda r: moment(r[t]))
    columns = [c for i, c in enumerate(head) if i != t and "_" in c]
    pick = [i for i, c in enumerate(head) if i != t and "_" in c]
    number = lambda v: float(v) if v not in ("", None) else np.nan
    try:
        x = np.array([[number(r[i]) for i in pick] for r in body], float)
    except ValueError:
        return None
    return first_alarm([moment(r[t]) for r in body], columns, x) if len(body) else None

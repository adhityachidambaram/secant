"""Measurements of services and jobs over time: whose own readings left their normal range, how far, and who was first.

telemetry.csv has a column `time` (ISO text or seconds) and one column <node>_<measure> per reading. The scale of a reading comes from the
minutes before the incident: its median and the spread between its quartiles, as in the RobustScorer of BARO (Pham, Ha and Zhang, FSE 2024).

Telemetry shows where a fault sits, never why, and nothing here can be undone on a copy. So it supports a suspect and never convicts one,
and an incident with nothing but telemetry stays at MEDIUM at best."""
from __future__ import annotations

import csv
import statistics
from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import isfinite
from pathlib import Path

FILE = "telemetry.csv"
OWN = ("cpu", "mem", "disk", "socket", "net", "pool", "connection", "queue")  # a node's own resources; latency and errors also rise in its callers
BEFORE, AFTER, IN_A_ROW = 10, 3, 3
OUT_OF_RANGE, CLEAR_LEAD = 6.0, 2.0
LEAD_SECONDS = 1800  # readings are compared with the time before the half hour that led up to the first failure


@dataclass(frozen=True)
class Telemetry:
    times: list[float]
    series: dict[str, list[float | None]]


@dataclass
class Reading:
    """One node: its strongest measure, by how many usual spreads it moved, and when its first measure left the normal range."""

    node: str
    measure: str
    score: float
    since: float | None
    own: bool
    out: list[str] = field(default_factory=list)


def seconds(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        at = datetime.fromisoformat(text)
        return (at if at.tzinfo else at.replace(tzinfo=timezone.utc)).timestamp()


def _number(text: str | None) -> float | None:
    try:
        value = float(text or "nan")
    except ValueError:
        return None
    return value if isfinite(value) else None


def read(file: Path) -> Telemetry:
    with file.open(encoding="utf-8", newline="") as f:
        rows = csv.reader(f)
        head = next(rows, [])
        if "time" not in head:
            raise ValueError(f"{file.name} has no column named time")
        kept = [(seconds(r[head.index("time")]), r) for r in rows if len(r) == len(head) and r[head.index("time")]]
    kept.sort(key=lambda x: x[0])
    return Telemetry([t for t, _ in kept], {name: [_number(r[i]) for _, r in kept] for i, name in enumerate(head) if "_" in name})


def split_name(column: str) -> tuple[str, str]:
    node, _, measure = column.rpartition("_")
    return node, measure


def _scaled(values: list[float | None], cut: int) -> list[float | None] | None:
    """Distance from the usual level in usual spreads. The spread is floored at 1% of the level, or a constant reading would shout at any wobble."""
    before = [v for v in values[:cut] if v is not None]
    if len(before) < BEFORE or sum(v is not None for v in values[cut:]) < AFTER:
        return None
    low, middle, high = statistics.quantiles(before, n=4, method="inclusive")
    spread = max(high - low, 0.01 * abs(middle), 1e-9)
    return [None if v is None else (v - middle) / spread for v in values[cut:]]


def rank(t: Telemetry, since: float) -> list[Reading]:
    """Nodes from most to least likely to hold the fault. A single spike does not count; among nodes that moved about as far as the strongest
    one, those whose own resources moved come before those that only got slower, and then the earlier one comes first."""
    cut, nodes = bisect_left(t.times, since), {}
    for column, values in t.series.items():
        node, measure = split_name(column)
        scaled = _scaled(values, cut)
        if scaled is None:
            continue
        sizes = sorted((abs(z) for z in scaled if z is not None), reverse=True)
        score, own = sizes[min(IN_A_ROW, len(sizes)) - 1], any(w in measure.lower() for w in OWN)
        seen = nodes.setdefault(node, Reading(node, measure, -1.0, None, False))
        if score > OUT_OF_RANGE:
            start = _start(scaled)
            seen.out.append(measure)
            seen.own = seen.own or own
            if start is not None:
                seen.since = min(t.times[cut + start], seen.since if seen.since is not None else float("inf"))
        if score > seen.score:
            seen.measure, seen.score = measure, score
    found = sorted(nodes.values(), key=lambda r: -r.score)
    if not found:
        return []
    near = [r for r in found if r.score * CLEAR_LEAD >= found[0].score]
    return sorted(near, key=lambda r: (not r.own, r.since if r.since is not None else float("inf"), -r.score)) + found[len(near):]


def _start(scaled: list[float | None]) -> int | None:
    """The first of several readings in a row that are out of range."""
    run = 0
    for i, z in enumerate(scaled):
        run = run + 1 if z is not None and abs(z) > OUT_OF_RANGE else 0
        if run == IN_A_ROW:
            return i - IN_A_ROW + 1
    return None


def baro(t: Telemetry, since: float) -> list[str]:
    """The published scorer, to compare with: the largest value after the incident, scaled by median and quartiles from before it."""
    cut, best = bisect_left(t.times, since), {}
    for column, values in t.series.items():
        before, after = [v for v in values[:cut] if v is not None], [v for v in values[cut:] if v is not None]
        if len(before) < 4 or not after or len({*before, *after}) == 1:
            continue
        low, middle, high = statistics.quantiles(before, n=4, method="inclusive")
        node = split_name(column)[0]
        best[node] = max(best.get(node, float("-inf")), (max(after) - middle) / ((high - low) or 1.0))
    return sorted(best, key=lambda node: -best[node])

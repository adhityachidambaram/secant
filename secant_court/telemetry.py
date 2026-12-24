"""Measurements of services and jobs over time: which node holds the fault, how far its readings rose, and since when.

telemetry.csv has a column `time` (ISO text or seconds) and one column <node>_<measure> per reading. Every measure is compared with itself: the
level it has held since it left its usual range, against its level before the incident.

Whoever waits for a slow node gets slow too, and when packets are lost, the callers suffer more than the node that loses them. So the largest
rise is only where the search begins. A node whose own resources rose about as much explains it. Otherwise the waiting time is followed down to
a node that is normally faster, so it can be what the others wait for, and that has clearly slowed as well.

Telemetry shows where a fault sits, never why, and nothing here can be undone on a copy. So it supports a suspect and never convicts one,
and an incident with nothing but telemetry stays at MEDIUM at best."""
from __future__ import annotations

import csv
import re
import statistics
from bisect import bisect_left
from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import exp, inf, isfinite, log
from pathlib import Path

FILE = "telemetry.csv"
OWN = ("cpu", "mem", "disk", "socket", "net", "pool", "connection", "queue")  # a node's own resources
WAITING = ("latency", "duration", "response", "-time", "wait", "delay", "lag")  # time spent, which rises in the callers as well
BEFORE, AFTER, IN_A_ROW = 10, 3, 3
OUT_OF_RANGE = 6.0
CLEAR_RISE = log(4 / 3)  # a third above the usual level
OWN_SHARE, WAITING_SHARE = 1 / 2, 1 / 8  # of the largest rise, in logarithms: what a node has to show on its own resources, or in waiting time, to explain it
LEAD_SECONDS = 1800  # readings are compared with the time before the half hour that led up to the first failure


@dataclass(frozen=True)
class Telemetry:
    times: list[float]
    series: dict[str, list[float | None]]


@dataclass(frozen=True)
class Move:
    """One measure: its usual level, how far it rose (logarithm of the ratio, 0 unless clear) and by how many usual spreads it moved."""

    measure: str
    usual: float
    level: float
    rise: float
    spreads: float
    since: float | None
    out: bool

    @property
    def text(self) -> str:
        if not self.usual:
            return f"{self.measure} went from 0 to {self.level:.3g}"
        return f"{self.measure} rose to {exp(self.rise):.1f} times its usual level" if self.rise else f"{self.measure} moved {self.spreads:.0f} usual spreads"


@dataclass
class Reading:
    """One node: the measure that moved most, and when its first measure left the usual range."""

    node: str
    move: Move
    since: float | None
    own: bool
    out: list[str] = field(default_factory=list)
    own_rise: float = 0.0
    waiting: Move | None = None

    @property
    def slowed(self) -> float:
        return self.waiting.rise if self.waiting else 0.0

    @property
    def rise(self) -> float:
        return max(self.own_rise, self.slowed)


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


def _held(values: list[float | None]) -> list[float]:
    return [v for v in values if v is not None]


def _usual(values: list[float | None], cut: int) -> tuple[float, float, float] | None:
    """The quartiles from before the incident, or nothing where there are too few readings to compare."""
    before = _held(values[:cut])
    return tuple(statistics.quantiles(before, n=4, method="inclusive")) if len(before) >= BEFORE and len(_held(values[cut:])) >= AFTER else None


def _far(values: list[float | None], cut: int, usual: tuple[float, float, float]) -> list[bool]:
    return [v is not None and abs(v - usual[1]) / _spread(usual) > OUT_OF_RANGE for v in values[cut:]]


def _spread(usual: tuple[float, float, float]) -> float:
    """Floored at 1% of the level, or a constant reading would shout at any wobble."""
    return max(usual[2] - usual[0], 0.01 * abs(usual[1]), 1e-9)


def _start(far: list[bool]) -> int | None:
    """The first of several readings in a row that are out of range."""
    return next((i for i in range(len(far) - IN_A_ROW + 1) if all(far[i:i + IN_A_ROW])), None)


def _move(measure: str, values: list[float | None], cut: int, usual: tuple[float, float, float], began: int, start: float | None, out: bool) -> Move:
    """A rise is clear when it is a third or more and three in four readings lie above three in four of those from before."""
    held = _held(values[began:]) or _held(values[cut:])
    low, level, _ = statistics.quantiles(held, n=4, method="inclusive") if len(held) > 1 else held * 3
    scale = usual[1] or max(_held(values[:cut]))
    rise = 0.0 if low <= usual[2] or scale < 0 else log(level / scale) if scale else inf
    return Move(measure, usual[1], level, rise if rise >= CLEAR_RISE else 0.0, abs(level - usual[1]) / _spread(usual), start, out)


def _of(words: tuple[str, ...], move: Move) -> bool:
    return any(w in move.measure.lower() for w in words)


def _percentile(move: Move) -> float:
    """A fault that hits some of the requests shows in the slowest ones first, so of several percentiles the highest is read."""
    found = re.search(r"(\d+(?:\.\d+)?)$", move.measure)
    return float(found[1]) if found else 0.0


def _reading(node: str, moves: list[Move]) -> Reading:
    own = [m for m in moves if _of(OWN, m)]
    waiting = max((m for m in moves if _of(WAITING, m) and m not in own and m.usual > 0), key=_percentile, default=None)
    telling = own + [waiting] * (waiting is not None)
    strongest = [m for m in telling if m.rise or m.out] or [m for m in moves if m.out] or telling or moves
    since = min((m.since for m in moves if m.since is not None), default=None)
    return Reading(node, max(strongest, key=lambda m: (m.rise, m.spreads)), since, any(m.out for m in own), [m.measure for m in moves if m.out], max((m.rise for m in own), default=0.0), waiting)


def rank(t: Telemetry, since: float) -> list[Reading]:
    """Nodes from most to least likely to hold the fault. All levels are taken from the moment the first node left its usual range. Where nothing
    rose clearly, the node that moved by the most usual spreads leads."""
    cut, moves = bisect_left(t.times, since), {}
    usual = {name: found for name, values in t.series.items() if (found := _usual(values, cut))}
    far = {name: _far(t.series[name], cut, found) for name, found in usual.items()}
    starts = {name: cut + at for name, f in far.items() if (at := _start(f)) is not None}
    began = min(starts.values(), default=cut)
    for name, found in usual.items():
        node, measure = split_name(name)
        start = t.times[starts[name]] if name in starts else None
        moves.setdefault(node, []).append(_move(measure, t.series[name], cut, found, began, start, sum(far[name]) >= IN_A_ROW))
    nodes = [_reading(node, found) for node, found in moves.items()]
    order = sorted(nodes, key=lambda r: (-r.rise, not r.move.out, not _of(OWN + WAITING, r.move), -r.move.spreads))
    lead = _followed_down(order)
    return lead + [r for r in order if r not in lead]


def _followed_down(order: list[Reading]) -> list[Reading]:
    if not order or not order[0].rise:
        return []
    lead = order[0]
    if busy := [r for r in order if r.own_rise >= max(CLEAR_RISE, OWN_SHARE * lead.rise)]:
        return [max(busy, key=lambda r: r.own_rise)]
    while not lead.own_rise and (below := [r for r in order if r.slowed and r.slowed >= WAITING_SHARE * lead.slowed and r.waiting.usual < lead.waiting.usual]):
        lead = max(below, key=lambda r: r.slowed)
    return [lead]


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

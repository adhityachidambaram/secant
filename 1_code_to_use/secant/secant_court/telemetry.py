"""Measurements of services and jobs over time: which node holds the fault, how far its readings rose, and since when.

telemetry.csv has a column `time` (ISO text or seconds) and one column <node>_<measure> per reading. Every measure is compared with itself: the
level it has held since the first node left its usual range, against its level before the incident.

Whoever waits for a slow node gets slow too, but the same delay is a smaller part of a longer wait. So the largest rise, as a ratio, is where the
search begins, for typical and for the slowest requests alike. A node whose own resources rose about as much explains it, unless that rise is
next to nothing beside what another node gained: an idle node that wakes up slows nobody.

A node whose answers get lost on the way has sent them already and hardly looks slower, while its callers wait. It is found one step further on:
all its requests, typical and slowest, take clearly longer, and still less than the leading node needs on a good day.

Where services report failures, stop sending readings, write new errors or lose time in recorded requests, the signs are weighed by what was
learned from failures with a known culprit, see signs.py.

Telemetry shows where a fault sits, never why, and nothing here can be undone on a copy. So it supports a suspect and never convicts one,
and an incident with nothing but telemetry stays at MEDIUM at best."""
from __future__ import annotations

import csv
import re
import statistics
from bisect import bisect_left
from dataclasses import dataclass, field, replace
from math import exp, inf, isfinite, log
from pathlib import Path
from typing import Iterable

from .paths import Path as Way
from .paths import moment as seconds
from .paths import tells
from .said import Said
from .signs import ASKED as ASKED_WORDS
from .signs import CLEAR, OWN, SILENT, WAITING, beliefs, certain, failing, grown, grows_at, jumped_alone, keeps, rose_clearly, signs, without_quiet

FILE = "telemetry.csv"
BEFORE, AFTER, IN_A_ROW = 10, 3, 3
OUT_OF_RANGE = 6.0
SWINGS = 2.0
BEYOND = 1.25  # times the largest swing it held in healthy times
CLEAR_RISE = CLEAR
OWN_SHARE = 1 / 2  # of the largest rise, in logarithms: what a node's own resources have to show to explain it
SMALL = 1 / 20  # of what the node with the most gained in the same measure: less is next to nothing, however large the ratio
ALWAYS = 0.9  # of the readings before the incident: a node that skips more than the rest is not missed when it is silent
PARTS, GROWN = 4, 3.0  # a growth is steady when each of so many parts stands above the one before; it counts from so many times what the measure grew by itself before
LEAD_SECONDS = 1800  # readings are compared with the time before the half hour that led up to the first failure


@dataclass(frozen=True)
class Telemetry:
    times: list[float]
    series: dict[str, list[float | None]]


@dataclass(frozen=True)
class Move:
    """One measure: its usual level, how far it rose (logarithm of the ratio, 0 where before and after overlap) and by how many usual spreads it moved."""

    measure: str
    usual: float
    level: float
    rise: float
    spreads: float
    since: float | None
    out: bool
    jump: float = 0.0  # logarithm of its highest reading since then against the highest one ever before, however short
    shift: float = 0.0  # logarithm of its average since the incident against its average before
    grows: float = 0.0  # logarithm of its last level against its usual one, where it went up steadily all the time and far more than it did before

    @property
    def text(self) -> str:
        if self.measure == SILENT:
            return f"{self.level:.0%} of its readings are missing"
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
    waits: list[Move] = field(default_factory=list)  # time spent, from the typical request to the slowest
    belief: float | None = None  # its share, where the learned signs decide
    sure: bool = False  # and enough of it, with a plain sign, to be named alone
    because: str | None = None  # real systems: a sign that puts it first by itself (came back small, held back), in words

    @property
    def slowed(self) -> float:
        return max((m.rise for m in self.waits), default=0.0)

    @property
    def rise(self) -> float:
        return max(self.own_rise, self.slowed)


def _number(text: str | None) -> float | None:
    try:
        value = float(text or "nan")
    except ValueError:
        return None
    return value if isfinite(value) else None


def read(file: Path) -> Telemetry:
    with file.open(encoding="utf-8", newline="") as f:
        return parse(f, file.name)


def parse(lines: Iterable[str], name: str = "the table of readings") -> Telemetry:
    rows = csv.reader(lines)
    head = next(rows, [])
    if "time" not in head:
        raise ValueError(f"{name} has no column named time")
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
    """Out of range is what lies further from the usual level than the fixed limit and than this service has ever stayed in healthy times."""
    away = [abs(v - usual[1]) / _spread(usual) if v is not None else 0.0 for v in values]
    held = max((min(away[i:i + IN_A_ROW]) for i in range(cut - IN_A_ROW + 1)), default=0.0)
    limit = max(OUT_OF_RANGE, BEYOND * held)
    return [a > limit for a in away[cut:]]


def _spread(usual: tuple[float, float, float]) -> float:
    """Floored at 1% of the level, or a constant reading would shout at any wobble."""
    return max(usual[2] - usual[0], 0.01 * abs(usual[1]), 1e-9)


def _start(far: list[bool]) -> int | None:
    """The first of several readings in a row that are out of range."""
    return next((i for i in range(len(far) - IN_A_ROW + 1) if all(far[i:i + IN_A_ROW])), None)


def _move(measure: str, values: list[float | None], cut: int, usual: tuple[float, float, float], began: int, start: float | None, out: bool) -> Move:
    """It rose when three in four readings lie above three in four of those from before, and twice as far up as it went by itself in healthy times."""
    held = _held(values[began:]) or _held(values[cut:])
    low, level, _ = statistics.quantiles(held, n=4, method="inclusive") if len(held) > 1 else held * 3
    scale = usual[1] or max(_held(values[:cut]))
    rise = 0.0 if low <= usual[2] or scale < 0 or level <= _swing(_held(values[:cut]), len(held), usual[1]) else log(level / scale) if scale else inf
    top, before = max(_held(values[cut:])), max(_held(values[:cut]))
    return Move(measure, usual[1], level, max(rise, 0.0), abs(level - usual[1]) / _spread(usual), start, out, max(log(top / before), 0.0) if top > 0 and before > 0 else 0.0, _shift(_held(values[:cut]), _held(values[cut:])), _growth(_held(values[:cut]), _held(values[cut:])))


def _shift(before: list[float], after: list[float]) -> float:
    usual, now = statistics.fmean(before), statistics.fmean(after)
    return log(now / usual) if usual > 0 and now > 0 else 0.0


def _steps(values: list[float]) -> list[float]:
    size = len(values) / PARTS
    return [statistics.median(values[round(i * size):round((i + 1) * size)]) for i in range(PARTS)]


def _growth(before: list[float], after: list[float]) -> float:
    if min(len(before), len(after)) < 2 * PARTS or min(*before, *after) <= 0:
        return 0.0
    usual, now = _steps(before), _steps(after)
    each, by_itself = [b - a for a, b in zip([usual[-1], *now], now)], max(abs(b - a) for a, b in zip(usual, usual[1:])) * len(after) / len(before)
    return log(now[-1] / usual[-1]) if min(each[1:]) > 0 and statistics.fmean(each[1:]) > GROWN * by_itself else 0.0


def grows(t: Telemetry, since: float) -> dict[str, float]:
    """What each service holds on to more and more from `since` on, in logarithms: the same as in `levels`, without the other measures."""
    cut, found = bisect_left(t.times, since), {}
    for name, values in t.series.items():
        node, measure = split_name(name)
        if keeps(measure) and (more := _growth(_held(values[:cut]), _held(values[cut:]))) and _usual(values, cut):
            found.setdefault(node, []).append(Move(measure, 0.0, 0.0, 0.0, 0.0, None, False, grows=more))
    return {node: most for node, moves in found.items() if (most := grows_at(moves))}


def _swing(before: list[float], length: int, usual: float) -> float:
    """The level a rise has to pass: the highest one that a stretch of healthy readings of the same length had, taken twice as far from the usual."""
    n = max(IN_A_ROW, min(length, len(before) // 4))
    return usual + SWINGS * (max(statistics.median(before[i:i + n]) for i in range(0, max(len(before) - n, 0) + 1, max(n // 4, 1))) - usual)


def _of(words: tuple[str, ...], move: Move) -> bool:
    return any(w in move.measure.lower() for w in words)


def _percentile(move: Move) -> float:
    found = re.search(r"(\d+(?:\.\d+)?)$", move.measure)
    return float(found[1]) if found else 0.0


def _reading(node: str, moves: list[Move]) -> Reading:
    own = [m for m in moves if _of(OWN, m)]
    waits = sorted((m for m in moves if _of(WAITING, m) and m not in own and m.usual > 0), key=_percentile)
    strongest = [m for m in own + waits if m.rise or m.out] or [m for m in moves if m.out] or own + waits or moves
    since = min((m.since for m in moves if m.since is not None), default=None)
    return Reading(node, max(strongest, key=lambda m: (m.rise, m.spreads)), since, any(m.out for m in own), [m.measure for m in moves if m.out], max((m.rise for m in own), default=0.0), waits)


def levels(t: Telemetry, since: float) -> dict[str, list[Move]]:
    """Every measure of every node against its usual level. All levels are taken from the moment the first node left its usual range."""
    cut, moves = bisect_left(t.times, since), {}
    usual = {name: found for name, values in t.series.items() if (found := _usual(values, cut))}
    far = {name: _far(t.series[name], cut, found) for name, found in usual.items()}
    starts = {name: cut + at for name, f in far.items() if (at := _start(f)) is not None}
    began = min(starts.values(), default=cut)
    for name, found in usual.items():
        node, measure = split_name(name)
        start = t.times[starts[name]] if name in starts else None
        moves.setdefault(node, []).append(_move(measure, t.series[name], cut, found, began, start, sum(far[name]) >= IN_A_ROW))
    for node, gone in _silences(t, cut).items():
        moves.setdefault(node, []).append(gone)
    return moves


def _silences(t: Telemetry, cut: int) -> dict[str, Move]:
    """Nodes that always sent something before and then nothing at all, several times in a row, while others still did."""
    sent: dict[str, list[bool]] = {}
    for name, values in t.series.items():
        node = split_name(name)[0]
        sent[node] = [a or v is not None for a, v in zip(sent.get(node) or [False] * len(values), values)]
    anyone = [any(row) for row in zip(*sent.values())]
    found = {}
    for node, there in sent.items():
        before, after = there[:cut], [(i, s) for i, s in enumerate(there[cut:], cut) if anyone[i]]
        start = _start([not s for _, s in after])
        if len(before) >= BEFORE and sum(before) >= ALWAYS * len(before) and start is not None:
            missing = sum(not s for _, s in after) / len(after)
            found[node] = Move(SILENT, 0.0, missing, 0.0, 0.0, t.times[after[start][0]], True)
    return found


def rank(t: Telemetry | None, since: float, said: dict[str, Said] | None = None, ways: dict[str, Way] | None = None) -> list[Reading]:
    moves = levels(t, since) if t else {}
    return held_back_first(moves, order(moves, said, ways), said, ways)


SMALL_AGAIN = True
HELD_BACK = True


def came_back_small(found: list[Move]) -> bool:
    """A service that was replaced or restarted and came back small: its own memory fell in one step, by a fifth or more and beyond its swings,
    and the requests it gets fell to a quarter or less. A planned restart shows the memory fall alone; the requests stay."""
    mem = [m for m in found if _of(("mem",), m) and m.usual > 0 and m.out and m.level <= 0.8 * m.usual]
    asked = [m for m in found if _of(ASKED_WORDS, m) and m.usual > 0 and m.level <= 0.25 * m.usual]  # its usual level, not its swings: requests come in bursts
    return bool(mem and asked)


def held_back(found: list[Move]) -> bool:
    """A neighbour seen only by its container (no requests or waits of its own), held back or suddenly busy: a database behind a service."""
    if any(_of(ASKED_WORDS + WAITING, m) for m in found):
        return False
    busy = lambda m: (m.usual > 0 and m.level >= 3 * m.usual) or (m.usual == 0 and m.level > 0 and _of(("throttl",), m))
    return any(_of(("throttl", "cpu"), m) and busy(m) for m in found)


def _tied(node: str, said: dict[str, Said] | None, ways: dict[str, Way] | None) -> bool:
    """Something links the node to the trouble: recorded requests reach it, or another service's own lines name it."""
    return node in (ways or {}) or any(node in (getattr(s, "blames", None) or ()) for s in (said or {}).values())


def held_back_first(moves: dict[str, list[Move]], nodes: list[Reading], said: dict[str, Said] | None = None, ways: dict[str, Way] | None = None) -> list[Reading]:
    """Real systems recorded by others (TeaStore): the sick service often says nothing itself while its callers fail. A service that came back
    small, or a container-only neighbour that is held back, is put first, never sure, when exactly one service shows it."""
    if not nodes:
        return nodes
    for test, on, words in ((came_back_small, SMALL_AGAIN, "its memory fell in one step and the requests it gets fell to a quarter or less: it was restarted or replaced and came back small, while others failed"),
                           (held_back, HELD_BACK, "it is seen only by its container, which was held back or suddenly busy, while the service in front of it slowed")):
        hit = [n for n, found in moves.items() if on and test(found)]
        if len(hit) != 1:
            continue
        if test is held_back and ways and not _tied(hit[0], said, ways):
            continue  # review W1: where requests were recorded, a busy container they never reach and no service's lines name (a nightly backup) is not put first
        first = next((r for r in nodes if r.node == hit[0]), None) or _reading(hit[0], moves[hit[0]])
        top = max((r.belief or 0.0 for r in nodes), default=0.0)
        return [replace(first, sure=False, because=words, belief=max(first.belief or 0.0, top) if first.belief is not None or top else None)] + \
               [replace(r, sure=False) for r in nodes if r.node != hit[0]]
    return nodes


def speaks(moves: dict[str, list[Move]], said: dict[str, Said] | None = None, ways: dict[str, Way] | None = None) -> bool:
    """Is there more to go by than waiting and resources? Failures, silence, requests that lose time or fail, and a service that was stopped or
    started always are. New errors in the logs, a short jump, more lines than before and memory that is never given back are where the readings leave it open: a clear rise is not overruled by them."""
    if failing(moves) or any(m.measure == SILENT for found in moves.values() for m in found) or tells(ways) or any(s.down or s.up for s in (said or {}).values()):
        return True
    first = next(iter(order_by_rule(moves)), None)
    return not (first and rose_clearly(moves[first.node])) and bool(any(s.trouble or s.louder for s in (said or {}).values()) or jumped_alone(moves) or grown(moves))


def order(moves: dict[str, list[Move]], said: dict[str, Said] | None = None, ways: dict[str, Way] | None = None) -> list[Reading]:
    """Nodes from most to least likely to hold the fault. Where failures, silence, new errors or requests speak, the learned worth of the signs
    decides, and the rule is one of them. A service that is only known from log lines or requests is weighed as well."""
    nodes = order_by_rule(moves)
    if not speaks(moves, said, ways):
        return nodes
    heard = [Reading(n, Move("readings kept", 0.0, 0.0, 0.0, 0.0, None, False), None, False) for n in also_known(said, ways) if n not in moves]
    rows, fails = signs(moves | {r.node: [] for r in heard}, nodes[0].node if nodes else None, said, ways), failing(moves)
    share, plainly = beliefs(rows), beliefs(without_quiet(rows))
    told = [replace(r, belief=share[r.node], sure=certain(rows[r.node], min(share[r.node], plainly[r.node])), **(dict(move=fails[r.node], own=False) if r.node in fails and not r.rise else {})) for r in nodes + heard]
    return sorted(told, key=lambda r: -r.belief)


def also_known(said: dict[str, Said] | None, ways: dict[str, Way] | None) -> list[str]:
    """Services with trouble in their log lines, those that went down or came up, those they blame, and those that requests pass through."""
    troubled = {n: s for n, s in (said or {}).items() if s.trouble}
    return sorted({*troubled, *(n for n, s in (said or {}).items() if s.down or s.up or s.louder), *(other for s in troubled.values() for other in s.blames), *(ways or {})})


def order_by_rule(moves: dict[str, list[Move]]) -> list[Reading]:
    """Nodes from most to least likely to hold the fault. Where nothing rose clearly, the node that moved by the most usual spreads leads."""
    most: dict[str, float] = {}
    for m in (m for found in moves.values() for m in found if m.rise >= CLEAR_RISE):
        most[m.measure] = max(most.get(m.measure, 0.0), m.level - m.usual)
    counts = lambda m: m.rise >= CLEAR_RISE and not (_of(OWN, m) and m.level - m.usual < SMALL * most[m.measure])
    nodes = [_reading(node, [m if counts(m) else replace(m, rise=0.0) for m in found]) for node, found in moves.items()]
    nodes.sort(key=lambda r: (-r.rise, not r.move.out, not _of(OWN + WAITING, r.move), -r.move.spreads))
    if not nodes or not nodes[0].rise:
        return nodes
    first = _at_fault(nodes)
    return [first] + [r for r in nodes if r is not first]


def _at_fault(nodes: list[Reading]) -> Reading:
    lead = nodes[0]
    if busy := [r for r in nodes if r.own_rise >= max(CLEAR_RISE, OWN_SHARE * lead.rise)]:
        return max(busy, key=lambda r: r.own_rise)
    quicker = [r for r in nodes if r.waits and r.waits[0].rise and r.waits[-1].rise and r.waits[-1].level < lead.waits[-1].usual]
    return max(quicker, key=lambda r: r.slowed, default=lead)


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

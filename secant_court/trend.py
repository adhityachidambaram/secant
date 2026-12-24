"""A level that creeps away a little every day. No single day looks odd; the small excesses add up (CUSUM, Page 1954).

Normal is read from the days before the last three weeks. The gap between the report and the ledger should be flat, so its level is
enough. A table may grow by itself, so its usual slope is needed too, and a slope takes eight weeks to know. One wild day is capped and
cannot raise this alarm: single days belong to health.py."""
from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import date

RECENT = 21
FLAT_NEEDS, GROWING_NEEDS = 14, 56
ALLOWANCE, LIMIT, CAP = 1.0, 9.0, 3.0  # in units of the usual scatter
SLOPE_DOUBT = 2.0  # standard errors of the usual slope that growth may be off by
_FLOOR = 1e-4


@dataclass(frozen=True)
class Creep:
    since: str
    change: float
    days: int

    def __str__(self) -> str:
        return f"has crept {'up' if self.change > 0 else 'down'} by {round(100 * abs(self.change), 1)}% since {self.since}, about {round(100 * abs(self.change) / self.days, 2)}% a day"


def creep(series: dict[str, float], day: str, may_grow: bool = True) -> Creep | None:
    """The slow change that is under way on this day, or None. Needs FLAT_NEEDS or GROWING_NEEDS normal days before the last three weeks."""
    days = [d for d in sorted(series) if d <= day and series[d]]
    normal, recent = days[:-RECENT], days[-RECENT:]
    if len(normal) < (GROWING_NEEDS if may_grow else FLAT_NEEDS) or days[-1] != day:
        return None
    usual = _usual_level(series, normal, may_grow)
    off = {d: series[d] / usual(d) - 1 for d in days}
    scatter = max(1.4826 * statistics.median(abs(off[d]) for d in normal), _FLOOR)
    allowed = {d: ALLOWANCE + (SLOPE_DOUBT * (len(normal) / 2 + i) * (12 / len(normal) ** 3) ** 0.5 if may_grow else 0.0) for i, d in enumerate(recent)}
    for sign in (1, -1):
        total, since = 0.0, None
        for d in recent:
            total = max(0.0, total + min(sign * off[d] / scatter, CAP) - allowed[d])
            since = None if total == 0 else since or d
        if total > LIMIT:
            return Creep(since, statistics.median(off[d] for d in recent[-3:]), recent.index(day) - recent.index(since) + 1)
    return None


def _usual_level(series: dict[str, float], normal: list[str], may_grow: bool):
    """The level of each weekday, and straight-line growth; both are medians, so a few bad days do not count."""
    number = lambda d: date.fromisoformat(d).toordinal()
    if not may_grow:
        level = statistics.median(series[d] for d in normal)
        return lambda d: level
    middle = statistics.median(map(number, normal))
    slope, level = 0.0, {}
    for _ in range(2):
        flat = {d: series[d] / (1 + slope * (number(d) - middle)) for d in normal}
        level = {p: statistics.median(v for d, v in flat.items() if number(d) % 7 == p) for p in range(7)}
        even = [(number(d), series[d] / level[number(d) % 7]) for d in normal]
        slope = statistics.median((y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(even) for x2, y2 in even[i + 14:])
    return lambda d: level[number(d) % 7] * (1 + slope * (number(d) - middle))

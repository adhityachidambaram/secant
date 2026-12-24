"""Is a table's day unlike its healthy days? Volume, level, duplicates, new values, empty values, copied days, broken join keys.

Every check answers with a reason in words, False for normal, or None for "cannot tell". None never clears a suspect."""
from __future__ import annotations

import re
import statistics
from datetime import date

import duckdb

from .bundle import Bundle, day_of, quoted
from .say import num, percent
from .trend import creep

LONG_HISTORY = 14
_CALLED = dict(rows="row count", mean="average")
SHORT_HISTORY = 5
_T998 = (7.17, 5.89, 5.21, 4.79, 4.50, 4.30, 4.14, 4.02, 3.93, 3.85)  # two-sided 99.8% points for 5 to 14 days


def _seasonal_ratios(series: dict[str, float], day: str, period: int = 7) -> tuple[float, list[float]] | None:
    """The day against the median of the other days on its weekday, and the same ratio for every earlier day."""
    if day not in series or sum(d < day for d in series) < 2 * period:
        return None
    phase = {d: date.fromisoformat(d).toordinal() % period for d in series if d <= day}
    peers: dict[int, list[tuple[str, float]]] = {}
    for d, p in phase.items():
        peers.setdefault(p, []).append((d, series[d]))

    def ratio(d: str) -> float | None:
        others = [v for x, v in peers[phase[d]] if x not in (d, day)]
        base = statistics.median(others) if len(others) >= 2 or (d != day and others) else None
        return series[d] / base if base else None

    now, past = ratio(day), [r for d in phase if d < day if (r := ratio(d)) is not None]
    return (now, past) if now is not None and len(past) >= period else None


def seasonal_abnormal(series: dict[str, float], day: str, period: int = 7, z: float = 3.5, clear: float = 2.0) -> str | bool | None:
    """Robust check for long histories, judged against the usual spread over the whole history, not over two or three weekdays."""
    found = _seasonal_ratios(series, day, period)
    if found is None:
        return None
    now, past = found
    spread, off = 1.4826 * statistics.median(abs(r - 1) for r in past), abs(now - 1)
    score = off / spread if spread else (float("inf") if off > 1e-6 else 0.0)
    if score > z:
        return (f"{num(series[day])} is {percent(off)} {'below' if now < 1 else 'above'} the usual level for this weekday "
                f"(normal spread {percent(spread)})")
    return False if score <= clear else None


def _short_history_score(past: list[float], now: float) -> float:
    """How far a value sits from a few earlier days, in units of the 99.8% prediction interval (Student's t)."""
    n, middle = len(past), statistics.fmean(past)
    return abs(now - middle) / (_T998[min(n, LONG_HISTORY) - 5] * max(statistics.stdev(past), 1e-9) * (1 + 1 / n) ** 0.5)


def abnormal(b: Bundle, table: str, day: str) -> str | bool | None:
    key = ("abnormal", table, day)
    if key not in b.memo:
        b.memo[key] = None  # stands while a loop in the lineage map comes back to this table
        verdict = _abnormal(b, table, day)
        b.memo[key] = _passed_on(b, table, day) if verdict is None else verdict
    return b.memo[key]


def speaks_of(verdict: str | bool | None, measure: str) -> bool:
    """Is it this measure that looked odd?"""
    return str(verdict).startswith(_CALLED[measure])


def _passed_on(b: Bundle, table: str, day: str) -> str | None:
    """This table alone cannot be judged, but a table built from it is clearly off, while the step between them did what it does every day.
    So the damage came in with this table: a normal ratio of output to input means the output only inherited it."""
    mine = b.metrics.get(table) or {}
    for meta in b.jobs.values():
        for out in meta["outputs"] if table in meta["inputs"] else []:
            theirs = b.metrics.get(out) or {}
            for measure in ("rows", "mean"):
                both = [d for d in sorted(mine) if d <= day and mine[d].get(measure) and (theirs.get(d) or {}).get(measure)]
                if len(both) <= SHORT_HISTORY or both[-1] != day or level({d: theirs[d][measure] / mine[d][measure] for d in both}, day) is not False:
                    continue
                moved, theirs_moved = (m[day][measure] / statistics.median(m[d][measure] for d in both[:-1]) - 1 for m in (mine, theirs))
                if abs(moved) >= 0.5 * abs(theirs_moved) and moved * theirs_moved > 0 and speaks_of(abnormal(b, out, day), measure):
                    return f"{_CALLED[measure]} {num(mine[day][measure])} is {percent(moved)} {'below' if moved < 0 else 'above'} its usual level, and {out} moved in step with it"
    return None


def level(series: dict[str, float], day: str) -> str | bool | None:
    """Is this day's value unlike the days before it? Weekday levels when two weeks are known, else the spread or the range of the few days there are."""
    past, now = [v for d, v in series.items() if d < day], series[day]
    if len(past) >= LONG_HISTORY:
        return seasonal_abnormal(series, day)
    low, high = min(past), max(past)
    if len(past) >= SHORT_HISTORY and high > low:
        off = _short_history_score(past, now)
        return f"{num(now)} is far from its last {len(past)} days ({num(low)} to {num(high)})" if off > 1 else None if off > 0.5 else False
    if now < low * 0.9 or now > high * 1.1:
        return f"{num(now)} is outside the healthy range {num(low)} to {num(high)}"
    if low == high and low and abs(now - low) / abs(low) > 1e-6:
        return f"{num(now)} differs from a value that was stable on every healthy day ({num(low)})"
    return False


def _abnormal(b: Bundle, table: str, day: str) -> str | bool | None:
    m = b.metrics.get(table)
    if not m:
        return None
    today, past = m.get(day), [v for d, v in m.items() if d < day]
    if today is None or not past:
        return None
    if today.get("rows", 0) == 0 and any(h.get("rows", 0) for h in past):
        return "no rows for the day"
    unsure = False
    for measure in ("rows", "mean"):
        series, long = {d: v[measure] for d, v in m.items() if measure in v and d <= day}, len(past) >= LONG_HISTORY
        if day not in series or not (long or len(series) == len(past) + 1):
            continue
        if verdict := level(series, day):
            return f"{_CALLED[measure]} {verdict}"
        unsure = unsure or verdict is None
        if measure == "mean" and (slow := creep(series, day)):
            return f"{_CALLED[measure]} {slow}"
    if today.get("dup_share", 0) - max(h.get("dup_share", 0) for h in past) > 0.02:
        return f"{percent(today['dup_share'])} of its rows are repeated"
    if "cats" in today:
        known = {c for h in past for c in h.get("cats", [])}
        new = [c for c in today["cats"] if c not in known]
        if known and new:
            return f"new values never seen on healthy days ({', '.join(map(str, new))})"
    if "columns" in today and any(h.get("columns") and h["columns"] != today["columns"] for h in past):
        return "schema differs from earlier days"
    return replayed_share(b, table, day) or join_fanout(b, table) or null_jump(b, table, day) or (None if unsure else False)


def null_jump(b: Bundle, table: str, day: str, rise: float = 0.1) -> str | None:
    """A column whose share of empty values jumps. Averages ignore empty values, so totals can fall while every mean looks normal."""
    day_col = b.day_column(table, day)
    others = [n for n, _ in b.columns(table) if n != day_col]
    if not day_col or not others or not b.ctx.spend():
        return None
    shares = ", ".join(f"AVG(CASE WHEN {quoted(n)} IS NULL THEN 1.0 ELSE 0.0 END)" for n in others)
    with b.con() as c:
        by_day = {r[0]: r[1:] for r in c.execute(f"SELECT {day_of(day_col)}, {shares} FROM {quoted(table)} GROUP BY 1").fetchall()}
    earlier = [v for d, v in by_day.items() if d is not None and d < day]
    for i, name in enumerate(others):
        if day in by_day and earlier and by_day[day][i] - (usual := max(v[i] for v in earlier)) > rise:
            return f"{round(100 * by_day[day][i])}% of {name} values are empty on the day (at most {round(100 * usual)}% before)"
    return None


def join_fanout(b: Bundle, table: str) -> str | None:
    """A table joined on a key must be unique on that key, or the join multiplies rows."""
    for sql in b.sql.values():
        for m in re.finditer(rf"JOIN\s+{re.escape(table)}\s+(\w+)\s+ON\s+(.+)", sql, re.I):
            alias, on = m.group(1), m.group(2).split("\n")[0]
            keys = sorted(set(re.findall(rf"\b{re.escape(alias)}\.(\w+)", on)) & {n for n, _ in b.columns(table)})
            if not keys or not b.ctx.spend():
                continue
            with b.con() as c:
                rows, distinct = c.execute(f"SELECT COUNT(*), COUNT(DISTINCT ({', '.join(map(quoted, keys))})) FROM {quoted(table)}").fetchone()
            if rows > distinct:
                return f"join key {', '.join(keys)} is not unique in {table} ({rows - distinct} extra rows): the join multiplies rows"
    return None


def replayed_share(b: Bundle, table: str, day: str) -> str | None:
    """Are the day's rows copies of an earlier day's rows? Compared with the day before, so data that always repeats does not count."""
    day_col = b.day_column(table, day)
    others = [n for n, _ in b.columns(table) if n != day_col]
    if not day_col or len(others) < 2:
        return None
    same = " AND ".join(f"y.{quoted(n)} IS NOT DISTINCT FROM x.{quoted(n)}" for n in others)
    name = quoted(table)
    of_x, of_y = (day_of(day_col).replace(quoted(day_col), f"{row}.{quoted(day_col)}") for row in "xy")
    try:
        with b.con() as c:
            def share(d: str) -> float | None:
                if not b.ctx.spend():
                    return None
                rows, copied = c.execute(
                    f"SELECT COUNT(*), COUNT(*) FILTER (WHERE EXISTS (SELECT 1 FROM {name} y WHERE {of_y} < $d AND {same})) "
                    f"FROM {name} x WHERE {of_x} = $d", dict(d=d)).fetchone()
                return copied / rows if rows else None
            days = sorted(str(r[0]) for r in c.execute(f"SELECT DISTINCT {day_of(day_col)} FROM {name}").fetchall()) if b.ctx.spend() else []
            earlier = [d for d in days if d < day]
            now, base = share(day), share(earlier[-1]) if len(earlier) >= 2 else 0.0
    except duckdb.Error:
        return None
    if now is not None and base is not None and now >= 0.5 and now - base >= 0.4:
        return f"{round(100 * now)}% of the day's rows repeat an earlier day's rows (replayed data)"
    return None

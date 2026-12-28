"""Examiner report 7: a total that agrees proves little while its parts don't, and a second witness counts only if it saw something of its own.

parts_disagree(): the report's own inputs, split by a column with a few values (a country, a currency, a region). A part that was there on
every earlier day and is gone today, or whose share of the day's amount is far from every earlier day, is a finding even when the sum fits.

repeats_the_report(): the ledger agrees, but on a day when the report is far from its own past. A ledger made from the same rows would agree
too, so its agreement doesn't settle that the number is right. The same rows held more than once today, and never before, settle that it isn't.
"""
from __future__ import annotations

import re
import statistics

from .bundle import day_of, is_number, quoted
from .say import num, percent

PARTS = True
WITNESS = True
_FEW = (2, 12)  # a column whose values split the day into this many parts
_DAYS = 14
_SHARE_DAYS = 7
_FAR = 1.6  # the report this many times its usual level, or below its inverse, is far from its own past


def _inputs(case) -> list[str]:
    """Tables on the way to the report, the report's own input aside, that the snapshot holds: where the day's rows pass."""
    b = case.b
    return sorted(t for t in case.path_tables if t in b.tables() and t not in case.report_inputs)


def _split(case, table: str) -> tuple[str, str, str, dict[str, dict[str, tuple[int, float]]]] | None:
    """The column that splits the table into a few parts on every day, and for each day each part's rows and amount."""
    b, day = case.b, case.day
    at = b.day_column(table, day)
    number = b.number_column(table, at) if at else None
    if not at or not b.ctx.spend():
        return None
    for name, kind in b.columns(table):
        if name == at or kind != "VARCHAR":
            continue
        amount = f"SUM(CAST({quoted(number)} AS DOUBLE))" if number else "COUNT(*)"
        with b.con() as c:
            rows = c.execute(f"SELECT {day_of(at)} AS d, CAST({quoted(name)} AS VARCHAR), COUNT(*), {amount} FROM {quoted(table)} "
                             f"WHERE {day_of(at)} <= ? GROUP BY 1, 2", [day]).fetchall()
        days: dict[str, dict[str, tuple[int, float]]] = {}
        for d, part, n, total in rows:
            days.setdefault(str(d), {})[str(part)] = (n, float(total or 0))
        past = [d for d in sorted(days) if d < day][-_DAYS:]
        sizes = [len(days[d]) for d in past]
        if len(past) >= 3 and day in days and _FEW[0] <= min(sizes) and max(sizes) <= _FEW[1] and len(set(sizes)) == 1:
            return name, at, number or "rows", {d: days[d] for d in [*past, day]}
    return None


def parts_disagree(case) -> str | None:
    if not PARTS:
        return None
    day, found = case.day, []
    for table in _inputs(case):
        split = _split(case, table)
        if not split:
            continue
        column, _, measure, days = split
        past, today = [d for d in days if d < day], days[day]
        always = set.intersection(*(set(days[d]) for d in past))
        if gone := sorted(always - set(today)):
            found.append(f"{table}.{column} has no rows for {', '.join(gone)} today, though {'it' if len(gone) == 1 else 'each'} had rows on every one of the last {len(past)} days")
            if made_up := _made_up(case, table, column, gone, past):  # review S2: proof of a fault, not an honest day: another part grew by about as much
                case.parts_hard = True
                found.append(made_up)
        whole = sum(v for _, v in today.values()) or 0.0
        for part in sorted(always & set(today)) if len(past) >= _SHARE_DAYS else ():  # a share's usual spread needs a week of days to be known
            shares = [days[d][part][1] / (sum(v for _, v in days[d].values()) or 1) for d in past]
            share, mid = today[part][1] / (whole or 1), statistics.median(shares)
            width = max(max(shares) - min(shares), 0.02)
            if gone and abs(share - mid) > 2 * width or abs(share - mid) > 4 * width:
                found.append(f"{part} in {table}.{column} makes up {percent(share)} of the day's {measure} today, against {percent(min(shares))} to {percent(max(shares))} on earlier days")
    if not found:
        return None
    case.parts_table = next(t for t in _inputs(case) if any(f.startswith(t + ".") or f" in {t}." in f for f in found))
    return "; ".join(found[:3])


def _made_up(case, table: str, column: str, gone: list[str], past: list[str]) -> str | None:
    """A part gone, and another part above anything it had before by at least half of what the gone part usually held, in some amount of the
    table: the total was kept by a second fault. A country that honestly sold nothing leaves the others as they were."""
    b, day = case.b, case.day
    at = b.day_column(table, day)
    summed = {m.lower() for q in b.sql.values() for m in re.findall(r"SUM\(\s*(?:\w+\.)?(\w+)", str(q), re.I)}  # the amounts the queries add up
    numbers = [n for n, t in b.columns(table) if is_number(t) and n != at]
    for number in [n for n in numbers if n.lower() in summed] or numbers:
        with b.con() as c:
            rows = c.execute(f"SELECT {day_of(at)}, CAST({quoted(column)} AS VARCHAR), SUM(CAST({quoted(number)} AS DOUBLE)) FROM {quoted(table)} "
                             f"WHERE {day_of(at)} <= ? GROUP BY 1, 2", [day]).fetchall()
        sums: dict[str, dict[str, float]] = {}
        for d, part, total in rows:
            sums.setdefault(str(part), {})[str(d)] = float(total or 0)
        for part in sums:  # each part measured against the parts that are neither gone nor itself, so a growing column and the gone part's absence cancel out
            if part in gone or day not in sums[part]:
                continue
            rest = [o for o in sums if o not in gone and o != part]
            base = lambda d: sum(sums[o].get(d, 0.0) for o in rest) or 1.0
            mine = [sums[part].get(d, 0.0) / base(d) for d in past]
            missing = statistics.median([sum(sums.get(g, {}).get(d, 0.0) for g in gone) / base(d) for d in past])
            now = sums[part][day] / base(day)
            if rest and missing > 0.02 and now > max(mine) and now - statistics.median(mine) >= 0.5 * missing:
                return (f"and {part} holds {num(sums[part][day])} of {number} today, {now / (statistics.median(mine) or 1):.1f} times its usual size beside the others: "
                        f"about what {', '.join(gone)} would have added")
    return None


def repeats_the_report(case) -> str | None:
    if not WITNESS or case.current is None:
        return None
    b, day = case.b, case.day
    held = {d for t in case.report_inputs for d in b.days_held(t).get(b.day_column(t, day) or "", set())}
    past = sorted(d for d in held if d < day)[-_DAYS:]
    history = [v for d in past if (v := case.published(d)) is not None]
    if len(history) < 3:
        return None
    usual = statistics.median(history)
    if not usual or 1 / _FAR < case.current / usual < _FAR:
        return None
    said = (f"the report's {num(case.current)} is {case.current / usual:.1f} times its usual {num(usual)}, and the ledger shows the same; "
            f"a ledger built from the same rows would agree too, so its agreement doesn't show the number is right")
    if twice := _held_twice(case):
        case.parts_table, case.parts_hard = twice[0], True
        said += f". {twice[1]}"
    return said


def _held_twice(case) -> tuple[str, str] | None:
    """Rows of today that are exact copies of each other, in an input that held no copies on earlier days."""
    b, day = case.b, case.day
    for table in _inputs(case):
        at = b.day_column(table, day)
        names = [quoted(n) for n, _ in b.columns(table)]
        if not at or not names or not b.ctx.spend():
            continue
        cols = ", ".join(names)
        with b.con() as c:
            rows = c.execute(f"SELECT {day_of(at)} >= ?, COUNT(*), COUNT(*) - COUNT(DISTINCT ({cols})) FROM {quoted(table)} WHERE {day_of(at)} <= ? GROUP BY 1",
                             [day, day]).fetchall()
        got = {bool(today): (n, extra) for today, n, extra in rows}
        n, extra = got.get(True, (0, 0))
        if n and extra >= 0.2 * n and got.get(False, (0, 0))[1] == 0:
            return table, f"{table} holds {extra} of its {n} rows for the day more than once, and no copies on earlier days"
    return None

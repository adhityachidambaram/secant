"""Examiner report 7: a total that agrees proves little while its parts don't, and a second witness counts only if it saw something of its own.

parts_disagree(): the report's own inputs, split by a column with a few values (a country, a currency, a region). A part that was there on
every earlier day and is gone today, or whose share of the day's amount is far from every earlier day, is a finding even when the sum fits.

repeats_the_report(): the ledger agrees, but on a day when the report is far from its own past. A ledger made from the same rows would agree
too, so its agreement doesn't settle that the number is right. The same rows held more than once today, and never before, settle that it isn't.
"""
from __future__ import annotations

import re
import statistics

from .bundle import day_of, is_number, is_whole, quoted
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


def _shown(b, part, case=None) -> str:
    """A part's name as the answer may show it: masked as every other text is (desk T6: an address used as a name stood there as it was).
    An empty name is kept apart from a part really called "None"."""
    shown = "(empty)" if part is None else b.redactor.redact_text(str(part)) if getattr(b, "redactor", None) else str(part)
    if case is not None:
        if not hasattr(case, "_raw_parts"):
            case._raw_parts = {}
        case._raw_parts[shown] = part
    return shown


def _splits(case, table: str) -> list[tuple[str, str, str, dict[str, dict[str, tuple[int, float]]]]]:
    """Every column that splits the table into a few parts on every day, and for each day each part's rows and amount. Desk T1: every such
    column is looked at, not only the first; a part may be missing on an earlier day; a text, an ENUM or a code column all count, a code
    column only when it holds the same few values on every earlier day."""
    b, day = case.b, case.day
    at = b.day_column(table, day)
    number = b.number_column(table, at) if at else None
    found = []
    if not at:
        return found
    for name, kind in b.columns(table):
        text = str(kind).upper().startswith(("VARCHAR", "ENUM", "TEXT", "STRING", "CHAR"))
        if name in (at, number) or not (text or is_whole(kind) or str(kind).upper() == "BOOLEAN") or not b.ctx.spend():
            continue
        amount = f"SUM(CAST({quoted(number)} AS DOUBLE))" if number else "COUNT(*)"
        with b.con() as c:
            rows = c.execute(f"SELECT {day_of(at)} AS d, CAST({quoted(name)} AS VARCHAR), COUNT(*), {amount} FROM {quoted(table)} "
                             f"WHERE {day_of(at)} <= ? GROUP BY 1, 2", [day]).fetchall()
        days: dict[str, dict[str, tuple[int, float]]] = {}
        for d, part, n, total in rows:
            days.setdefault(str(d), {})[_shown(b, part, case)] = (n, float(total or 0))
        past = [d for d in sorted(days) if d < day][-_DAYS:]
        sizes = [len(days[d]) for d in past]
        if len(past) < 3 or day not in days or not (_FEW[0] <= min(sizes) and max(sizes) <= _FEW[1]):
            continue
        if not text and len({frozenset(days[d]) for d in past}) != 1:  # a number column is a code only when it holds the same values every day
            continue
        found.append((name, at, number or "rows", {d: days[d] for d in [*past, day]}))
    return found


def _split(case, table: str):
    """The first column that splits the table (for the check that puts a second table back as it was)."""
    return next(iter(_splits(case, table)), None)


def parts_disagree(case) -> str | None:
    if not PARTS:
        return None
    day, found, gones = case.day, [], []
    for table, split in [(t, sp) for t in _inputs(case) for sp in _splits(case, t)]:
        column, _, measure, days = split
        past, today = [d for d in days if d < day], days[day]
        always = set.intersection(*(set(days[d]) for d in past))
        rows = {x: [days[d][x][0] for d in past if x in days[d]] for x in set().union(*(set(days[d]) for d in past))}
        total = lambda d: sum(n for n, _ in days[d].values()) or 1
        usual_share = {x: statistics.median([days[d][x][0] / total(d) for d in past if x in days[d]]) for x in rows}
        # desk U1: a part counts when it was there on more than half of the earlier days, and it is short when it has under half of its lowest
        # earlier row count today, none included; a part that is usually under 2% of the rows is noise unless another part proves it made up
        # healthy days: on a day when the whole table is smaller (a holiday, a quiet day), each part is held against its lowest count scaled to
        # the day's size, so only a part that shrank much more than the day is short; a part with no rows at all still is
        scale = min(1.0, total(day) / (statistics.median([total(d) for d in past]) or 1)) if SCALED else 1.0
        short = sorted(x for x, n in rows.items() if 2 * len(n) > len(past) and ((m := today.get(x, (0, 0.0))[0]) == 0 or m < 0.5 * min(n) * scale))
        weighty = [x for x in short if usual_share[x] >= _NOISE]
        gone = weighty
        if short and (made_up := _made_up(case, table, column, short, past)):  # review S2: proof of a fault, not an honest day: another part grew by about as much
            case.parts_hard = True
            found.append(_short_said(table, column, short, today, rows, past))
            found.append(made_up)
        elif weighty:
            found.append(_short_said(table, column, weighty, today, rows, past))
            gones.append((table, column, weighty, past))
        whole = sum(v for _, v in today.values()) or 0.0
        usual = statistics.median([abs(sum(v for _, v in days[d].values())) for d in past]) if past else 0.0
        steady = abs(whole) >= 0.2 * usual  # desk: a day whose amounts net to about zero makes every share meaningless
        for part in sorted(always & set(today)) if len(past) >= _SHARE_DAYS and steady else ():  # a share's usual spread needs a week of days to be known
            shares = [days[d][part][1] / (sum(v for _, v in days[d].values()) or 1) for d in past]
            share, mid = today[part][1] / (whole or 1), statistics.median(shares)
            width = max(max(shares) - min(shares), 0.02)
            if gone and abs(share - mid) > 2 * width or abs(share - mid) > 4 * width:
                found.append(f"{part} in {table}.{column} makes up {percent(share)} of the day's {measure} today, against {percent(min(shares))} to {percent(max(shares))} on earlier days")
    if not found:
        return None
    for table, column, gone, past in gones if ELSEWHERE and not case.parts_hard else ():
        if elsewhere := _made_up_elsewhere(case, table, column, gone, past):  # report 9: the second fault sits in another table; both are named
            case.parts_hard, case.parts_second = True, elsewhere[0]
            found.insert(1, elsewhere[1])
            break
    case.parts_table = next(t for t in _inputs(case) if any(f.startswith(t + ".") or f" in {t}." in f for f in found))
    return "; ".join(found[:3])


_NOISE = 0.02
SCALED = True
VOLUME = True


def _short_said(table: str, column: str, short: list[str], today: dict, rows: dict, past: list[str]) -> str:
    none = [x for x in short if not today.get(x, (0, 0.0))[0]]
    few = [x for x in short if x not in none]
    said = []
    if none:
        said.append(f"{table}.{column} has no rows for {', '.join(none)} today, though {'it' if len(none) == 1 else 'each'} had rows on "
                    + (f"every one of the last {len(past)} days" if all(len(rows[x]) == len(past) for x in none) else f"most of the last {len(past)} days"))
    for x in few:
        said.append(f"{table}.{column} has only {today[x][0]} rows for {x} today, against at least {min(rows[x])} on the earlier days it was there")
    return "; ".join(said)


def _made_up(case, table: str, column: str, gone: list[str], past: list[str]) -> str | None:
    """A part gone, and another part above anything it had before by at least half of what the gone part usually held, in some amount of the
    table: the total was kept by a second fault. A country that honestly sold nothing leaves the others as they were."""
    b, day = case.b, case.day
    at = b.day_column(table, day)
    summed = {m.lower() for q in b.sql.values() for m in re.findall(r"SUM\(\s*(?:\w+\.)?(\w+)", str(q), re.I)}  # the amounts the queries add up
    numbers = [n for n, t in b.columns(table) if is_number(t) and n != at and not _IDENTIFIER.search(n) and not (is_whole(t) and _unique(b, table, n))]
    for number in [n for n in numbers if n.lower() in summed] or numbers:  # report 10: an identifier is never added up as if it were an amount
        with b.con() as c:
            rows = c.execute(f"SELECT {day_of(at)}, CAST({quoted(column)} AS VARCHAR), SUM(CAST({quoted(number)} AS DOUBLE)), COUNT(*) FROM {quoted(table)} "
                             f"WHERE {day_of(at)} <= ? GROUP BY 1, 2", [day]).fetchall()
        sums: dict[str, dict[str, float]] = {}
        counts: dict[str, dict[str, int]] = {}
        for d, part, total, n in rows:
            sums.setdefault(_shown(b, part, case), {})[str(d)] = float(total or 0)
            counts.setdefault(_shown(b, part, case), {})[str(d)] = int(n)
        for part in sums:  # each part measured against the parts that are neither gone nor itself, so a growing column and the gone part's absence cancel out
            if part in gone or day not in sums[part]:
                continue
            rest = [o for o in sums if o not in gone and o != part]
            base = lambda d: sum(sums[o].get(d, 0.0) for o in rest) or 1.0
            mine = [sums[part].get(d, 0.0) / base(d) for d in past]
            missing = statistics.median([sum(sums.get(g, {}).get(d, 0.0) for g in gone) / base(d) for d in past])
            now = sums[part][day] / base(day)
            rows_base = lambda d: sum(counts[o].get(d, 0) for o in rest) or 1
            rows_mine = [counts[part].get(d, 0) / rows_base(d) for d in past]
            rows_now = counts[part].get(day, 0) / rows_base(day)
            rows_missing = statistics.median([sum(counts.get(g, {}).get(d, 0) for g in gone) / rows_base(d) for d in past])
            relabelled = rows_now - statistics.median(rows_mine) >= 0.5 * rows_missing  # desk T5: the gone part's rows came in under another label
            if rest and missing > 0.02 and now > max(mine) and now - statistics.median(mine) >= 0.5 * missing and not relabelled:
                return (f"and {part} holds {num(sums[part][day])} of {number} today, {now / (statistics.median(mine) or 1):.1f} times its usual size beside the others: "
                        f"about what {', '.join(gone)} would have added")
    return None


ELSEWHERE = True
_MATCH = 0.3  # what the other table's move added must be within this share of what the gone part usually adds


def _made_up_elsewhere(case, table: str, column: str, gone: list[str], past: list[str]) -> tuple[str, str] | None:
    """A part gone from one table, and another input table whose numbers moved today by just what brings the total back: put that table
    back as it was the day before, on a copy, and the total falls by about what the gone part added to the report on the last day it was
    there. An honest day moves by its own amount, not by the gone part's."""
    b, day = case.b, case.day
    if case.current is None or not past:
        return None
    from .replay import rebuild
    src = f"snap.main.{quoted(table)}"
    raw = [getattr(case, "_raw_parts", {}).get(g, g) for g in gone]
    listed = ", ".join("'" + str(g).replace("'", "''") + "'" for g in raw if g is not None) or "NULL"
    keep = f"(CAST({quoted(column)} AS VARCHAR) NOT IN ({listed}){' AND ' + quoted(column) + ' IS NOT NULL' if None in raw else ' OR ' + quoted(column) + ' IS NULL'})"
    shares = []
    for last in past[-3:]:  # what the gone part added to the report, as a share of it, on its last days
        full, _ = rebuild(b, last, {}, {})
        short, _ = rebuild(b, last, {}, {table: f"SELECT * FROM {src} WHERE {keep}"})
        if full and short is not None:
            shares.append(1 - short / full)
    share = statistics.median(shares) if shares else 0.0
    if not 0.02 < share < 0.8:
        return None
    for other in _inputs(case):
        if other == table or not (split := _split(case, other)):
            continue
        key, at, _, days = split
        if any(n != 1 for parts in days.values() for n, _ in parts.values()):  # one row for each part and day: a rate, a surcharge, a price
            continue
        before = max((d for d in days if d < day), default=None)
        numbers = [n for n, t in b.columns(other) if is_number(t) and not str(t).upper().endswith("INT") and "INT" not in str(t).upper() and n != at]
        if not before or not numbers:
            continue
        moved = _moved(case, other, key, at, numbers)
        if not moved:
            continue
        names = [n for n, _ in b.columns(other)]
        src, col = f"snap.main.{quoted(other)}", quoted(key)
        which = ", ".join("'" + m.replace("'", "''") + "'" for m in moved)
        pick = ", ".join(f"CASE WHEN CAST(t.{col} AS VARCHAR) IN ({which}) THEN COALESCE(p.{quoted(n)}, t.{quoted(n)}) ELSE t.{quoted(n)} END AS {quoted(n)}"
                         if n in numbers else f"t.{quoted(n)}" for n in names)
        view = (f"SELECT {pick} FROM {src} t LEFT JOIN (SELECT * FROM {src} WHERE {day_of(at)} = '{before}') p "
                f"ON CAST(t.{col} AS VARCHAR) = CAST(p.{col} AS VARCHAR) WHERE LEFT(CAST(t.{quoted(at)} AS VARCHAR), 10) = '{day}' "
                f"UNION ALL SELECT * FROM {src} WHERE {day_of(at)} <> '{day}'")
        was, _ = rebuild(b, day, {}, {other: view})
        if was is None or was >= case.current:
            continue
        added, usual = case.current - was, was * share / (1 - share)
        if abs(added - usual) <= _MATCH * usual:
            return other, (f"and {other} moved today by just what makes up for it: with {other} as it was on {before}, the total would be {num(was)}, "
                           f"short by {num(added)}, about what {', '.join(gone)} usually adds ({num(usual)} at today's size)")
    return None


def _moved(case, table: str, key: str, at: str, numbers: list[str]) -> list[str]:
    """The parts whose numbers today lie well outside every earlier day's: only these are put back, so that an honest small move elsewhere
    in the table doesn't count as the second fault."""
    b, day = case.b, case.day
    with b.con() as c:
        rows = c.execute(f"SELECT {day_of(at)}, CAST({quoted(key)} AS VARCHAR), {', '.join(f'CAST({quoted(n)} AS DOUBLE)' for n in numbers)} "
                         f"FROM {quoted(table)} WHERE {day_of(at)} <= ?", [day]).fetchall()
    seen: dict[str, dict[str, list]] = {}
    for d, part, *values in rows:
        seen.setdefault(part, {})[str(d)] = values
    moved = []
    for part, days in seen.items():
        if day not in days:
            continue
        earlier = [v for d, v in days.items() if d < day]
        for i, now in enumerate(days[day]):
            old = [v[i] for v in earlier if v[i] is not None]
            if now is None or len(old) < 2:
                continue
            low, high = min(old), max(old)
            room = max(high - low, 0.05 * abs(statistics.median(old)) or 0.01)
            if now > high + room or now < low - room:
                moved.append(part)
                break
    return sorted(moved)


_IDENTIFIER = re.compile(r"(^|_)(id|ids|key|code|no|num|number|seq|sequence|index|idx|version|zip|postcode|phone)$|^(id|key)_", re.I)


def _unique(b, table: str, column: str) -> bool:
    """A whole-number column with a different value on (almost) every row: a row number or an identifier, not an amount."""
    with b.con() as c:
        n, distinct = c.execute(f"SELECT COUNT(*), COUNT(DISTINCT {quoted(column)}) FROM {quoted(table)}").fetchone()
    return bool(n) and distinct >= 0.95 * n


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
    elif VOLUME and (moved := _volume_explains(case, past, case.current / usual)):  # healthy days: more or fewer real rows, each of its own, and the
        case.volume_day = moved                                                     # total moved with them: a busy day or a holiday, not a doubt
        return None
    return said


_BOOKKEEPING = re.compile(r"(^|_)(id|uuid|guid|key|pk|load\w*|ingest\w*|insert\w*|batch\w*|run\w*|seq\w*|row_?num\w*|etl\w*|file\w*)$|_at$|_ts$|^ts$|^_", re.I)


def _volume_explains(case, past: list[str], ratio: float) -> str | None:
    """The day's distinct rows in the report's inputs moved as the report did (within a quarter), so the change is how much happened, not what each row says."""
    b, day = case.b, case.day
    support = None
    for table in _inputs(case):
        at = b.day_column(table, day)
        if not at or not past or not b.ctx.spend():
            continue
        keep = [quoted(n) for n, _ in b.columns(table) if not _BOOKKEEPING.search(str(n))]  # review X1: ids, load numbers and load times aside
        if not keep:
            continue
        with b.con() as c:
            got = c.execute(f"SELECT CAST({day_of(at)} AS VARCHAR), COUNT(*), COUNT(DISTINCT ({', '.join(keep)})) FROM {quoted(table)} WHERE {day_of(at)} <= ? GROUP BY 1",
                            [day]).fetchall()
        counts = {d: n for d, n, _ in got}
        repeated = {d: 1 - k / n for d, n, k in got if n}
        before = [counts[d] for d in past if counts.get(d)]
        if len(before) < 3 or not counts.get(day):
            continue
        if repeated.get(day, 0) > max([repeated.get(d, 0) for d in past] or [0]) + 0.05:  # review X1: rows loaded again under a new id or load
            return None                                                                    # number are copies, not a busy day
        if _repeated_keys(b, table, at, day):
            return None
        rows = counts[day] / statistics.median(before)
        if abs(rows / ratio - 1) <= 0.25:
            support = f"{table} holds {rows:.1f} times its usual rows for the day, each of its own, and the total moved with them ({ratio:.1f} times)"
    return support


def _repeated_keys(b, table: str, at: str, day: str) -> bool:
    """A previously unique business key suddenly repeating makes a volume-only explanation unsafe."""
    for column, _ in b.columns(table):
        if not re.search(r"(^|_)(id|uuid|key|pk)$", column, re.I):
            continue
        if not b.ctx.spend():
            return True
        key, stamp = quoted(column), day_of(at)
        with b.con() as c:
            rows = c.execute(
                f"SELECT {stamp}, count(*), count({key}), count(distinct {key}) "
                f"FROM {quoted(table)} WHERE {stamp} <= ? GROUP BY 1", [day]
            ).fetchall()
        counts = {today: (n, present, distinct) for today, n, present, distinct in rows}
        history = [v for d, v in counts.items() if d < day]
        now, present, distinct = counts.get(day, (0, 0, 0))
        if sum(v[0] for v in history) >= 10 and all(n == k for n, _, k in history) and now >= 4 and now == present and distinct <= 0.8 * now:
            return True
    return False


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

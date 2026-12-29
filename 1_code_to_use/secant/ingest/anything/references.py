"""The reference totals of a bundle: one number a day from a ledger, a settlement or a control total. Rows by region or shop add up to the day's number,
rows in several currencies don't, and two files that disagree about a day are never settled by the order they were read in."""
from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

from secant_court.bundle import day_of, is_number, quoted
from secant_court.db import connect
from secant_court.say import listed, num

from . import meaning
from .recognise import Said
from .times import moment

SAME, FOLLOWS, FEW_DAYS = 0.005, 0.8, 3
_WHOLE = re.compile(r"^(all|total|overall|grand total|sum|\*)$", re.I)
_MONEY_NAME = re.compile(r"(^|_)(currency|ccy|curr)(_|$)", re.I)
_LATER = re.compile(r"(^|_)(version|revision|rev|posted|updated|corrected|booked|created|loaded)(_|$)", re.I)
_STAGES = ("draft", "provisional", "preliminary", "open", "pending", "estimate", "estimated", "actual", "closed", "settled", "final", "corrected")  # from the first word to the last one

Days = dict[str, float]


def by_source(found: list[Said], assumed: list[str], missing: list[str]) -> dict[str, Days]:
    """{file: {day: value}}. What had to be added up, or could not be, is written down."""
    rows: dict[str, dict[str, list[tuple[float, dict[str, str]]]]] = defaultdict(lambda: defaultdict(list))
    for s in found:
        source = "/".join(s.where) or "the reference"
        totals = {k: n for k, v in s.days.items() if (n := meaning.number(v)) is not None}
        at = s.when("day") or s.when("time")
        value = next((n for v in s.all("expected", "value", "observed") if (n := meaning.number(v)) is not None), None)
        if value is None and at:
            value = next(iter(s.measured.values()), None)
        if at and value is not None:
            totals[at[:10]] = value
        said = {k: str(v).strip() for k, v in s.record.value.items() if isinstance(v, str) and meaning.number(v) is None and not moment(v)} | ({"": s.named} if s.named else {})
        later = {k: str(v) for k, v in s.record.value.items() if _LATER.search(k)}
        for day, v in totals.items():
            rows[source][(moment(day) or day)[:10]].append((v, said | later))
    return {source: _one_a_day(source, days, assumed, missing) for source, days in rows.items()}


def _one_a_day(source: str, days: dict[str, list[tuple[float, dict[str, str]]]], assumed: list[str], missing: list[str]) -> Days:
    out: Days = {}
    added, mixed = set(), set()
    for day, rows in days.items():
        if len(rows) == 1:
            out[day] = rows[0][0]
            continue
        split = sorted({k for _, said in rows for k in said if len({other.get(k) for _, other in rows}) > 1})
        versions = [k for k in split if _LATER.search(k) or all((said.get(k) or "").lower() in _STAGES for _, said in rows)]
        parts = [k for k in split if k not in versions]
        if len({(v, tuple(sorted(said.items()))) for v, said in rows}) == 1 or not split:  # written twice, or nothing tells the rows apart: the last one, as written
            out[day] = rows[-1][0]
        elif whole := [v for v, said in rows if parts and all(_WHOLE.match(said.get(k) or "") for k in parts)]:
            out[day] = whole[-1]
        elif any(_MONEY_NAME.search(k) for k in parts):
            mixed.add(day)
        else:
            newest: dict[tuple, tuple[str, float]] = {}
            for v, said in rows:  # of several versions of one part, the newest stands
                part, version = tuple(said.get(k) for k in parts), max((said.get(k) or "" for k in versions), key=_as_order, default="")
                if part not in newest or _as_order(version) >= _as_order(newest[part][0]):
                    newest[part] = version, v
            out[day] = round(sum(v for _, v in newest.values()), 6)
            if parts:
                added.update(parts)
    if added:
        assumed.append(f"{source} holds several rows a day, by {listed(k or 'name' for k in sorted(added))}: they were added up to the day's number")
    if mixed:
        missing.append(f"one reference total for {listed(sorted(mixed)[-3:])}: {source} holds amounts in several currencies, which can't be added up")
    return out


def _as_order(text: str) -> tuple:
    n = _STAGES.index(text.lower()) if text.lower() in _STAGES else meaning.number(text)
    return (0, n, "") if n is not None else (1, 0.0, moment(text) or text)


def settle(sources: dict[str, Days], day: str, stated: float | None, report: list[Days], assumed: list[str], missing: list[str]) -> Days:
    """One value a day from all files. A file that isn't about this report (it never agreed with it on earlier days, another one did) is left out. For a day on
    which the rest disagree, the one that the alert itself states is taken, and otherwise none: which one is right is for a person to say."""
    if len(sources) > 1:
        follows = {name for name, days in sources.items() if any(_follows(days, shown, day) for shown in report)}
        if follows and (off := sorted(n for n in sources if n not in follows and _clash(sources[n], [sources[f] for f in follows]))):
            assumed.append(f"{listed(off)} {'is' if len(off) == 1 else 'are'} not used as the reference: on earlier days {listed(sorted(follows))} said what the report says, and {'it' if len(off) == 1 else 'they'} did not")
            sources = {n: d for n, d in sources.items() if n not in off}
    out: Days = {}
    for at in sorted({d for days in sources.values() for d in days}):
        said = {n: days[at] for n, days in sources.items() if at in days}
        if all(_near(a, b) for a in said.values() for b in said.values()):
            out[at] = next(iter(said.values()))
        elif at == day and stated is not None and (same := [n for n, v in said.items() if _near(v, stated)]):
            out[at] = said[same[0]]
            assumed.append(f"the references disagree about {at}: {_each(said)}; the alert states {num(stated)}, so {same[0]} is taken")
        else:
            missing.append(f"one reference total for {at}: {_each(said)}. They disagree, so neither was used; ask finance which one holds")
    return out


def report_days(snapshot: Path, tables: list[str], day: str) -> list[Days]:
    """What the report's tables show, one {day: value} for each column of numbers. Only tables with one row a day."""
    out: list[Days] = []
    if not snapshot.exists():
        return out
    with connect(str(snapshot), read_only=True) as con:
        for table in tables:
            columns = [(r[0], r[1]) for r in con.execute("SELECT column_name, data_type FROM duckdb_columns() WHERE table_name = ?", [table]).fetchall()]
            numbers = [n for n, kind in columns if is_number(kind)]
            for at in (n for n, _ in columns if n not in numbers) if numbers else ():
                rows = con.execute(f"SELECT {day_of(at)}, {', '.join(f'CAST({quoted(n)} AS DOUBLE)' for n in numbers)} FROM {quoted(table)} LIMIT 5000").fetchall()
                if any(r[0] == day for r in rows) and len({r[0] for r in rows}) == len(rows):
                    out += [{r[0]: r[i] for r in rows if r[i] is not None} for i in range(1, len(numbers) + 1)]
                    break
    return out


def _follows(days: Days, shown: Days, day: str) -> bool:
    both = [d for d in days if d < day and d in shown]
    return len(both) >= FEW_DAYS and sum(_near(days[d], shown[d]) for d in both) >= FOLLOWS * len(both)


def _clash(days: Days, others: list[Days]) -> bool:
    return any(not _near(v, other[d]) for other in others for d, v in days.items() if d in other)


def _near(a: float, b: float) -> bool:
    return abs(a - b) <= max(SAME * max(abs(a), abs(b)), 0.01)


def _each(said: Days) -> str:
    return listed(f"{name} says {num(v)}" for name, v in said.items())

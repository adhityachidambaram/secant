"""Exact mends for a table whose day holds rows unlike any seen before: extra copies, values that never occurred, a slipped unit.

Each oddity can be a fault or a legitimate novelty, so each gets its own undo and the ledger decides. New values have three:
the rows should not exist, they should have looked like the usual rows, or their numbers are in another unit. A slipped unit can also sit
in one kind of row that was always there."""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import exp, log
from typing import NamedTuple

from .bundle import Bundle, day_of, is_number, is_whole, quoted
from .case import Effect
from .say import listed

NEW_VALUES = 3
DUPLICATES = 0.02
UNITS = {100.0: "cents for whole units", 1000.0: "thousandths for whole units", 2.20462: "pounds for kilograms", 3.28084: "feet for metres",
         1.609344: "kilometres for miles", 60.0: "a sixtieth of the usual unit"}
UNIT_FIT, LOOSEST_FIT = 0.12, 0.4
MOST_GROUPS, ENOUGH_ROWS = 12, 8
OTHER_ROWS = 0.1
NOT_CHANCE = 4


class _Shift(NamedTuple):
    """How a column's values moved: today's average over the usual one as a logarithm, what chance alone does to it (one standard error),
    and how close to a unit factor it has to come. The fewer rows, the looser the match."""

    size: float
    noise: float

    @property
    def fits(self) -> float:
        return min(max(UNIT_FIT, 3 * self.noise), LOOSEST_FIT)

    @property
    def real(self) -> bool:
        return abs(self.size) > max(UNIT_FIT, NOT_CHANCE * self.noise)

    def alike(self, now: list[float] | None, usual: list[float] | None) -> bool:
        """A slipped unit moves every row by the same factor, so the quartiles move as the average does. When only some rows moved, the average
        can land on a unit factor by accident."""
        slack = max(min(max(UNIT_FIT, 4.5 * self.noise), 1.5 * LOOSEST_FIT), abs(self.size) / 2)
        return all(a > 0 and abs(log(a / b) - self.size) <= slack for a, b in zip(now or [], usual or []) if b > 0)


@dataclass(frozen=True)
class _Oddity:
    rows: str   # SQL condition that picks the odd rows of the day
    words: str
    mark: str = ""


def unusual_rows(b: Bundle, table: str, day: str) -> list[Effect]:
    history, day_col = b.metrics.get(table) or {}, b.day_column(table, day)
    today, past = history.get(day, {}), [v for d, v in history.items() if d < day]
    if not today or not past or not day_col:
        return []
    odd = _new_values(b, table, day, day_col)
    usual = max((h["dup_share"] for h in past if h.get("dup_share") is not None), default=None)
    if (today.get("dup_share") or 0) - (usual or 0) > (0 if usual == 0 else DUPLICATES):
        odd.append(_Oddity("copy_no > 1", "duplicate rows removed"))
    named = any(o.mark for o in odd)
    found = []
    for chosen in [[o] for o in odd] + ([odd] if len(odd) > 1 else []):
        effect = Effect(f"with {'; '.join(o.words for o in chosen)}", ((_view(b, table, day, day_col, chosen),),),
                        direct=not named or any(o.mark for o in chosen), mark="; ".join(sorted(o.mark for o in chosen if o.mark)))
        found.append(effect)
        if effect.mark:
            found += _usual_rows_instead(b, table, day, day_col, chosen, effect)
    return found + _unit_slips(b, table, day, day_col, next((o for o in odd if o.mark), None))


def _new_values(b: Bundle, table: str, day: str, day_col: str) -> list[_Oddity]:
    found, name = [], quoted(table)
    with b.con() as c:
        for column, kind in b.columns(table):
            if kind != "VARCHAR" or column == day_col:
                continue
            q = quoted(column)
            old = {r[0] for r in c.execute(f"SELECT DISTINCT {q} FROM {name} WHERE {day_of(day_col)} <> ?", [day]).fetchall()}
            new = [r[0] for r in c.execute(f"SELECT DISTINCT {q} FROM {name} WHERE {day_of(day_col)} = ?", [day]).fetchall() if r[0] not in old]
            if old and new and len(new) <= NEW_VALUES:
                values = ", ".join("'" + v.replace("'", "''") + "'" for v in new if v is not None) or "NULL"
                rows = f"{q} IN ({values})" if None not in new else f"({q} IS NULL OR {q} IN ({values}))"
                found.append(_Oddity(f"coalesce({rows}, false)", f"rows with never-seen {column} values ({', '.join('empty' if v is None else str(v) for v in new)}) removed", str(sorted(map(str, new)))))
    return found


def _numbered(b: Bundle, table: str, day: str, day_col: str) -> str:
    """The table with each row's copy number: the second row with the same key on the same day is a copy."""
    key = ", ".join(map(quoted, b.key_columns(table, day)))
    return f"(SELECT *, row_number() OVER (PARTITION BY {key}, {day_of(day_col)} ORDER BY {key}) AS copy_no FROM snap.main.{quoted(table)})"


def _view(b: Bundle, table: str, day: str, day_col: str, chosen: list[_Oddity]) -> dict:
    drop = " OR ".join(f"({o.rows})" for o in chosen)
    return dict(kind="view", table=table, at="", view=f"SELECT * EXCLUDE (copy_no) FROM {_numbered(b, table, day, day_col)} "
                                                      f"WHERE NOT ({day_of(day_col)} = '{day}' AND ({drop}))")


def _usual_rows_instead(b: Bundle, table: str, day: str, day_col: str, chosen: list[_Oddity], removed: Effect) -> list[Effect]:
    """As many usual rows in place of the new ones. The usual rows vary, so this carries a sampling error."""
    new, copies = " OR ".join(o.rows for o in chosen if o.mark), any(not o.mark for o in chosen)
    numbers = [n for n, kind in b.columns(table) if is_number(kind)]
    spreads = "".join(f", STDDEV_SAMP({quoted(n)}) FILTER (WHERE NOT ({new})) / NULLIF(ABS(AVG({quoted(n)}) FILTER (WHERE NOT ({new}))), 0)" for n in numbers)
    with b.con() as c:
        odd, rows, *spread = c.execute(f"SELECT COUNT(*) FILTER (WHERE {new}), COUNT(*){spreads} FROM {_numbered(b, table, day, day_col)} "
                                       f"WHERE {day_of(day_col)} = ?{' AND copy_no = 1' if copies else ''}", [day]).fetchone()
    varies = max((x for x in spread if x is not None), default=None)
    if varies is None or not 0 < odd < rows:
        return []
    share = odd / rows
    return [replace(removed, how=f"{removed.how} and usual rows standing in for them", scale=1 / (1 - share), noise=share * varies * (1 / odd + 1 / (rows - odd)) ** 0.5)]


def _unit_slips(b: Bundle, table: str, day: str, day_col: str, new: _Oddity | None) -> list[Effect]:
    """Numbers whose usual size is off by a known unit factor: in the new rows, in the whole day, or in one kind of row while the rest looks
    as always. Which factor is right is not decided here but by the ledger."""
    today, before = f"{day_of(day_col)} = '{day}'", f"{day_of(day_col)} < '{day}'"
    key = b.key_columns(table, day)
    numbers = [n for n, kind in b.columns(table) if is_number(kind) and [n] != key]
    if not numbers:
        return []
    if new:
        return _slips(b, table, numbers, f"{today} AND {new.rows}", before, " of the new rows", new.mark)
    found = _slips(b, table, numbers, today, before)
    for column in _few_kinds(b, table, day_col, today):
        kinds, q = _sizes(b, table, numbers, today, before, column), quoted(column)
        odd = sorted(k for k, off in kinds.items() if any(shift.real for shift in off.values()))
        if 0 < len(odd) < len(kinds):
            rows = f"{q} IN ({', '.join(_literal(k) for k in odd)})"
            found += _slips(b, table, numbers, f"{today} AND {rows}", f"{before} AND {rows}", f" where {column} is {listed(map(str, odd))}")
    return found


def _literal(value: str | int) -> str:
    return str(value) if isinstance(value, int) else "'" + value.replace("'", "''") + "'"


def _few_kinds(b: Bundle, table: str, day_col: str, today: str) -> list[str]:
    """Columns that sort the day's rows into a few kinds, such as a lane, a country or the number of a partner."""
    names = [n for n, kind in b.columns(table) if (kind == "VARCHAR" or is_whole(kind)) and n != day_col]
    if not names:
        return []
    with b.con() as c:
        kinds = c.execute(f"SELECT {', '.join(f'COUNT(DISTINCT {quoted(n)})' for n in names)} FROM {quoted(table)} WHERE {today}").fetchone()
    return [n for n, k in zip(names, kinds) if 2 <= k <= MOST_GROUPS]


def _sizes(b: Bundle, table: str, numbers: list[str], hit: str, before: str, by: str | None = None) -> dict[str | int, dict[str, _Shift]]:
    """Per kind of row, the number columns whose values all moved alike. When many values went missing the average is over other rows than
    before, and says nothing about units."""
    quartiles = "QUANTILE_CONT({0}, [0.25, 0.5, 0.75]) FILTER (WHERE {1})"
    parts = ", ".join(f"AVG({quoted(n)}) FILTER (WHERE {hit}) / NULLIF(AVG({quoted(n)}) FILTER (WHERE {before}), 0), "
                      f"STDDEV_SAMP({quoted(n)}) FILTER (WHERE {before}) / NULLIF(AVG({quoted(n)}) FILTER (WHERE {before}), 0), "
                      f"AVG(({quoted(n)} IS NULL)::INT) FILTER (WHERE {hit}) - AVG(({quoted(n)} IS NULL)::INT) FILTER (WHERE {before}), "
                      f"{quartiles.format(quoted(n), hit)}, {quartiles.format(quoted(n), before)}" for n in numbers)
    kind = quoted(by) if by else "''"
    with b.con() as c:
        read = c.execute(f"SELECT {kind}, COUNT(*) FILTER (WHERE {hit}) AS seen, {parts} FROM {quoted(table)} WHERE {kind} IS NOT NULL "
                         f"GROUP BY 1 HAVING COUNT(*) FILTER (WHERE {hit}) >= {ENOUGH_ROWS if by else 1}").fetchall()
    return {k: {n: shift for n, ratio, varies, emptier, now, usual in zip(numbers, *(each[i::5] for i in range(5)))
                if ratio and ratio > 0 and abs(emptier or 0) < OTHER_ROWS and (shift := _Shift(log(ratio), abs(varies or 0) / rows ** 0.5)).alike(now, usual)}
            for k, rows, *each in read}


def _slips(b: Bundle, table: str, numbers: list[str], hit: str, before: str, whose: str = "", mark: str = "") -> list[Effect]:
    off, found = next(iter(_sizes(b, table, numbers, hit, before).values()), {}), []
    for factor, words in UNITS.items():
        for by, says in ((factor, f"divided by {factor:g} ({words})"), (1 / factor, f"multiplied by {factor:g}")):
            if not any(abs(shift.size - log(by)) <= shift.fits for shift in off.values()):
                continue
            slipped = [n for n, shift in off.items() if abs(shift.size - log(by)) < abs(shift.size)]
            apart = min(3 * abs(shift.size - log(by)) / shift.fits for shift in off.values())
            fixed = ", ".join(f"CASE WHEN {hit} THEN {quoted(n)} / {by!r} ELSE {quoted(n)} END AS {quoted(n)}" for n in slipped)
            found.append(Effect(f"with {listed(slipped)}{whose} {says}", ((dict(kind="view", table=table, at="", view=f"SELECT * REPLACE ({fixed}) FROM snap.main.{quoted(table)}"),),),
                                mark=mark, weight=max(exp(-0.5 * apart ** 2), 1e-6)))
    return found

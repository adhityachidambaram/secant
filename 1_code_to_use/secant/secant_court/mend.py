"""The deciding measurement, for causes with no undo: what would the number be if a damaged table had looked normal?

A failed load, an outage or an unrecorded change cannot be reverted on a copy, but the damage it left can be mended:
1. rows unlike any seen before are taken out, replaced or corrected (oddrows.py);
2. rows of earlier healthy days stand in for the day's rows, a draw from normal operation (Budhathoki et al., 2022);
3. a table overwritten in place has no earlier rows, so the correction comes from how earlier days rebuild today (drift.py).
The last two are estimates. Their error is measured on healthy days first, and counts against them."""
from __future__ import annotations

from dataclasses import replace
from datetime import date

from .bundle import Bundle, day_of, quoted
from .case import Case, Effect
from .drift import drift
from .oddrows import unusual_rows
from .replay import final_job, no_proof, without
from .say import days as spell

DONORS = 4
TRIALS = 5


def damaged_tables(case: Case) -> list[str]:
    """Tables on the path where the fault enters the data: written by a failed job, or abnormal while everything they are built from is normal."""
    b, found, failed = case.b, [], {r["job"] for r in case.bad_runs}
    for job in sorted(case.path):
        if any(case.abnormal(t) for t in b.jobs[job]["inputs"]):
            continue
        found += [t for t in b.jobs[job]["outputs"] if t not in case.report_inputs and t in b.tables() and (case.abnormal(t) or job in failed)]
    return found


def entry_tables(case: Case) -> list[str]:
    """Every table that enters the pipeline from outside. Looked at when nothing that is visibly damaged explains the gap."""
    b = case.b
    return [t for job in sorted(case.path) if not b.jobs[job]["inputs"] for t in b.jobs[job]["outputs"] if t in b.tables() and t not in case.report_inputs]


def mend_tables(case: Case, tables: list[str]) -> None:
    b, last = case.b, final_job(case.b)
    if last is None or case.unreproducible or case.rebuilds_right or no_proof(b, last, b.sql[last]):
        return
    first: dict[str, str] = {}
    for table in dict.fromkeys([*(t for s, t in case.undo_of.items() if s != t), *tables]):
        if table in case.mended:
            continue
        case.mended.add(table)
        odd = unusual_rows(b, table, case.day)
        if odd and odd[0].mark in first:
            _same_event(case, first[odd[0].mark], table, odd[0])
            continue
        ways = [*odd, *filter(None, [borrowed_rows(case, table)])]
        if ways:
            case.options.setdefault(table, []).extend(ways)
        if odd and odd[0].mark:
            first[odd[0].mark] = table
    if "drift" not in b.memo:
        b.memo["drift"] = drift(case)
        if b.memo["drift"]:
            table, effect = b.memo["drift"]
            case.options.setdefault(table, []).append(effect)


def _same_event(case: Case, table: str, other: str, odd: Effect) -> None:
    """The same never-seen value turned up in two tables on the same day: one event, taken out of both."""
    case.same_damage[other] = table
    case.options[table] = [replace(e, drafts=((*e.drafts[0], *odd.drafts[0]),)) if e.mark == odd.mark and e.scale == 1.0 else e for e in case.options[table]]


def _healthy_days(case: Case, table: str) -> list[str]:
    return sorted(d for d, m in (case.b.metrics.get(table) or {}).items() if d < case.day and m.get("rows", 1))


def borrowed_rows(case: Case, table: str) -> Effect | None:
    """The same weekday of earlier weeks when the export goes back that far, or else the last few days."""
    b, days = case.b, _healthy_days(case, table)

    def donors(day: str) -> list[str]:
        earlier = [d for d in days if d < day]
        alike = [d for d in earlier if (date.fromisoformat(day) - date.fromisoformat(d)).days % 7 == 0]
        return (alike if len(alike) >= 2 else earlier)[-DONORS:]

    def rebuilt(day: str) -> tuple[float | None, int]:
        values = [without(b, [undo], day)[0] for d in donors(day) if (undo := _rows_of(b, table, day, d))]
        return (sum(values) / len(values) if values and None not in values else None), len(values)
    drafts = tuple((undo,) for d in donors(case.day) if (undo := _rows_of(b, table, case.day, d)))
    errors: list[float] = []
    for day in reversed(days):
        real, (guess, used) = without(b, [], day)[0], rebuilt(day)
        if real and guess is not None and drafts:
            errors.append((guess / real - 1) * ((1 + 1 / len(drafts)) / (1 + 1 / used)) ** 0.5)  # fewer donors err more
        if len(errors) == TRIALS:
            break
    if not errors:
        return None
    return Effect(f"with {table} as on {spell(donors(case.day))}", drafts, _rms(errors), len(errors), direct=False)


def _rms(errors: list[float]) -> float:
    return (sum(e * e for e in errors) / len(errors)) ** 0.5


def _rows_of(b: Bundle, table: str, day: str, donor: str) -> dict | None:
    column = b.day_column(table, donor)
    if column is None:
        return None
    kind = next(k for n, k in b.columns(table) if n == column)
    at, source = quoted(column), f"snap.main.{quoted(table)}"
    return dict(kind="view", table=table, at="", view=f"SELECT * REPLACE (CAST('{day}' || SUBSTR(CAST({at} AS VARCHAR), 11) AS {kind}) AS {at}) FROM {source} WHERE {day_of(column)} = '{donor}' "
                                                      f"UNION ALL SELECT * FROM {source} WHERE {day_of(column)} <> '{day}' OR {at} IS NULL")

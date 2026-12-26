"""Measure every table by day and copy the rows a replay needs. The warehouse is attached READ_ONLY; only the copy is written.

The copy holds as little as possible: tables on the lineage, recent days, and no text column that no query uses, so that names, addresses
and notes stay where they are."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import duckdb

from secant_court.bundle import day_of, is_number, quoted
from secant_court.db import connect

from .project import ProjectError

FEW_VALUES = 20
MOST_ROWS = 5_000_000
WHOLE = 100_000  # rows. A table up to this size is copied with all its rows, because a list of customers may carry old dates and still be needed today
LEAST_DAYS = 3
MEASURED_DAYS = 120
_ISO_DAY = "^[0-9]{4}-[0-9]{2}-[0-9]{2}"


@dataclass
class Copied:
    metrics: dict[str, dict] = field(default_factory=dict)
    rows: dict[str, int] = field(default_factory=dict)
    left_out: dict[str, list[str]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def copy(warehouse: Path, out: Path, tables: list[str], day: str, history_days: int, used_columns: set[str] | None, first: dict[str, str]) -> Copied:
    """used_columns: names any query uses, or None when a query takes all. first: {table: the column to put right after the day}."""
    done = Copied()
    with connect(config={"threads": 2, "memory_limit": "1GB"}) as con:
        try:
            con.execute(f"ATTACH '{_path(warehouse)}' AS src (READ_ONLY)")
        except duckdb.Error as exc:
            raise ProjectError(f"the warehouse could not be opened read-only: {str(exc).splitlines()[0][:160]}") from exc
        con.execute(f"ATTACH '{_path(out)}' AS dst")
        con.execute("SET enable_external_access = false")
        known = {name.lower(): name for (name,) in con.execute("SELECT table_name FROM duckdb_tables() WHERE database_name = 'src' AND schema_name = 'main'").fetchall()}
        views = {name.lower() for (name,) in con.execute("SELECT view_name FROM duckdb_views() WHERE database_name = 'src' AND NOT internal").fetchall()}
        found = []
        for table in tables:
            stored = known.get(table.lower())
            if stored is None:
                if table.lower() not in views:
                    done.problems.append(f"table {table} is used by a query but is not in the warehouse")
                continue
            source = f"src.main.{quoted(stored)}"
            columns = [(r[0], r[1]) for r in con.execute(f"DESCRIBE {source}").fetchall()]
            at = _day_column(con, source, columns)
            if at:
                done.metrics[table] = _measure(con, source, columns, at, day)
            found.append((table, source, columns, at))
        days = _days_that_fit(done.metrics, day, history_days)
        if days < history_days:
            done.problems.append(f"only {days} days before {day} were copied instead of {history_days}, because a table is very large")
        since = str(date.fromisoformat(day) - timedelta(days=days))
        for table, source, columns, at in found:
            keep = [n for n, kind in columns if n == at or used_columns is None or n.lower() in used_columns or kind != "VARCHAR"]
            if dropped := [n for n, _ in columns if n not in keep]:
                done.left_out[table] = dropped
            lead = [n for n in (at, first.get(table)) if n in keep]
            small = con.execute(f"SELECT COUNT(*) FROM {source}").fetchone()[0] <= min(WHOLE, MOST_ROWS)
            where = f" WHERE {day_of(at)} >= '{since}' OR {quoted(at)} IS NULL" if at and not small else ""
            rows = con.execute(f"SELECT COUNT(*) FROM {source}{where}").fetchone()[0]
            if rows > MOST_ROWS:
                done.problems.append(f"table {table} was not copied: {rows} rows in {days} days")
                continue
            names = ", ".join(map(quoted, [*lead, *(n for n in keep if n not in lead)] if first.get(table) else keep))
            con.execute(f"CREATE TABLE dst.main.{quoted(table)} AS SELECT {names} FROM {source}{where}")
            done.rows[table] = rows
        con.execute("DETACH dst")
    return done


def _days_that_fit(metrics: dict[str, dict], day: str, wanted: int) -> int:
    """How many earlier days can be copied with every table under MOST_ROWS. All tables give up the same days, so that the copy stays one whole."""
    for days in range(wanted, LEAST_DAYS - 1, -1):
        since = str(date.fromisoformat(day) - timedelta(days=days))
        if all(sum(m["rows"] for d, m in table.items() if since <= d <= day) <= MOST_ROWS for table in metrics.values()):
            return days
    return wanted


def _path(path: Path) -> str:
    return str(path).replace("'", "''")


def _day_column(con: duckdb.DuckDBPyConnection, source: str, columns: list[tuple[str, str]]) -> str | None:
    """The first column that is a date, a timestamp, or text that always starts with an ISO day."""
    for name, kind in columns:
        if kind == "DATE" or kind.startswith("TIMESTAMP"):
            return name
        if kind == "VARCHAR":
            seen, dated = con.execute(f"SELECT COUNT(x), COUNT(*) FILTER (WHERE regexp_matches(x, '{_ISO_DAY}')) FROM (SELECT {quoted(name)} AS x FROM {source} LIMIT 1000)").fetchone()
            if seen and seen == dated:
                return name
    return None


def _measure(con: duckdb.DuckDBPyConnection, source: str, columns: list[tuple[str, str]], at: str, day: str) -> dict[str, dict]:
    others = [(n, k) for n, k in columns if n != at]
    sizes = con.execute("SELECT COUNT(*)" + "".join(f", COUNT(DISTINCT {quoted(n)})" for n, _ in others) + f" FROM {source}").fetchone()
    distinct = dict(zip((n for n, _ in others), sizes[1:]))
    numbers = [(n, k) for n, k in others if is_number(k) and not ("INT" in k and distinct[n] > 0.95 * sizes[0])]
    amount = next((n for n, k in numbers if "INT" not in k), next((n for n, _ in numbers), None))
    groups = [n for n, k in others if k == "VARCHAR" and 0 < distinct[n] <= FEW_VALUES]
    parts = ["COUNT(*)", f"COUNT(DISTINCT hash({', '.join(quoted(n) for n, _ in columns)}))", f"AVG({quoted(amount)})" if amount else "NULL"]
    parts += [f"list(DISTINCT {quoted(n)}) FILTER (WHERE {quoted(n)} IS NOT NULL)" for n in groups]
    oldest = str(date.fromisoformat(day) - timedelta(days=MEASURED_DAYS))
    found = {}
    for d, rows, unique, mean, *lists in con.execute(f"SELECT {day_of(at)}, {', '.join(parts)} FROM {source} WHERE {day_of(at)} BETWEEN '{oldest}' AND '{day}' GROUP BY 1 ORDER BY 1").fetchall():
        found[d] = dict(rows=rows, dup_share=round(1 - unique / rows, 4), cats=sorted({v for values in lists for v in values or []}))
        if mean is not None:
            found[d]["mean"] = round(float(mean), 6)
    if found and day not in found:
        found[day] = dict(rows=0)
    return found

"""Rows that came with an incident, turned into the read-only copy on which a replay runs."""
from __future__ import annotations

import csv
import tempfile
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import duckdb

from secant_court.bundle import day_of, is_number, quoted
from secant_court.db import connect

from .. import warehouse
from .sources import Found

HISTORY_DAYS = 60
_SAME_NUMBER = 0.005


def copy_rows(found: Found, name_of: Callable[[str], str], out: Path, day: str) -> tuple[dict[str, dict], list[str]]:
    """({table: {day: measurements}}, problems). CSV, Parquet and DuckDB files are read; nothing is written back to them."""
    problems: list[str] = []
    with tempfile.TemporaryDirectory(prefix="secant_rows_", ignore_cleanup_errors=True) as tmp:
        source = Path(tmp) / "source.duckdb"
        with connect(str(source)) as con:
            for number, (name, rows) in enumerate(found.tables.items()):
                file = Path(tmp) / f"{number}.csv"
                with file.open("w", encoding="utf-8", newline="") as f:
                    head = [k for k in rows[0] if k]
                    writer = csv.DictWriter(f, head, extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(rows)
                _load(con, name_of(name), "read_csv_auto", file, problems)
            for file in found.databases:
                if file.suffix.lower() == ".parquet":
                    _load(con, name_of(file.stem), "read_parquet", file, problems)
                else:
                    _take_over(con, file, name_of, problems)
            tables = [r[0] for r in con.execute("SELECT table_name FROM duckdb_tables() WHERE database_name = current_database()").fetchall()]
        if not tables:
            return {}, problems
        copied = warehouse.copy(source, out, tables, day, HISTORY_DAYS, None, {})
    return copied.metrics, [*problems, *copied.problems]


def _listed(con: duckdb.DuckDBPyConnection, database: str) -> list[tuple[str, str, str]]:
    """(schema, table, name in the copy). The schema is part of the name only when two schemas hold a table of the same name."""
    found = con.execute("SELECT schema_name, table_name FROM duckdb_tables() WHERE database_name = ? ORDER BY ALL", [database]).fetchall()
    often = Counter(table.lower() for _, table in found)
    return [(schema, table, table if often[table.lower()] == 1 else f"{schema}.{table}") for schema, table in found]


def tables_in(files: list[Path]) -> list[str]:
    """The names of the tables in these database files."""
    names = []
    for file in files:
        if file.suffix.lower() == ".parquet":
            names.append(file.stem)
            continue
        try:
            with duckdb.connect(str(file), read_only=True) as con:
                names += [name for *_, name in _listed(con, con.execute("SELECT current_database()").fetchone()[0])]
        except duckdb.Error:
            continue  # copy_rows says why it cannot be opened
    return names


def column_with(snapshot: Path, tables: list[str], day: str, total: float) -> str | None:
    """The column that adds up to the number in the alert on this day, which is the number the alert is about."""
    with connect(str(snapshot), read_only=True) as con:
        for table in tables:
            columns = [(r[0], r[1]) for r in con.execute("SELECT column_name, data_type FROM duckdb_columns() WHERE table_name = ?", [table]).fetchall()]
            numbers = [n for n, kind in columns if is_number(kind)]
            for at in (n for n, kind in columns if kind.startswith(("DATE", "TIMESTAMP")) or kind == "VARCHAR") if numbers else ():
                sums = con.execute(f"SELECT {', '.join(f'CAST(SUM({quoted(n)}) AS DOUBLE)' for n in numbers)} FROM {quoted(table)} WHERE {day_of(at)} = ?", [day]).fetchone()
                near = [(abs(s / total - 1), n) for s, n in zip(sums, numbers) if s is not None]
                if near and min(near)[0] < _SAME_NUMBER:
                    return min(near)[1]
    return None


def shown_number(snapshot: Path, table: str, day: str, ledger: dict[str, float]) -> tuple[str, float] | None:
    """(column, value) of the number a report's own table shows for the day, for an alert that doesn't give it: its one number, or the one that the
    ledger followed on earlier days. Two numbers and no ledger to tell them apart: nothing is chosen."""
    if not snapshot.exists():
        return None
    with connect(str(snapshot), read_only=True) as con:
        columns = [(r[0], r[1]) for r in con.execute("SELECT column_name, data_type FROM duckdb_columns() WHERE table_name = ?", [table]).fetchall()]
        numbers = [n for n, kind in columns if is_number(kind)]
        for at in (n for n, kind in columns if n not in numbers) if numbers else ():
            rows = con.execute(f"SELECT {day_of(at)}, {', '.join(f'CAST({quoted(n)} AS DOUBLE)' for n in numbers)} FROM {quoted(table)}").fetchall()
            days = {r[0]: r[1:] for r in rows}
            if day not in days or len(days) != len(rows):  # no day column, or several rows a day: no single number is shown
                continue
            earlier = [d for d in days if d < day and ledger.get(d)]
            follows = [i for i in range(len(numbers)) if len(earlier) >= 3 and sum(days[d][i] is not None and abs(days[d][i] / ledger[d] - 1) < _SAME_NUMBER for d in earlier) > 0.8 * len(earlier)]
            chosen = follows if len(follows) == 1 else [0] if len(numbers) == 1 else []
            return (numbers[chosen[0]], days[day][chosen[0]]) if chosen and days[day][chosen[0]] is not None else None
    return None


def _load(con: duckdb.DuckDBPyConnection, table: str, reader: str, file: Path, problems: list[str]) -> None:
    try:
        con.execute(f"CREATE OR REPLACE TABLE {quoted(table)} AS SELECT * FROM {reader}(?)", [str(file)])
    except duckdb.Error as exc:
        problems.append(f"the rows of {table} could not be read: {str(exc).splitlines()[0][:120]}")


def _take_over(con: duckdb.DuckDBPyConnection, file: Path, name_of: Callable[[str], str], problems: list[str]) -> None:
    try:
        con.execute(f"ATTACH '{str(file).replace(chr(39), chr(39) * 2)}' AS given (READ_ONLY)")
        for schema, table, name in _listed(con, "given"):
            con.execute(f"CREATE OR REPLACE TABLE {quoted(name_of(name))} AS SELECT * FROM given.{quoted(schema)}.{quoted(table)}")
        con.execute("DETACH given")
    except duckdb.Error as exc:
        problems.append(f"{file.name} could not be opened: {str(exc).splitlines()[0][:120]}")

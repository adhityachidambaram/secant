"""One way to open DuckDB. Times are kept in UTC. The setting for that needs DuckDB's time-zone extension (icu), which DuckDB fetches from the
internet the first time; on a computer without internet it can't, and a connection that asks for the setting fails. Without the extension
DuckDB knows no other zone than UTC, so the same answer comes out without the setting."""
from __future__ import annotations

import duckdb


def connect(database: str = ":memory:", read_only: bool = False, config: dict | None = None) -> duckdb.DuckDBPyConnection:
    config = {"TimeZone": "UTC", **(config or {})}
    try:
        return duckdb.connect(database, read_only=read_only, config=config)
    except duckdb.InvalidInputException as why:
        if "icu" not in str(why):
            raise
        return duckdb.connect(database, read_only=read_only, config={k: v for k, v in config.items() if k != "TimeZone"})


def zone(con: duckdb.DuckDBPyConnection) -> str:
    """The zone the connection reads times in. Without the extension DuckDB converts nothing, whatever the computer's own zone is called."""
    try:
        if not con.execute("SELECT coalesce(max(loaded::INT), 0) FROM duckdb_extensions() WHERE extension_name = 'icu'").fetchone()[0]:
            return "UTC"
        found = con.execute("SELECT current_setting('TimeZone')").fetchone()[0]
        return "UTC" if found in ("UTC", "Etc/UTC", "GMT", "Etc/GMT") else found
    except duckdb.Error:
        return "UTC"

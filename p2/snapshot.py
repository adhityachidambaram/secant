from __future__ import annotations

import hashlib
from pathlib import Path

import duckdb


def hash_snapshot_file(path: str | Path) -> str:
    p = Path(path)
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def open_readonly_snapshot(path: str | Path) -> tuple[duckdb.DuckDBPyConnection, str]:
    """Open a frozen DuckDB snapshot in locked read-only mode and return (conn, sha256)."""
    snap_hash = hash_snapshot_file(path)
    conn = duckdb.connect(str(path), read_only=True)
    conn.execute("SET enable_external_access=false;")
    conn.execute("SET lock_configuration=true;")
    return conn, snap_hash

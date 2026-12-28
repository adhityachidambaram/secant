"""One SQLite file. Its shape comes only from migrations/, applied in order, each once."""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

MIGRATIONS = Path(__file__).with_name("migrations")


def now(plus: timedelta = timedelta()) -> str:
    return (datetime.now(timezone.utc) + plus).isoformat(timespec="milliseconds")


class Database:
    def __init__(self, file: Path) -> None:
        self.file = file
        file.parent.mkdir(parents=True, exist_ok=True)
        self._migrate()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.file, timeout=15, isolation_level=None)
        con.row_factory = sqlite3.Row
        for setting in ("foreign_keys = ON", "journal_mode = WAL", "synchronous = NORMAL", "trusted_schema = OFF"):
            con.execute(f"PRAGMA {setting}")
        return con

    @contextmanager
    def read(self) -> Iterator[sqlite3.Connection]:
        con = self._connect()
        try:
            con.execute("PRAGMA query_only = ON")
            yield con
        finally:
            con.close()

    @contextmanager
    def write(self) -> Iterator[sqlite3.Connection]:
        """All or nothing: an error inside the block leaves the database as it was."""
        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            yield con
            con.execute("COMMIT")
        except BaseException:
            if con.in_transaction:
                con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    @property
    def version(self) -> int:
        with self.read() as con:
            return con.execute("PRAGMA user_version").fetchone()[0]

    def _migrate(self) -> None:
        steps = {int(f.name[:3]): f for f in sorted(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"))}
        with self.read() as con:
            at = con.execute("PRAGMA user_version").fetchone()[0]
        if at > max(steps):
            raise RuntimeError(f"{self.file} was made by a newer version of this program")
        wanted = sorted(n for n in steps if n > at)
        if at and wanted:
            self._copy(wanted[0])
        for number in wanted:
            con = self._connect()
            try:
                con.executescript(f"BEGIN IMMEDIATE;\n{steps[number].read_text(encoding='utf-8')}\nPRAGMA user_version = {number};\nCOMMIT;")
            finally:
                con.close()

    def _copy(self, step: int) -> Path:
        """A database that is in use is copied before its shape changes, and the copy is read back. Without a good copy nothing is changed."""
        file = self.file.with_name(f"{self.file.stem}-before-{step:03}.db")
        part = file.with_suffix(".part")
        part.unlink(missing_ok=True)
        source, target = self._connect(), sqlite3.connect(part)
        try:
            source.backup(target)
            tables = [r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND sql NOT LIKE 'CREATE VIRTUAL%' ORDER BY name")]
            same = all(source.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] == target.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables)
            if not same or target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError(f"{self.file} could not be copied before the update, so it was left as it is")
        finally:
            target.close()
            source.close()
        part.replace(file)
        return file

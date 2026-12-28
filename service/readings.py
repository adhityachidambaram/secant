"""What the servers' collectors send: numbers with a time, in a file of their own, so heavy traffic never slows down an approval.

Every reading is kept for a week, and one line per hour for ninety days. Nothing here is ever made up: a gap stays a gap."""
from __future__ import annotations

import sqlite3
import statistics
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

RAW_SECONDS, HOURLY_SECONDS, HOUR = 7 * 86400, 90 * 86400, 3600
MOST_MEASURES = 40  # of one server


@dataclass(frozen=True)
class Measure:
    words: str
    unit: str
    matters: float  # a smaller change than this is nothing to call anybody for
    limit: float | None = None  # above it things break, whatever is usual
    fills: bool = False  # it can fill up, so steady growth has an end


MEASURES = {
    "cpu": Measure("Processor in use", "%", 20, 95), "mem": Measure("Memory in use", "%", 10, 95, fills=True), "swap": Measure("Swap in use", "%", 15, 90, fills=True),
    "disk": Measure("Fullest disk", "%", 5, 95, fills=True), "load": Measure("Load per processor", "", 1), "procs": Measure("Processes", "", 60),
    "disk-read": Measure("Read from disk", "B/s", 5e6), "disk-write": Measure("Written to disk", "B/s", 5e6), "net-in": Measure("Received", "B/s", 2e6), "net-out": Measure("Sent", "B/s", 2e6),
    "net-errors": Measure("Lost or broken packets", "/s", 5), "latency": Measure("Time to connect", "ms", 25), "latency-errors": Measure("Failed connections", "%", 20)}


def about(name: str) -> Measure:
    """A measure Secant doesn't know is watched all the same, by its own usual range and nothing else."""
    return MEASURES.get(name) or Measure(name.replace("-", " ").capitalize(), "", 0)


class Readings:
    def __init__(self, file: Path) -> None:
        self.file = file
        file.parent.mkdir(parents=True, exist_ok=True)
        with self.open() as con:
            con.execute("PRAGMA journal_mode = WAL")
            con.executescript("""
                CREATE TABLE IF NOT EXISTS raw (asset INTEGER NOT NULL, measure TEXT NOT NULL, at REAL NOT NULL, value REAL NOT NULL, PRIMARY KEY (asset, measure, at)) STRICT, WITHOUT ROWID;
                CREATE TABLE IF NOT EXISTS hourly (asset INTEGER NOT NULL, measure TEXT NOT NULL, hour INTEGER NOT NULL, n INTEGER NOT NULL, low REAL NOT NULL, mean REAL NOT NULL, high REAL NOT NULL,
                  PRIMARY KEY (asset, measure, hour)) STRICT, WITHOUT ROWID;""")

    @contextmanager
    def open(self) -> Iterator[sqlite3.Connection]:
        con = sqlite3.connect(self.file, timeout=15, isolation_level=None)
        try:
            con.execute("PRAGMA synchronous = NORMAL")
            yield con
        finally:
            con.close()

    def add(self, asset: int, given: Iterable[tuple[str, float, float]]) -> int:
        """(measure, time, value). A reading that arrives twice counts once."""
        rows = [(asset, m, at, v) for m, at, v in given if isfinite(at) and isfinite(v)]
        with self.open() as con:
            con.execute("BEGIN IMMEDIATE")
            known = {r[0] for r in con.execute("SELECT DISTINCT measure FROM raw WHERE asset = ?", [asset])}
            for m in dict.fromkeys(r[1] for r in rows):
                if m not in known and len(known) < MOST_MEASURES:
                    known.add(m)
            rows = [r for r in rows if r[1] in known]
            con.executemany("INSERT OR REPLACE INTO raw VALUES (?, ?, ?, ?)", rows)
            con.execute("COMMIT")
        return len(rows)

    def since(self, asset: int, start: float, end: float) -> dict[str, list[tuple[float, float]]]:
        out: dict[str, list[tuple[float, float]]] = {}
        with self.open() as con:
            for m, at, v in con.execute("SELECT measure, at, value FROM raw WHERE asset = ? AND at BETWEEN ? AND ? ORDER BY measure, at", [asset, start, end]):
                out.setdefault(m, []).append((at, v))
        return out

    def last(self, asset: int) -> float | None:
        with self.open() as con:
            return con.execute("SELECT MAX(at) FROM raw WHERE asset = ?", [asset]).fetchone()[0]

    def latest(self) -> dict[int, dict[str, tuple[float, float]]]:
        """The newest reading of every measure of every server."""
        out: dict[int, dict[str, tuple[float, float]]] = {}
        with self.open() as con:
            for asset, measure in con.execute("SELECT DISTINCT asset, measure FROM raw").fetchall():
                out.setdefault(asset, {})[measure] = con.execute("SELECT at, value FROM raw WHERE asset = ? AND measure = ? ORDER BY at DESC LIMIT 1", [asset, measure]).fetchone()
        return out

    def same_hour(self, asset: int, measure: str, at: float) -> list[tuple[float, float]]:
        """(low, high) around this hour of the day, on each earlier day that has readings then. The hour before and after count too: no morning begins on the minute."""
        hour = int(at // HOUR)
        with self.open() as con:
            return [(low, high) for low, high in con.execute("""SELECT MIN(low), MAX(high) FROM hourly WHERE asset = ? AND measure = ? AND hour < ? - 12 AND (? - hour + 1) % 24 <= 2
                                                                GROUP BY (? - hour + 12) / 24""", [asset, measure, hour, hour, hour])]

    def tidy(self, now: float) -> None:
        """Sum up the hours that are over, and let go of what is old. An hour is summed up again while its readings are still there, because some arrive late."""
        this_hour = int(now // HOUR)
        with self.open() as con:
            con.execute("BEGIN IMMEDIATE")
            held: dict[tuple, list[float]] = {}
            for asset, m, hour, v in con.execute("SELECT asset, measure, CAST(at / 3600 AS INTEGER), value FROM raw WHERE at >= ? AND at < ?", [(this_hour - 3) * HOUR, this_hour * HOUR]):
                held.setdefault((asset, m, hour), []).append(v)
            con.executemany("INSERT OR REPLACE INTO hourly VALUES (?, ?, ?, ?, ?, ?, ?)", [(*key, len(vs), nine_in_ten(vs)[0], statistics.fmean(vs), nine_in_ten(vs)[1]) for key, vs in held.items()])
            con.execute("DELETE FROM raw WHERE at < ?", [now - RAW_SECONDS])
            con.execute("DELETE FROM hourly WHERE hour < ?", [int((now - HOURLY_SECONDS) // HOUR)])
            con.execute("COMMIT")


def nine_in_ten(values: list[float]) -> tuple[float, float]:
    """Between these two lie nine in ten of the readings. One spike of a minute must not make every later one look familiar."""
    ranked, cut = sorted(values), len(values) // 20
    return ranked[cut], ranked[-1 - cut]


def usual(values: list[float], matters: float) -> tuple[float, float]:
    """The middle, and how far from it readings usually stray: neither is moved by a few wild ones."""
    middle = statistics.median(values)
    return middle, max(1.4826 * statistics.median(abs(v - middle) for v in values), abs(middle) * 0.02, matters / 30, 1e-9)


def thinned(points: list[tuple[float, float]], most: int) -> list[tuple[float, float]]:
    """At most so many points. Of each stretch the reading farthest from the stretch's middle stays, so a spike is never averaged away."""
    if len(points) <= most:
        return points
    step, out = -(-len(points) // most), []
    for i in range(0, len(points), step):
        some = points[i:i + step]
        middle = statistics.median(v for _, v in some)
        out.append(max(some, key=lambda p: abs(p[1] - middle)))
    return out

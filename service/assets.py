"""The servers Secant may hear from. A collector on each sends readings with a key of its own; Secant never signs in to a server and can change nothing there."""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
import time
from collections import deque
from collections.abc import Callable

from .database import Database, now
from .readings import Readings, about, thinned, usual
from .review import Refused
from .security import AuditLog, Denied, Person, digest
from .watching import ENOUGH, SILENT_AFTER, iso

OLDEST, AHEAD = 6 * 3600, 120  # a collector keeps what it couldn't send for a while; a clock may be a little off
CALLS_A_MINUTE = 60
POINTS = 240


class Assets:
    def __init__(self, db: Database, readings: Readings, audit: AuditLog, clock: Callable[[], float] = time.time) -> None:
        self.db, self.readings, self.audit, self.clock = db, readings, audit, clock
        self._calls: dict[int, deque[float]] = {}
        self._lock = threading.Lock()

    # the list --------------------------------------------------------------------------------------------------------------------------
    def all(self, only: int | None = None) -> list[dict]:
        with self.db.read() as con:
            rows = con.execute("SELECT id, name, kind, note, added_at, (SELECT COUNT(*) FROM signals s WHERE s.asset_id = a.id AND s.closed_at IS NULL) AS open_signals "
                               "FROM assets a WHERE retired_at IS NULL AND (? IS NULL OR id = ?) ORDER BY name", [only, only]).fetchall()
            uses: dict[int, list[int]] = {}
            for r in con.execute("SELECT l.asset_id, l.uses_id FROM asset_links l JOIN assets a ON a.id = l.uses_id WHERE a.retired_at IS NULL ORDER BY l.uses_id"):
                uses.setdefault(r["asset_id"], []).append(r["uses_id"])
        latest, at = self.readings.latest(), self.clock()
        out = []
        for r in rows:
            mine = latest.get(r["id"], {})
            last = max((t for t, _ in mine.values()), default=None)
            fresh = [dict(measure=m, words=about(m).words, unit=about(m).unit, at=iso(t), value=v) for m, (t, v) in mine.items() if last is not None and t > last - 600]
            out.append(dict(r, uses=uses.get(r["id"], []), state="never" if last is None else "silent" if at - last > SILENT_AFTER else "live", last_at=iso(last) if last is not None else None, latest=fresh))
        return out

    def one(self, asset_id: int) -> dict:
        found = self.all(asset_id)
        if not found:
            raise Refused(404, "no such server")
        return found[0]

    def add(self, name: str, kind: str, note: str, who: Person) -> dict:
        try:
            with self.db.write() as con:
                asset_id = con.execute("INSERT INTO assets (name, kind, note, added_by, added_at) VALUES (?, ?, ?, ?, ?)", [name, kind, note, who.id, now()]).lastrowid
                key = self._new_key(con, asset_id)
                self.audit.add(con, who.name, "server added", name)
        except sqlite3.IntegrityError as exc:
            raise Refused(409, "a server with this name is already here, or was once. Choose another name, so their readings don't mix") from exc
        return dict(asset=self.one(asset_id), key=key)

    def renew(self, asset_id: int, who: Person) -> dict:
        asset = self.one(asset_id)
        with self.db.write() as con:
            key = self._new_key(con, asset_id)
            self.audit.add(con, who.name, "collector key renewed", asset["name"])
        return dict(asset=asset, key=key)

    @staticmethod
    def _new_key(con: sqlite3.Connection, asset_id: int) -> str:
        key = f"sck_{secrets.token_urlsafe(32)}"
        con.execute("UPDATE collector_keys SET revoked_at = ? WHERE asset_id = ? AND revoked_at IS NULL", [now(), asset_id])
        con.execute("INSERT INTO collector_keys (asset_id, key_hash, made_at) VALUES (?, ?, ?)", [asset_id, digest(key), now()])
        return key

    def link(self, asset_id: int, uses: list[int], who: Person) -> dict:
        asset, known = self.one(asset_id), {a["id"] for a in self.all()}
        if asset_id in uses or not set(uses) <= known:
            raise Refused(422, "a server can only need other servers that are watched here")
        with self.db.write() as con:
            con.execute("DELETE FROM asset_links WHERE asset_id = ?", [asset_id])
            con.executemany("INSERT INTO asset_links VALUES (?, ?)", [(asset_id, u) for u in sorted(set(uses))])
            self.audit.add(con, who.name, "server links changed", asset["name"], uses=sorted(set(uses)))
        return self.one(asset_id)

    def retire(self, asset_id: int, who: Person) -> None:
        asset = self.one(asset_id)
        with self.db.write() as con:
            con.execute("UPDATE assets SET retired_at = ? WHERE id = ?", [now(), asset_id])
            con.execute("UPDATE collector_keys SET revoked_at = ? WHERE asset_id = ? AND revoked_at IS NULL", [now(), asset_id])
            con.execute("UPDATE signals SET closed_at = ? WHERE asset_id = ? AND closed_at IS NULL", [now(), asset_id])
            self.audit.add(con, who.name, "server no longer watched", asset["name"])

    # what is known about them ------------------------------------------------------------------------------------------------------------
    def courses(self, asset_id: int, hours: float) -> dict:
        self.one(asset_id)
        until = self.clock()
        since, out = until - hours * 3600, []
        for m, points in self.readings.since(asset_id, since, until).items():
            kind = about(m)
            out.append(dict(measure=m, words=kind.words, unit=kind.unit, limit=kind.limit, usual=usual([v for _, v in points], kind.matters)[0] if len(points) >= ENOUGH else None, points=thinned(points, POINTS)))
        return dict(since=since, until=until, courses=out)

    def signals(self, only_open: bool, limit: int) -> list[dict]:
        with self.db.read() as con:
            rows = con.execute("SELECT s.*, a.name AS asset, r.incident_id FROM signals s JOIN assets a ON a.id = s.asset_id LEFT JOIN runs r ON r.id = s.run_id "
                               "WHERE ? = 0 OR s.closed_at IS NULL ORDER BY s.closed_at IS NOT NULL, s.opened_at DESC LIMIT ?", [int(only_open), limit]).fetchall()
        return [dict(r, words="Readings" if r["method"] == "silence" else about(r["measure"]).words, unit=about(r["measure"]).unit, together=[about(m).words for m in json.loads(r["together"])]) for r in rows]

    # what a collector sends ----------------------------------------------------------------------------------------------------------------
    def collect(self, key: str, given: list[tuple[str, float, float]]) -> dict:
        with self.db.read() as con:
            row = con.execute("SELECT asset_id FROM collector_keys WHERE key_hash = ? AND revoked_at IS NULL", [digest(key)]).fetchone()
        if row is None:
            raise Denied(401, "this collector key is not known, or was replaced")
        asset_id, at = row["asset_id"], self.clock()
        with self._lock:
            calls = self._calls.setdefault(asset_id, deque())
            while calls and calls[0] < at - 60:
                calls.popleft()
            if len(calls) >= CALLS_A_MINUTE:
                raise Denied(429, "this collector calls too often; once every few seconds is enough")
            calls.append(at)
        fits = [r for r in given if at - OLDEST <= r[1] <= at + AHEAD]
        taken = self.readings.add(asset_id, fits)
        why = "their time is more than six hours old or lies ahead; compare the clocks" if len(fits) < len(given) else "a server can have 40 measures at most" if taken < len(given) else None
        return dict(taken=taken, refused=len(given) - taken, why=why)

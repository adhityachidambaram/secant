"""Passwords, sessions, permissions, and the audit log whose every line is sealed with the one before it."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .database import now

COST = (2**15, 8, 3)  # scrypt n, r, p: 32 MB and about a fifth of a second for one guess
SHORTEST_PASSWORD = 10
# an admin adds people and projects and cannot approve: whoever hands out rights does not also use the most powerful one
MAY = {"viewer": {"read"}, "investigator": {"read", "check"}, "approver": {"read", "check", "decide"}, "admin": {"read", "check", "manage"}}


class Denied(Exception):
    """The caller may not do this. status: 401 not signed in, 403 no right to it, 429 too many tries."""

    def __init__(self, status: int, why: str) -> None:
        super().__init__(why)
        self.status, self.why = status, why


def digest(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def _stretch(password: str, salt: bytes, cost: tuple[int, int, int]) -> bytes:
    n, r, p = cost
    return hashlib.scrypt(password.encode(), salt=salt, dklen=32, n=n, r=r, p=p, maxmem=256 * r * (n + p + 2))


def _written(salt: bytes, key: bytes) -> str:
    """The cost is kept with every hash, so it can be raised later without locking anybody out."""
    return "$".join([*map(str, COST), base64.b64encode(salt).decode(), base64.b64encode(key).decode()])


def hash_password(password: str) -> str:
    if len(password) < SHORTEST_PASSWORD:
        raise ValueError(f"a password needs at least {SHORTEST_PASSWORD} characters")
    salt = os.urandom(16)
    return _written(salt, _stretch(password, salt, COST))


def password_fits(password: str, stored: str) -> bool:
    n, r, p, salt, key = stored.split("$")
    return hmac.compare_digest(_stretch(password, base64.b64decode(salt), (int(n), int(r), int(p))), base64.b64decode(key))


@dataclass(frozen=True)
class Person:
    id: int
    name: str
    role: str
    csrf: str = ""

    def may(self, what: str) -> bool:
        return what in MAY[self.role]


def sign_in(con: sqlite3.Connection, name: str, password: str, address: str, hours: float) -> tuple[Person, str]:
    """Returns the person and the session token; only its hash is kept. An unknown name takes as long as a wrong password."""
    user = con.execute("SELECT * FROM users WHERE name = ? AND active = 1", [name]).fetchone()
    if not password_fits(password, user["password"] if user else _written(b"\0" * 16, b"\0" * 32)) or user is None:
        raise Denied(401, "wrong name or password")
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    con.execute("DELETE FROM sessions WHERE expires_at < ?", [now()])
    con.execute("DELETE FROM login_failures WHERE name = ? AND address = ?", [name, address])
    con.execute("INSERT INTO sessions VALUES (?, ?, ?, ?)", [digest(token), user["id"], csrf, now(timedelta(hours=hours))])
    return Person(user["id"], user["name"], user["role"], csrf), token


def too_many_failures(con: sqlite3.Connection, name: str, address: str, limit: int, minutes: float) -> bool:
    """Counted by name and by address, so neither one name from many places nor many names from one place can be tried without end."""
    since = now(-timedelta(minutes=minutes))
    by_name, by_address = con.execute("SELECT COALESCE(SUM(name = ?), 0), COALESCE(SUM(address = ?), 0) FROM login_failures WHERE at > ?", [name, address, since]).fetchone()
    return by_name >= limit or by_address >= 4 * limit


def person_of(con: sqlite3.Connection, token: str | None) -> Person | None:
    row = con.execute("SELECT u.id, u.name, u.role, s.csrf FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ? AND s.expires_at > ? AND u.active = 1",
                      [digest(token or ""), now()]).fetchone()
    return Person(**dict(row)) if row else None


class AuditLog:
    """Each line carries a keyed seal over itself and the line before. The key lies beside the database, not in it, so somebody who can only
    edit the database cannot rewrite history unseen."""

    def __init__(self, key_file: Path) -> None:
        if not key_file.exists():
            with os.fdopen(os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
                f.write(secrets.token_bytes(32))
        self._key = key_file.read_bytes()

    def _seal(self, *parts: str) -> str:
        return hmac.new(self._key, json.dumps(parts).encode(), hashlib.sha256).hexdigest()

    def add(self, con: sqlite3.Connection, actor: str, action: str, about: str, **detail) -> None:
        last = con.execute("SELECT id, seal FROM audit ORDER BY id DESC LIMIT 1").fetchone()
        number, previous = (last["id"] + 1, last["seal"]) if last else (1, "0" * 64)
        line = [now(), actor, action, about, json.dumps(detail, sort_keys=True, default=str)]
        con.execute("INSERT INTO audit VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [number, *line, previous, self._seal(str(number), *line, previous)])

    def first_broken_line(self, con: sqlite3.Connection) -> int | None:
        previous = "0" * 64
        for number, row in enumerate(con.execute("SELECT * FROM audit ORDER BY id"), 1):
            line = [row[c] for c in ("at", "actor", "action", "object", "detail")]
            if row["id"] != number or row["previous"] != previous or not hmac.compare_digest(row["seal"], self._seal(str(number), *line, previous)):
                return number
            previous = row["seal"]
        return None


def find_lines(con: sqlite3.Connection, before: int | None = None, limit: int = 100, words: str = "", who: str = "", action: str = "", since: datetime | None = None, until: datetime | None = None) -> dict:
    """The lines that hold every word asked for, by this person, of this kind, in this time, the newest first. The words are looked for as they are, never as a pattern."""
    fits, given = ["1 = 1"], []
    for word in words.split()[:8]:
        fits.append("(instr(lower(actor || ' ' || action || ' ' || object || ' ' || detail), lower(?)) OR instr(detail, ?))")
        given += [word, json.dumps(word)[1:-1]]  # details are kept as JSON, where é is written \u00e9
    for column, value in (("actor = ?", who), ("action = ?", action), ("at >= ?", since and _stamp(since)), ("at < ?", until and _stamp(until))):
        if value:
            fits.append(column)
            given.append(value)
    where = " AND ".join(fits)
    rows = con.execute(f"SELECT id, at, actor, action, object, detail FROM audit WHERE {where} AND (? IS NULL OR id < ?) ORDER BY id DESC LIMIT ?", [*given, before, before, limit]).fetchall()
    return dict(found=con.execute(f"SELECT COUNT(*) FROM audit WHERE {where}", given).fetchone()[0], people=[r[0] for r in con.execute("SELECT DISTINCT actor FROM audit ORDER BY actor COLLATE NOCASE")],
                actions=[r[0] for r in con.execute("SELECT DISTINCT action FROM audit ORDER BY action COLLATE NOCASE")],
                lines=[dict(r, detail=json.loads(r["detail"])) for r in rows])


def _stamp(at: datetime) -> str:
    """As the log writes its times: UTC, to the millisecond. A time without a zone is taken as UTC."""
    return (at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)).isoformat(timespec="milliseconds")

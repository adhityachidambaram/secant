"""The desk of an incident: its number, who looks after it, what people say about it, and which incidents belong together.

None of it touches the answer. A comment is no evidence, an owner decides nothing by owning, and a link says what a person thinks, never what was proven.
Hand-overs and comments are added to and never rewritten."""
from __future__ import annotations

import sqlite3

from guardrails.redactor import SemanticRedactor

from .database import now
from .review import Refused
from .security import MAY, Person

NUMBER = "'INC-' || n.year || '-' || printf('%06d', n.n)"
OWNER = "SELECT u.name FROM assignments a LEFT JOIN users u ON u.id = a.user_id WHERE a.incident_id = i.id ORDER BY a.id DESC LIMIT 1"
KEPT_NOTES = 200


def number(con: sqlite3.Connection, incident: str) -> None:
    """A new incident gets the next number of its year, inside the transaction that stores it."""
    year = int(con.execute("SELECT substr(opened_at, 1, 4) FROM incidents WHERE id = ?", [incident]).fetchone()[0])
    con.execute("INSERT INTO incident_numbers SELECT ?, ?, COALESCE(MAX(n), 0) + 1 FROM incident_numbers WHERE year = ?", [incident, year, year])


def _there(con: sqlite3.Connection, incident: str) -> sqlite3.Row:
    row = con.execute(f"SELECT i.id, i.root, i.version, i.project_id, {NUMBER} AS number, ({OWNER}) AS owner FROM incidents i JOIN incident_numbers n ON n.incident_id = i.id WHERE i.id = ?", [incident]).fetchone()
    if row is None:
        raise Refused(404, "no such incident")
    return row


def owner_of(con: sqlite3.Connection, incident: str) -> int | None:
    row = con.execute("SELECT user_id FROM assignments WHERE incident_id = ? ORDER BY id DESC LIMIT 1", [incident]).fetchone()
    return row and row[0]


def tell(con: sqlite3.Connection, incident: str, text: str, by: int | None = None, whom: int | None = None) -> None:
    """A note for one person, the owner unless somebody else is named. Nobody is told what they did themselves."""
    whom = whom or owner_of(con, incident)
    if whom is None or whom == by:
        return
    con.execute("INSERT INTO notifications (user_id, incident_id, text, at) VALUES (?, ?, ?, ?)", [whom, incident, text, now()])
    con.execute("DELETE FROM notifications WHERE user_id = ? AND id NOT IN (SELECT id FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT ?)", [whom, whom, KEPT_NOTES])


def read(con: sqlite3.Connection, incident: str) -> dict:
    here = _there(con, incident)
    people = [r["name"] for r in con.execute("SELECT name, role FROM users WHERE active = 1 ORDER BY name") if "check" in MAY[r["role"]]]
    history = [dict(r) for r in con.execute("SELECT u.name AS owner, b.name AS by, a.at FROM assignments a LEFT JOIN users u ON u.id = a.user_id JOIN users b ON b.id = a.by_user WHERE a.incident_id = ? ORDER BY a.id", [incident])]
    comments = [dict(r) for r in con.execute("SELECT c.id, u.name AS who, c.text, c.version, c.at FROM comments c JOIN users u ON u.id = c.user_id WHERE c.incident_id = ? ORDER BY c.id", [incident])]
    links = [dict(r, back=bool(r["back"])) for r in con.execute(f"""
        SELECT l.id, l.kind, l.other_id = ? AS back, b.name AS by, l.at, i.id AS incident_id, i.headline, i.day, i.status, {NUMBER} AS number
        FROM incident_links l JOIN incidents i ON i.id = CASE WHEN l.incident_id = ? THEN l.other_id ELSE l.incident_id END JOIN incident_numbers n ON n.incident_id = i.id JOIN users b ON b.id = l.by_user
        WHERE l.removed_at IS NULL AND ? IN (l.incident_id, l.other_id) ORDER BY l.id""", [incident, incident, incident])]
    known = {incident, *(x["incident_id"] for x in links)}
    alike = con.execute(f"""SELECT i.id AS incident_id, i.headline, i.day, i.status, {NUMBER} AS number FROM incidents i JOIN incident_numbers n ON n.incident_id = i.id
                            WHERE i.project_id = ? AND i.root = ? ORDER BY i.day DESC LIMIT 12""", [here["project_id"], here["root"]]).fetchall()
    return dict(number=here["number"], owner=here["owner"], people=people, history=history, comments=comments, links=links, alike=[dict(r) for r in alike if r["incident_id"] not in known][:4])


def hand_over(con: sqlite3.Connection, who: Person, incident: str, owner: str | None) -> bool:
    """Whether anything changed."""
    here, whom = _there(con, incident), None
    if owner is not None:
        whom = con.execute("SELECT id, name, role FROM users WHERE name = ? AND active = 1", [owner]).fetchone()
        if whom is None:
            raise Refused(404, "nobody with this name has an open account")
        if "check" not in MAY[whom["role"]]:
            raise Refused(409, f"{owner} can only read, and couldn't work on it")
        owner = whom["name"]
    if here["owner"] == owner:
        return False
    before = owner_of(con, incident)
    con.execute("INSERT INTO assignments (incident_id, user_id, by_user, at) VALUES (?, ?, ?, ?)", [incident, whom and whom["id"], who.id, now()])
    if whom:
        tell(con, incident, f"{who.name} gave you this incident.", who.id, whom["id"])
    if before and before != (whom and whom["id"]):
        tell(con, incident, f"{who.name} gave this incident to {owner}." if owner else f"{who.name} took this incident off your list.", who.id, before)
    return True


def comment(con: sqlite3.Connection, who: Person, incident: str, text: str) -> None:
    """Passwords and keys are masked before the text is stored, like everywhere else."""
    here = _there(con, incident)
    con.execute("INSERT INTO comments (incident_id, version, user_id, text, at) VALUES (?, ?, ?, ?, ?)", [incident, here["version"], who.id, SemanticRedactor().redact_text(text.strip()), now()])
    others = {r[0] for r in con.execute("SELECT DISTINCT user_id FROM comments WHERE incident_id = ?", [incident])} | {owner_of(con, incident)}
    for person in sorted(others - {None, who.id}):
        tell(con, incident, f"{who.name} wrote a comment.", who.id, person)


def link(con: sqlite3.Connection, who: Person, incident: str, other: str, kind: str) -> None:
    """`other` is an INC number or the id of an incident."""
    here = _there(con, incident)
    row = con.execute(f"SELECT i.id FROM incidents i JOIN incident_numbers n ON n.incident_id = i.id WHERE i.id = ? OR {NUMBER} = ?", [other.strip(), other.strip().upper()]).fetchone()
    if row is None:
        raise Refused(404, "there is no incident with this number")
    if row["id"] == incident:
        raise Refused(409, "that is this very incident")
    try:
        con.execute("INSERT INTO incident_links (incident_id, other_id, kind, by_user, at) VALUES (?, ?, ?, ?, ?)", [incident, row["id"], kind, who.id, now()])
    except sqlite3.IntegrityError as exc:
        raise Refused(409, "these two are linked already; take the link off first to change it") from exc
    tell(con, row["id"], f"{who.name} linked it with {here['number']}.", who.id)


def unlink(con: sqlite3.Connection, incident: str, link_id: int) -> None:
    if not con.execute("UPDATE incident_links SET removed_at = ? WHERE id = ? AND removed_at IS NULL AND ? IN (incident_id, other_id)", [now(), link_id, incident]).rowcount:
        raise Refused(404, "no such link")


def notes(con: sqlite3.Connection, who: Person, limit: int) -> dict:
    rows = con.execute(f"""SELECT o.id, o.incident_id, {NUMBER} AS number, i.headline, o.text, o.at, o.read_at FROM notifications o JOIN incidents i ON i.id = o.incident_id
                           JOIN incident_numbers n ON n.incident_id = i.id WHERE o.user_id = ? ORDER BY o.id DESC LIMIT ?""", [who.id, limit]).fetchall()
    return dict(unread=con.execute("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND read_at IS NULL", [who.id]).fetchone()[0], notes=[dict(r) for r in rows])


def seen(con: sqlite3.Connection, who: Person, upto: int) -> None:
    con.execute("UPDATE notifications SET read_at = ? WHERE user_id = ? AND id <= ? AND read_at IS NULL", [now(), who.id, upto])

"""The way to a decision: open the evidence the answer rests on, then decide once, on exactly the version that was read."""
from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import timedelta

from agent.gate import StalePlan, evidence_digest, record_decision, replay_obstacle
from guardrails.redactor import SemanticRedactor
from schemas.approval_package import ApprovalPackage, ConfidenceBand
from schemas.evidence import EvidenceRecord

from .database import now
from .security import Person, digest

STATUS = {"approve": "approved", "reject": "rejected", "send_back": "sent_back"}


class Refused(Exception):
    """The request is understood and not possible now. status: 404 no such thing, 409 it does not fit the state."""

    def __init__(self, status: int, why: str) -> None:
        super().__init__(why)
        self.status, self.why = status, why


def package_of(con: sqlite3.Connection, incident: str, version: int | None = None) -> tuple[sqlite3.Row, ApprovalPackage]:
    row = con.execute("SELECT i.status, i.version AS latest, p.* FROM incidents i JOIN packages p ON p.incident_id = i.id AND p.version = COALESCE(?, i.version) WHERE i.id = ?",
                      [version, incident]).fetchone()
    if row is None:
        raise Refused(404, "no such incident or version")
    return row, ApprovalPackage.model_validate_json(row["package"])


def must_open(package: ApprovalPackage) -> list[str]:
    """The evidence an approval rests on: what the claims about the cause and its repair cite, and the record of the named cause."""
    court = package.court or {}
    cited = [i for c in court.get("claims") or [] if c["status"] == "VERIFIED" for i in c["cited"]]
    root = (court.get("suspects") or {}).get(court.get("root") or "") or {}
    dismissal = [e["id"] for e in court.get("evidence") or [] if e["taint"] == "computed"] if court.get("verdict") == "FALSE_ALARM" else []
    return list(dict.fromkeys([*cited, *filter(None, [root.get("evidence")]), *dismissal]))


def obstacle(package: ApprovalPackage) -> str | None:
    """Why this package cannot be approved by anybody, if there is a reason."""
    court = package.court or {}
    if why := replay_obstacle(package):
        return why
    on_condition = package.remediation_recommendation and package.remediation_recommendation.only_if
    if court.get("verdict") == "FALSE_ALARM" or on_condition or (court.get("root") and package.diagnosis.confidence_band is not ConfidenceBand.LOW):
        return None
    return "The evidence does not settle a cause, so there is no plan to approve. Reject it, or send it back and say what to add."


def start(con: sqlite3.Connection, person: Person, incident: str, minutes: float) -> dict:
    row, package = package_of(con, incident)
    if row["status"] != "waiting":
        raise Refused(409, f"this incident is {row['status'].replace('_', ' ')}; there is nothing to decide")
    ticket, until = secrets.token_urlsafe(24), now(timedelta(minutes=minutes))
    con.execute("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, NULL)", [digest(ticket), incident, row["version"], person.id, until])
    return dict(ticket=ticket, version=row["version"], plan_hash=row["plan_hash"], must_open=must_open(package), expires_at=until, obstacle=obstacle(package))


def _review(con: sqlite3.Connection, person: Person, incident: str, ticket: str) -> sqlite3.Row:
    row = con.execute("SELECT * FROM reviews WHERE ticket_hash = ? AND incident_id = ? AND user_id = ? AND used_at IS NULL AND expires_at > ?",
                      [digest(ticket), incident, person.id, now()]).fetchone()
    if row is None:
        raise Refused(409, "this review has ended or was already used; start it again")
    return row


def evidence(con: sqlite3.Connection, person: Person, incident: str, version: int | None, wanted: str, ticket: str | None) -> dict:
    """One record in full. With a ticket, opening it counts towards that review."""
    row, package = package_of(con, incident, version)
    record = next((e for e in (package.court or {}).get("evidence") or [] if e["id"] == wanted), None)
    if record is None and (found := json.loads(row["evidence"]).get(wanted)):
        record = dict(id=wanted, kind=found.get("tool_name", "record"), taint="untrusted" if "untrusted" in str(found.get("taint")) else "computed", detail=found)
    if record is None:
        raise Refused(404, "the package holds no evidence with this id")
    if ticket:
        review = _review(con, person, incident, ticket)
        if review["version"] == row["version"]:
            con.execute("INSERT OR IGNORE INTO opened VALUES (?, ?, ?)", [review["ticket_hash"], wanted, now()])
    return record


def decide(con: sqlite3.Connection, person: Person, incident: str, ticket: str, decision: str, reason: str, plan_hash: str) -> dict:
    review = _review(con, person, incident, ticket)
    row, package = package_of(con, incident)
    if row["version"] != review["version"] or row["status"] != "waiting":
        raise Refused(409, "the incident changed while you were reading; start the review again")
    store = {k: EvidenceRecord.model_validate(v) for k, v in json.loads(row["evidence"]).items()}
    if package.evidence_digest != evidence_digest(store):
        raise Refused(409, "the stored evidence no longer matches this package; run the check again")
    if decision == "approve":
        if why := obstacle(package):
            raise Refused(409, why)
        opened = {r["evidence_id"] for r in con.execute("SELECT evidence_id FROM opened WHERE ticket_hash = ?", [review["ticket_hash"]])}
        if unread := [i for i in must_open(package) if i not in opened]:
            raise Refused(409, f"open the evidence this answer rests on first: {', '.join(unread)}")
    try:
        record = record_decision(package, decision, person.name, SemanticRedactor().redact_text(reason), plan_hash)
    except StalePlan as exc:
        raise Refused(409, str(exc)) from exc
    con.execute("INSERT INTO decisions (incident_id, version, user_id, decision, reason, plan_hash, at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [incident, row["version"], person.id, decision, record["reason"], plan_hash, now()])
    con.execute("UPDATE reviews SET used_at = ? WHERE ticket_hash = ?", [now(), review["ticket_hash"]])
    con.execute("UPDATE incidents SET status = ?, updated_at = ? WHERE id = ?", [STATUS[decision], now(), incident])
    return record

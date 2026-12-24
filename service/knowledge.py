"""What the team already knows, found by its words: the playbooks, and every incident that somebody decided. Ranked by BM25 inside SQLite."""
from __future__ import annotations

import re
import sqlite3

import yaml

from agent.router import PLAYBOOKS_DIR
from schemas.approval_package import ApprovalPackage

_FIELDS = ("description", "detection_signals", "vocabulary", "initial_hypotheses", "falsification_checks")
MOST_WORDS = 24


def load_playbooks(con: sqlite3.Connection) -> None:
    con.execute("DELETE FROM knowledge WHERE kind = 'playbook'")
    for file in sorted(PLAYBOOKS_DIR.glob("*.yaml")):
        book = yaml.safe_load(file.read_text(encoding="utf-8"))
        court = book.get("court") or {}
        lines = [str(book.get(f)) if isinstance(book.get(f), str) else ", ".join(map(str, book.get(f) or [])) for f in _FIELDS]
        lines += [s["purpose"] for s in book.get("investigation_steps") or []]
        lines += [f"Fixes a person may be offered: {', '.join(court.get('fixes') or [])}.", str(court.get("validate") or "")]
        _put(con, book["name"], ". ".join(line.replace("_", " ").rstrip(". ") for line in lines if line) + ".", "playbook", file.stem)


def remember(con: sqlite3.Connection, incident: str, package: ApprovalPackage, outcome: str) -> None:
    """One entry per incident, rewritten when more becomes known about it."""
    court, plan = package.court or {}, package.remediation_recommendation
    con.execute("DELETE FROM knowledge WHERE kind = 'incident' AND link = ?", [incident])
    parts = [package.diagnosis.symptom_summary, *(c["text"] for c in court.get("claims") or []), court.get("domain") or "",
             "; ".join(s.action for s in plan.steps) if plan else "", outcome]
    _put(con, f"{incident}: {package.diagnosis.root_cause_summary}", " ".join(p for p in parts if p), "incident", incident)


def _put(con: sqlite3.Connection, title: str, body: str, kind: str, link: str) -> None:
    con.execute("INSERT INTO knowledge (title, body, kind, link) VALUES (?, ?, ?, ?)", [title, body, kind, link])


def search(con: sqlite3.Connection, text: str, limit: int = 8, leave_out: str = "") -> list[dict]:
    """Every word counts and none is required. The words are quoted, so nothing typed here is read as a search command."""
    words = list(dict.fromkeys(re.findall(r"\w{2,}", text.lower())))[:MOST_WORDS]
    if not words:
        return []
    found = con.execute("SELECT title, kind, link, snippet(knowledge, 1, '', '', ' … ', 28) AS excerpt, round(-bm25(knowledge, 3.0, 1.0), 2) AS score FROM knowledge "
                        "WHERE knowledge MATCH ? AND link <> ? ORDER BY bm25(knowledge, 3.0, 1.0) LIMIT ?", [" OR ".join(f'"{w}"' for w in words), leave_out, limit])
    return [dict(r) for r in found]

"""An optional metric contract: how the metric's owner would compute the number independently, and the alternatives they want tried.

contract.json in the evidence folder:
  expected_sql  an independent calculation of the day's number on the snapshot, for instance from the payments table; $day is the day
  tolerance     how far the report may be off, in the metric's own unit
  what_ifs      {name: [[old text, new text], ...]}: exact replacements in the report's query, each tried like an undo
  known_gaps    {name: sql}: an amount no query change can recover, for instance payments that have no order
Everything runs read-only on the copy, like any other replay."""
from __future__ import annotations

import duckdb

from .bundle import Bundle
from .case import Case, Effect, Suspect
from .replay import final_job, refused, time_limit
from .say import num

SOURCE = "independent calculation (metric contract)"


def independent_total(b: Bundle) -> float | None:
    return _amount(b, b.contract.get("expected_sql"))


def add_alternatives(case: Case) -> None:
    """Every what-if and known gap becomes a suspect with its own effect on the total."""
    b, last = case.b, final_job(case.b)
    for name, pairs in _named(b.contract, "what_ifs").items():
        job, text = _rewrite(b, last, pairs)
        if job:
            s = _suspect(case, name, job, " and ".join(f"'{old}' becomes '{new}'" for old, new in pairs))
            undo = dict(kind="sql", job=job, current=b.sql[job], before=text, after=b.sql[job], at="", order=-1)
            case.options[s.id], case.undo_of[s.id] = [Effect(f"with {name}", ((undo,),))], s.id
        else:
            b.flags.append(f"metric contract: the text that {name} replaces is not in any query that runs")
    for name, sql in _named(b.contract, "known_gaps").items():
        amount = _amount(b, sql)
        if amount:
            s = _suspect(case, name, case.node, f"{num(amount)} that no change to the query can recover")
            case.options[s.id], case.undo_of[s.id] = [Effect(f"adding {name}", add=amount)], s.id


def _named(contract: dict, part: str) -> dict:
    found = contract.get(part)
    return {str(k): v for k, v in found.items() if v} if isinstance(found, dict) else {}


def _rewrite(b: Bundle, last: str | None, pairs: list) -> tuple[str | None, str]:
    """The first query, the report's own first, that holds every text to replace."""
    pairs = [(str(p[0]), str(p[1])) for p in pairs if isinstance(p, (list, tuple)) and len(p) == 2]
    for job in sorted(b.sql, key=lambda j: j != last):
        if pairs and all(old in b.sql[job] for old, _ in pairs):
            text = b.sql[job]
            for old, new in pairs:
                text = text.replace(old, new, 1)
            return job, text
    return None, ""


def _suspect(case: Case, name: str, job: str, summary: str) -> Suspect:
    evidence = case.b.cite("contract", dict(id=name, job=job, summary=summary))
    s = Suspect(f"rule:{name}", "rule", job, f"{case.day}T00:00:00", summary, evidence, sub="sql")
    return case.suspects.setdefault(s.id, s)


def _amount(b: Bundle, sql) -> float | None:
    if not isinstance(sql, str) or refused(b, sql) or not b.ctx.spend():
        return None
    try:
        with b.con() as c, time_limit(c, b.ctx.replay_seconds):
            row = c.execute(sql, {"day": b.alert["day"]} if "$day" in sql else None).fetchone()
        return None if row is None or row[0] is None else float(row[0])
    except (duckdb.Error, TypeError, ValueError) as exc:
        b.flags.append(f"metric contract: a query did not run ({b.redactor.redact_text(str(exc).splitlines()[0])[:100]})")
        return None

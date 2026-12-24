"""Duty 1 without an alert: look at every table and run of the day and say what is unusual, first affected first."""
from __future__ import annotations

from dataclasses import asdict, dataclass

from secant_court.bundle import Bundle
from secant_court.health import abnormal
from secant_court.say import percent
from secant_court.tolerance import tolerance, usual_gap
from secant_court.trend import creep


@dataclass(frozen=True)
class Finding:
    kind: str   # report, run, table, trend
    where: str
    why: str
    depth: int


def scan(b: Bundle) -> tuple[list[Finding], dict | None]:
    """(what is unusual, the alert to investigate). The alert is None when the report is right and nothing upstream looks wrong."""
    day, node = b.alert["day"], b.alert["node"]
    table = next(iter(b.jobs[node]["inputs"]), "")
    observed, expected = b.day_total(table, day), b.ledger.get(day)
    found = [Finding("run", r["job"], f"{r['status'].lower()}: {r['error'][:160] or 'no error text'}", b.depth(r["job"])) for r in b.runs if r["day"] == day and r["status"] != "SUCCESS"]
    for job, meta in b.jobs.items():
        for t in meta["outputs"]:
            if why := abnormal(b, t, day):
                found.append(Finding("table", t, str(why), b.depth(job)))
    depth, kind, slow = b.depth(node) + 1, None, None
    if observed is None:
        found.append(Finding("report", node, f"{table} has no value for {day}", depth))
        kind = "freshness"
    elif expected is not None:
        off, apart = observed / (expected or 1) - 1, _apart(b, table, day)
        slow = creep({d: 1 + g for d, g in {**apart, day: off}.items()}, day, may_grow=False)
        if abs(off) > tolerance(b.contract, expected, len(apart), usual_gap(list(apart.values()))):
            found.append(Finding("report", node, f"{round(observed, 2)} is {percent(off)} {'above' if off > 0 else 'below'} the ledger ({round(expected, 2)})", depth))
            kind = "value_mismatch"
        if slow:
            found.append(Finding("trend", node, f"the report against the ledger {slow}", depth))
            kind = kind or "value_mismatch"
    found.sort(key=lambda f: (f.depth, f.where))
    if not found:
        return [], None
    text = "; ".join(f"{f.where}: {f.why}" for f in found[-3:])
    return found, {**b.alert, "kind": kind or "other", "observed": observed, "expected": expected, "summary": text[:400], "found_by": "secant scan"}


def _apart(b: Bundle, table: str, day: str) -> dict[str, float]:
    """How far the report was from the ledger on earlier days."""
    apart = {}
    for d in sorted(x for x in b.ledger if x < day)[-90:]:
        if b.ledger[d] and (value := b.day_total(table, d)) is not None:
            apart[d] = value / b.ledger[d] - 1
    return apart


def as_records(found: list[Finding]) -> list[dict]:
    return [asdict(f) for f in found]

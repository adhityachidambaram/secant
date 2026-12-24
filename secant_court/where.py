"""An incident with nothing but telemetry: no runs, no recorded changes, no data to replay. The answer is a place, not a cause."""
from __future__ import annotations

from datetime import datetime, timezone

from .case import SUPPORTS, Case, Suspect
from .decide import BELOW_MEDIUM, LEAD, Finding
from .telemetry import LEAD_SECONDS, Reading, rank, seconds

LISTED = 5


def only_telemetry(case: Case) -> bool:
    b = case.b
    return b.telemetry is not None and not (b.runs or b.changes or b.has_snapshot)


def look(case: Case) -> tuple[Finding, list[str]]:
    """The likeliest node and every node out of its usual range, first one first. MEDIUM needs a node whose own resources moved, ahead of all others."""
    b, fired = case.b, case.alert["fired_at"]
    started = seconds(str(case.alert.get("started_at") or fired)) - (0 if case.alert.get("started_at") else LEAD_SECONDS)
    out = [r for r in rank(b.telemetry, started) if r.out]
    for r in out[:LISTED]:
        sid, at = f"service:{r.node}", _clock(r.since) if r.since is not None else fired
        what = f"{', '.join(r.out[:3])} left the usual range; {r.measure} by {round(r.score)} usual spreads"
        case.suspects[sid] = Suspect(sid, "shared", r.node, at, what, b.cite("telemetry", dict(node=r.node, measures=r.out, moved_by=round(r.score, 1), since=at)), family="telemetry",
                                     tests=dict(T1=(SUPPORTS, "happened before the alert"), T10=(SUPPORTS, what)), verdict="PLAUSIBLE" if r is out[0] else "SYMPTOM" if _behind(r, out[0]) else "OPEN",
                                     explained_by=f"service:{out[0].node}" if r is not out[0] and _behind(r, out[0]) else None, strong=0, support=2)
    order = sorted(out, key=lambda r: r.since if r.since is not None else float("inf"))
    lead = next(iter(case.suspects.values()), None)
    clear = bool(out) and out[0].own and all(_behind(r, out[0]) for r in out[1:])
    finding = Finding("LIKELY_CAUSE" if lead else "INSUFFICIENT_EVIDENCE", lead, LEAD if clear else BELOW_MEDIUM - 0.05 * (not out),
                      missing=["change history, runs and data: telemetry shows where the fault sits, not why, and nothing can be undone on a copy"])
    finding.open_reasons.append("no recorded change, so the place is known and the reason is not")
    return finding, [r.node for r in order]


def _behind(r: Reading, lead: Reading) -> bool:
    """It moved later than the lead, and not on resources of its own."""
    return not r.own and lead.since is not None and (r.since is None or r.since >= lead.since)


def _clock(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")

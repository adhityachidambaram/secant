"""An incident with nothing but readings, log lines and requests: no runs, no recorded changes, no data to replay. The answer is a place, not a cause."""
from __future__ import annotations

from datetime import datetime, timezone
from math import log

from guardrails.injection_guard import is_injection

from .case import SUPPORTS, Case, Suspect
from .decide import BELOW_MEDIUM, LEAD, Finding
from .paths import Path, asks_more, follow
from .said import Said, listen
from .telemetry import LEAD_SECONDS, Reading, rank, seconds, split_name

LISTED = 5
SPEAKS, DOUBLED = 0.5, log(2)  # a cause is named only where the learned signs give one service more than half, or one of its measures at least doubled
WORTH_NAMING = 0.05  # of the belief: a service whose readings look usual is still listed from here on


def only_telemetry(case: Case) -> bool:
    b = case.b
    return (b.telemetry is not None or bool(b.logs) or bool(b.spans)) and not (b.runs or b.changes or b.has_snapshot)


def look(case: Case) -> tuple[Finding, list[str]]:
    """The likeliest node and every node out of its usual range, first one first. MEDIUM needs a node whose own resources moved, ahead of all others."""
    b, fired = case.b, case.alert["fired_at"]
    started = seconds(str(case.alert.get("started_at") or fired)) - (0 if case.alert.get("started_at") else LEAD_SECONDS)
    said, ways = _listen(case, started), follow(b.spans, started)
    ranked = rank(b.telemetry, started, said, ways)
    learned = bool(ranked) and ranked[0].belief is not None
    clear = learned and ranked[0].sure
    out = [r for i, r in enumerate(ranked) if r.out or r.rise or (r.belief or 0) >= WORTH_NAMING or (learned and not clear and i < 2)]
    for r in out[:LISTED]:
        sid, at = f"service:{r.node}", _clock(r.since) if r.since is not None else fired
        facts = [f"{', '.join(r.out[:3])} left the usual range"] * bool(r.out) + [r.move.text] * bool(r.out or r.rise) + _heard(said, r.node) + _seen(ways, r.node)
        what = "; ".join(facts) or "its readings are as usual"
        case.suspects[sid] = Suspect(sid, "shared", r.node, at, what, b.cite("telemetry", dict(node=r.node, measures=r.out, strongest=r.move.text, log_lines=_heard(said, r.node), requests=_seen(ways, r.node), since=at)), family="telemetry",
                                     tests=dict(T1=(SUPPORTS, "happened before the alert"), T10=(SUPPORTS, what)), verdict="PLAUSIBLE" if r is out[0] else "SYMPTOM" if _behind(r, out[0]) else "OPEN",
                                     explained_by=f"service:{out[0].node}" if r is not out[0] and _behind(r, out[0]) else None, strong=0, support=2)
    order = sorted(out, key=lambda r: r.since if r.since is not None else float("inf"))
    lead = next(iter(case.suspects.values()), None)
    if not learned:
        clear = bool(out) and out[0].own and all(_behind(r, out[0]) for r in out[1:])
    if not clear:
        near = [r for i, r in enumerate(out[:3]) if i < 2 or r.belief is None or r.belief >= WORTH_NAMING]
        case.places = [(r.node, r.belief if learned else r.rise) for r in near] if len(near) > 1 and (learned or near[1].rise) else []
    shows = bool(out) and ((out[0].belief or 0) > SPEAKS or out[0].rise >= DOUBLED)
    agree = None if shows or not out else _agrees(case, out[0].node, started, seconds(str(fired)))
    more = {} if shows or agree or not out else asks_more(b.spans, started)
    asker = next(iter(more)) if len(more) == 1 and f"service:{next(iter(more))}" in case.suspects else None
    if asker:  # one service alone now asks others more per request than before: the extra load starts there
        lead = case.suspects[f"service:{asker}"]
    shows = shows or agree is not None or asker is not None
    finding = Finding("LIKELY_CAUSE" if lead and shows else "INSUFFICIENT_EVIDENCE", lead if shows else None, LEAD if clear and not agree and not asker else BELOW_MEDIUM - 0.05 * (not out),
                      missing=["change history, runs and data: telemetry shows where the fault sits, not why, and nothing can be undone on a copy"])
    if asker:
        finding.open_reasons.append(f"named because {asker} alone now asks others {more[asker]} times as often per request as before, so the extra load starts there; "
                                    "the readings alone would not name it, so it is not certain")
    if agree:
        finding.open_reasons.append(f"named because two separate checks agree: {agree.node}'s {agree.measure} was the first reading of any service to leave its usual range, "
                                    f"and the evidence ranks {agree.node} first; neither alone would name it, so it is not certain")
    if lead and not shows:
        finding.open_reasons.append("nothing clearly wrong: no request or log line points at a service and no measure doubled; a reading out of its usual range alone names no cause")
    if case.places:
        finding.open_reasons.append(f"not sure between {', '.join(n for n, _ in case.places)}")
    finding.open_reasons.append("no recorded change, so the place is known and the reason is not")
    return finding, [r.node for r in order]


AGREE_WITHIN = 30  # seconds: the first reading out of range counts only around the incident, not from an older trouble earlier in the file


def _agrees(case: Case, node: str, started: float, fired: float):
    """The Phase 3 detector's first alarm, when it is at the service the evidence ranks first, around the time of the incident.
    Two separate checks pointing at one service: the detector reads only the readings, with limits learned from healthy systems, the ranking weighs every sign."""
    from .detect import from_csv
    file = case.b.path / "telemetry.csv"
    try:
        alarm = from_csv(file.read_text(encoding="utf-8")) if file.exists() else None
    except (OSError, ValueError):
        return None
    if alarm is None or alarm.node != node or not started - AGREE_WITHIN <= alarm.at <= fired + AGREE_WITHIN:
        return None
    return alarm


def _listen(case: Case, started: float) -> dict[str, Said]:
    """The log lines, counted. A line that tries to give instructions is evidence of nothing but itself."""
    b = case.b
    lines = [(seconds(e["ts"]), e["node"], e["level"], e["msg"], max(e["count"], 0) if isinstance(e.get("count"), int) else 1) for e in b.logs if e["ts"] and not is_injection(e["msg"])]
    return listen(lines, started, {n for _, n, _, _, _ in lines if n} | {split_name(c)[0] for c in (b.telemetry.series if b.telemetry else ())} | {s.service for s in b.spans} | set(b.jobs))


def _heard(said: dict[str, Said], node: str) -> list[str]:
    s = said.get(node, Said())
    own, by = s.own, sorted(n for n, s in said.items() if n != node and s.blames.get(node, 0) > 0)
    return [f"{own:.0f} new errors of its own in the log"] * (own >= 1) + [f"blamed in the new errors of {len(by)} other{'s' * (len(by) > 1)}"] * bool(by) + ["was stopped, killed or cut off"] * bool(s.down) + ["was started"] * bool(s.up)


def _seen(ways: dict[str, Path], node: str) -> list[str]:
    """What the requests show, where it is at least a tenth of the whole."""
    p = ways.get(node, Path())
    said = ((p.gained, "of the time that requests lose is lost in its own work"), (p.late, "of the time that requests lose passes after its answers"), (p.begins, "of the failed requests fail first here"),
            (p.missing, "of the failed requests fail where it should have been reached"), (p.refused, "of the failed requests fail where it asks and is refused"),
            (p.cut, "of the failed requests fail because it alone does not reach a service that others reach"), (p.closed, "of the failed requests fail because it refuses everybody who asks"))
    return [f"{share:.0%} {what}" for share, what in said if share >= 0.1]


def _behind(r: Reading, lead: Reading) -> bool:
    """It moved later than the lead, and not on resources of its own."""
    return not r.own and lead.since is not None and (r.since is None or r.since >= lead.since)


def _clock(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")

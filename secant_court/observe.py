"""Duty 1: is this a real incident, how bad is it, and which alerts belong together."""
from __future__ import annotations

import statistics
from datetime import date, datetime, timedelta

from .bundle import Bundle, day_of, quoted
from .case import Case
from .contract import SOURCE, independent_total
from .health import speaks_of
from .replay import FIDELITY, near
from .say import listed, percent
from .tolerance import usual_gap

_ISO_DAY = r"^\d{4}-\d{2}-\d{2}"
_LEDGER_DAYS = 15
_HISTORY_DAYS = 60


def find_reference(case: Case) -> None:
    """The report's number now, and the independent value to hold it against. Without a ledger the report's own history stands in,
    and the package says so."""
    b, a = case.b, case.alert
    case.current = case.published(case.day)
    expected = b.ledger.get(case.day, a.get("expected"))
    if expected is None and (expected := independent_total(b)) is not None:
        case.reference = SOURCE
        b.cite("metric", dict(reference=case.reference, value=round(expected, 4)))
    if expected is None:
        case.reference = "history median (no independent ledger)"
        for table in case.report_inputs:
            if history := _published_history(b, table, case.day):
                expected = statistics.median(history)
                case.history_days = len(history)
                case.usual_spread = 1.4826 * statistics.median(abs(v - expected) for v in history) / abs(expected or 1)
        if expected is None:
            expected, case.reference = a.get("observed") or case.current or 1.0, "none (no ledger and no history)"
        b.cite("metric", dict(reference=case.reference, value=round(expected, 4)))
    elif apart := [value / b.ledger[d] - 1 for d in sorted(b.ledger)[-_LEDGER_DAYS:] if d < case.day and b.ledger[d] and (value := case.published(d)) is not None]:
        case.history_days, case.usual_spread = len(apart), usual_gap(apart)
    case.expected = expected


def _published_history(b: Bundle, table: str, day: str) -> list[float]:
    """The report's total for each earlier day, however many rows a day has."""
    names = [n for n, _ in b.columns(table)]
    if not names or not b.ctx.spend():
        return []
    with b.con() as c:
        dated = c.execute("SELECT " + ", ".join(f"COUNT(*) FILTER (WHERE regexp_matches(CAST({quoted(n)} AS VARCHAR), '{_ISO_DAY}'))" for n in names)
                          + f" FROM {quoted(table)}").fetchone()
        day_col = next((n for n, k in zip(names, dated) if k), None)
        number = b.number_column(table, day_col) if day_col else None
        if not number:
            return []
        rows = c.execute(f"SELECT CAST(SUM({quoted(number)}) AS DOUBLE) FROM {quoted(table)} WHERE {day_of(day_col)} < ? AND {day_of(day_col)} >= ? GROUP BY {day_of(day_col)} ORDER BY {day_of(day_col)}", [day, str(date.fromisoformat(day) - timedelta(days=_HISTORY_DAYS))]).fetchall()
    return [v for (v,) in rows if v is not None]


def false_alarm(case: Case) -> dict | None:
    """The number is right and nothing failed: unusual is not the same as wrong. Returns the closing fields, or None for a real incident."""
    a = case.alert
    if not case.matches_reference:
        return None
    ran_again = [r["job"] for r in case.day_runs if r["status"] == "SUCCESS" and r["start"] > a["fired_at"]]
    if not case.has_ledger:
        return _corrected_itself(case, ran_again)
    if ran_again:
        return dict(confidence=0.85, band="HIGH", why=f"Recovered by itself [{agreement(case)}]")
    if any(r["status"] != "SUCCESS" for r in case.day_runs) or a.get("kind") == "value_mismatch" or odd_tables(case):
        return None
    return dict(confidence=0.8, band="HIGH", why=f"The number is unusual but the independent ledger agrees and no job failed [{agreement(case)}]")


def _corrected_itself(case: Case, ran_again: list[str]) -> dict | None:
    """Without a ledger one kind of false alarm can still be told: the number that raised the alert is gone, and after a later run the report is
    back at its usual level."""
    seen, ended = case.alert.get("observed"), _last_status(case)
    if not ran_again or seen is None or near(case.current, seen, FIDELITY) or any(ended[j] != "SUCCESS" for j in case.path & set(ended)):
        return None
    e = case.b.cite("metric", dict(day=case.day, at_the_alert=round(seen, 2), now=round(case.current, 2), usual_level=round(case.expected, 2), ran_again=listed(sorted(set(ran_again)))))
    return dict(confidence=0.6, band="MEDIUM", why=f"Recovered by itself: the report changed after the alert and is back at its usual level. There is no ledger to confirm the number [{e}]")


def _last_status(case: Case) -> dict[str, str]:
    return {r["job"]: r["status"] for r in sorted(case.day_runs, key=lambda r: r["start"])}


def agreement(case: Case) -> str:
    """The record a false alarm rests on: the two numbers, and how the day's jobs ended."""
    ended = _last_status(case)
    return case.b.cite("metric", dict(day=case.day, report=round(case.current, 2), ledger=round(case.expected, 2), jobs_run=len(ended), jobs_failed=sum(s != "SUCCESS" for s in ended.values())))


def odd_tables(case: Case) -> dict[str, tuple[str, str]]:
    """Tables on the path, apart from the report's own input, that look unlike healthy days in more than row count: who wrote them, and what is odd."""
    tables = {t: j for j in sorted(case.path) for t in case.b.jobs[j]["outputs"] if t not in case.report_inputs}
    return {t: (job, str(why)) for t, job in tables.items() if (why := case.abnormal(t)) and not speaks_of(why, "rows")}


def spike_with_an_odd_table(case: Case) -> dict[str, tuple[str, str]]:
    """The ledger agrees and nothing failed, but a table looks odd: the tests must run before this can be called a false alarm."""
    quiet = not any(r["status"] != "SUCCESS" for r in case.day_runs)
    if case.matches_reference and case.has_ledger and quiet and case.alert.get("kind") != "value_mismatch":
        return odd_tables(case)
    return {}


def severity(case: Case) -> dict:
    a, gap = case.alert, case.gap
    late, failed = a["kind"] == "freshness", len({r["job"] for r in case.bad_runs})
    size = (f"report missing for {case.day}" if late else f"the number is {percent(gap)} {'below' if gap > 0 else 'above'} the {case.truth}" if gap is not None
            else "no observed value or reference to size the gap")
    out = dict(level="SEV1" if late or (gap and abs(gap) > 0.05) else "SEV2", reason=f"{size}; {failed or 'no'} failed or partial job{'' if failed == 1 else 's'}")
    if deadline := case.b.jobs[case.node].get("deadline"):
        due, observed = deadline if "T" in deadline else f"{case.day}T{deadline}:00", a.get("observed")
        breached = (observed is None and a["fired_at"] > due) or (observed is not None and gap is not None and abs(gap) > case.allowed)
        state = "missing at alert time" if observed is None else f"published {percent(gap or 0.0)} off the {case.truth}"
        out["sla"] = dict(due=due, breached=breached, detail=f"report for {case.day} due {deadline}; {state}")
        out["reason"] += "; SLA breached" if breached else ""
    return out


def _related(b: Bundle, x: dict, y: dict, suspicious: set[str], window_min: int = 360) -> bool:
    """Same incident: fired close together, and they share a suspicious upstream job or the same failing dependency."""
    apart = abs((datetime.fromisoformat(x["fired_at"]) - datetime.fromisoformat(y["fired_at"])).total_seconds())
    if apart > window_min * 60:
        return False
    up_x, up_y = (b.ancestors(n) | {n} for n in (x["node"], y["node"]))
    if up_x & up_y & suspicious:
        return True
    return any({b.jobs[j].get(attr) for j in up_x & suspicious if b.jobs[j].get(attr)}
               & {b.jobs[j].get(attr) for j in up_y & suspicious if b.jobs[j].get(attr)} for attr in ("region", "api", "account"))


def group(b: Bundle) -> dict:
    """Group a storm of alerts, so the Court runs once per incident and not once per alert."""
    alerts = [a for a in b._records("alerts.json") if a.get("fired_at") and a.get("node") in b.jobs] or [b.alert]
    day = b.alert["day"]
    suspicious = {r["job"] for r in b.runs if r["day"] == day and r["status"] != "SUCCESS"}
    suspicious |= {c["target"] for c in b.changes if c["target"] in b.jobs} | {j for c in b.changes for j in b.producers(c["target"])}
    groups: list[list[dict]] = []
    for alert in sorted(alerts, key=lambda a: a["fired_at"]):
        home = next((g for g in groups if any(_related(b, alert, other, suspicious) for other in g)), None)
        home.append(alert) if home else groups.append([alert])
    return dict(groups=[[a["id"] for a in g] for g in groups], primary=b.alert["id"])

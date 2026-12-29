"""Duty 1: is this a real incident, how bad is it, and which alerts belong together."""
from __future__ import annotations

import re
import statistics
from datetime import date, datetime, timedelta

from .bundle import Bundle, day_of, quoted
from .case import CLEARED, Case, Suspect
from .contract import SOURCE, independent_total
from . import parts
from .health import speaks_of
from .replay import FIDELITY, near
from .say import listed, num, percent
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


COMPARABLE = 0.05  # largest share by which report and ledger may differ and still be said to agree


LEDGER_DOUBT = True
_LEDGER_WORDS = re.compile(r"\b(ledger|settlement|finance|reconcil\w*|general books|close of books)\b", re.I)
_WORK_LEFT = re.compile(r"\b(skip\w*|dropp\w*|duplicat\w*|twice|double.?count\w*|re-?read|read again|reprocess\w*|replay\w*|partial\w*|incomplete|truncat\w*|"
                        r"missing (rows|files|batch\w*|partition\w*|records)|late (files|data|rows)|retried|ran again|rerun)\b", re.I)
_UNFINISHED = re.compile(r"\b(partial\w*|incomplete|unfinished|still (closing|loading|running|open)|not (yet )?(closed|final\w*|complete\w*)|pending|provisional|preliminary|delayed|missing batch\w*)\b", re.I)


def ledger_in_doubt(case: Case) -> str | None:
    """The ledger is evidence too, and can be wrong. It is doubted when the report's own number sits where it always sits, no job failed, and
    either the ledger moved far from its own past or a line says it is not finished. Then the mismatch says nothing about the report."""
    b = case.b
    day, ledger_today, now = case.day, b.ledger.get(case.day), case.current
    if ledger_today is None or now is None or any(r["status"] != "SUCCESS" for r in case.day_runs):
        return None
    if ledger_today >= now:  # an unfinished ledger lacks part of the day, so it falls short of the report; a higher one is not unfinished
        return None
    days = sorted({r["day"] for r in b.runs if r["day"] < day})[-14:]
    mine = [v for d in days if (v := case.published(d)) is not None]
    theirs = [b.ledger[d] for d in sorted(b.ledger) if d < day][-14:]
    if len(mine) < 3 or now in mine:  # the same number as an earlier day may be an old copy, not a usual one
        return None
    lo, hi, mid = min(mine), max(mine), statistics.median(mine)
    spread = max(hi - lo, 0.04 * abs(mid))  # how far the report's own days wander, never less than a few percent
    off = lambda v: max(lo - v, v - hi, 0.0)
    if off(now) > spread or off(ledger_today) < spread + 2 * off(now):  # the report is not where it usually sits, or the ledger is not far from it
        return None
    ledger_odd = len(theirs) >= 3 and abs(ledger_today - statistics.median(theirs)) > max(max(theirs) - min(theirs), 0.04 * abs(statistics.median(theirs)))
    pipeline = set(b.jobs)  # a line written by a job on the way to the report speaks about that job's work, whatever words it uses
    said = next((e["msg"] for e in b.logs if day <= (e.get("ts") or "")[:10] <= str(case.alert.get("fired_at") or day)[:10] and e.get("node") not in pipeline and _LEDGER_WORDS.search(e["msg"]) and _UNFINISHED.search(e["msg"])), None)
    if not (ledger_odd or said):  # a reason to doubt it, beyond the mismatch itself
        return None
    if work := next((e["msg"] for e in b.logs if (e.get("ts") or "")[:10] == day and (e.get("node") in pipeline or not _LEDGER_WORDS.search(e["msg"])) and _WORK_LEFT.search(e["msg"])), None):
        case.ledger_doubt = f"the ledger may be unfinished, but a log line says work on the way to the report was left out or done twice (\"{work[:100]}\"), which comes first"
        return None  # report 5: a log that says work was skipped or repeated is evidence about that job; reassurance waits until it is explained
    if not (ledger_odd and said):  # reassurance needs more proof than an accusation: both the ledger's own past and a word that it is unfinished
        case.ledger_doubt = "the ledger itself may be unfinished (" + ("it is far from its own past" if ledger_odd else f"a line says so: \"{said[:80]}\"") + "), so no cause is named with certainty"
        return None
    m_mid = mid
    reasons = [f"the report's {num(now)} is where it sits on other days (about {num(m_mid)})"]
    if ledger_odd:
        reasons.append(f"the ledger's {num(ledger_today)} is far from its own usual {num(statistics.median(theirs))}")
    if said:
        reasons.append(f"a log line says so: \"{said[:120]}\"")
    return "; ".join(reasons) + ". Check that the ledger for the day is complete before anything in the report is changed"


def false_alarm(case: Case) -> dict | None:
    """The number is right and nothing failed: unusual is not the same as wrong. Returns the closing fields, or None for a real incident."""
    a = case.alert
    if LEDGER_DOUBT and (doubt := ledger_in_doubt(case)):  # review F3, report 5: doubt about the ledger never closes an incident as fine
        case.ledger_doubt, case.ledger_strong = f"report and ledger disagree, and the ledger itself is in doubt: {doubt}", True
    if not case.matches_reference:
        return None
    if case.allowed > COMPARABLE:  # agreeing within more than a few percent is not agreeing: the two numbers cannot be compared
        return None
    if not case.has_ledger:  # nobody confirms the number, so it is not dismissed before every change was tried on the copy: nothing_left() does that
        return None
    if found := parts.parts_disagree(case):  # report 7: a total that agrees proves little while its parts don't
        case.parts = found
        return None
    if found := parts.repeats_the_report(case):  # report 7: a second witness counts only if it saw something of its own
        case.lone_witness = found
        return None
    if case.ran_again:
        return dict(confidence=0.85, band="HIGH", why=f"Recovered by itself [{agreement(case)}]")
    if (seen := a.get("observed")) is not None and case.current is not None and not near(case.current, seen, FIDELITY):
        return None  # auditor A1: the alert's own number is not the one read for the report and no later run explains why, so the ledger agreeing with what was read proves nothing about the number in the alert
    if any(r["status"] != "SUCCESS" for r in case.day_runs) or a.get("kind") == "value_mismatch" or odd_tables(case):
        return None
    return dict(confidence=0.8, band="HIGH", why=f"The number is unusual but the independent ledger agrees and no job failed [{agreement(case)}]")


def nothing_left(case: Case) -> dict | None:
    """After every test, without a ledger: a later run replaced the number in the alert, or nothing at all is out of the ordinary.
    A change that still moves the total keeps the question open, however usual the number looks."""
    a, ended = case.alert, _last_status(case)
    if case.has_ledger or case.current is None or any(ended[j] != "SUCCESS" for j in case.path & set(ended)) or any(s.moves_total for s in case.suspects.values()):
        return None
    normal, untried = case.matches_reference and not any(case.abnormal(t) for t in case.path_tables), _new_and_untried(case)
    if case.ran_again and (seen := a.get("observed")) is not None and not near(case.current, seen, FIDELITY):
        return _corrected_itself(case, seen, normal, bool(untried))
    return _nothing_unusual(case, untried) if normal and not case.bad_runs and not _reports_a_fault(case) else None


def _corrected_itself(case: Case, seen: float, normal: bool, untried: bool) -> dict | None:
    e = case.b.cite("metric", dict(day=case.day, at_the_alert=round(seen, 2), now=round(case.current, 2), usual_level=round(case.expected, 2), ran_again=listed(case.ran_again)))
    if normal:
        rest = "A new change could not be tried on the copy, and there" if untried else "There"
        return dict(**(dict(confidence=0.45, band="LOW") if untried else dict(confidence=0.6, band="MEDIUM")),
                    why=f"Recovered by itself: the report changed after the alert and is back at its usual level. {rest} is no ledger to confirm the number [{e}]")
    if case.now is None or not near(case.now, case.current, FIDELITY):
        return None
    return dict(confidence=0.45, band="LOW", why=f"Corrected since: a later run replaced the number in the alert, and the report now shows what the day's rows give on the copy. "
                                                 f"There is no ledger to confirm it [{e}]")


def _nothing_unusual(case: Case, untried: list[Suspect]) -> dict | None:
    undone = [s for s in case.suspects.values() if s.kind == "change" and s.says("T5") == CLEARED]
    on_the_page = [s for s in untried if case.target_jobs(s) == [case.node] and not case.b.jobs[case.node].get("outputs")]
    if len(on_the_page) < len(untried):
        return None
    e = case.b.cite("metric", dict(day=case.day, now=round(case.current, 2), usual_level=round(case.expected, 2), tables_unlike_other_days=0, changes_undone_on_the_copy=len(undone)))
    rests = [f"Undoing {len(undone)} change{'s' * (len(undone) != 1)} on the copy does not move it. " if undone else "",
             f"{listed(s.id for s in on_the_page)} only touched the page that shows the number and could not be tried: if the page differs from its table, start there. " if on_the_page else ""]
    return dict(confidence=0.45, band="LOW", outcome="NOTHING_TO_COMPARE", verdict="INSUFFICIENT_EVIDENCE",  # report 7: no ledger is not "all is well"
                severity=dict(level="UNKNOWN", reason="no ledger to hold the number against"), why=f"Nothing to compare with, and no fault found: every job ran, and the number and every table on the way to it look like other days. {''.join(rests)}"
                                                 f"There is no ledger, so a small fault inside the usual range is not ruled out [{e}]")


def _reports_a_fault(case: Case) -> bool:
    """The alert says that something is wrong or missing, by its kind or in words nobody here has checked."""
    kind = case.alert.get("kind")
    return case.known_wrong or kind in ("freshness", "failure") or (kind == "other" and bool(case.alert.get("summary") or case.alert.get("description")))


def _new_and_untried(case: Case) -> list[Suspect]:
    """Changes that nothing cleared, that could not be undone on the copy, and that no whole earlier day ran with."""
    days: dict[str, list[str]] = {}
    for r in case.b.runs:
        if r["day"] < case.day and r["start"]:
            days.setdefault(r["day"], []).append(str(r["start"]))
    return [s for s in case.suspects.values() if s.kind == "change" and s.verdict != CLEARED and s.says("T5") != CLEARED and not any(min(starts) > s.at for starts in days.values())]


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

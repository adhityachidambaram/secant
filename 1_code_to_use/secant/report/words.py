"""The words for what a package holds as codes, numbers and times. They are the console's words (frontend/src/lib/words.ts); tests/test_web.py compares the two."""
from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime

from secant_court.say import listed, name

VERDICT = dict(ROOT_CAUSE="Cause proven", LIKELY_CAUSE="Most likely cause, not proven", INSUFFICIENT_EVIDENCE="Not enough evidence to name a cause",
               FALSE_ALARM="False alarm", NOT_RUN="Nothing could be tested")
BAND = dict(HIGH="high confidence", MEDIUM="medium confidence", LOW="low confidence")
DOUBTS = ("REPORT_AND_LEDGER_DISAGREE", "LEDGER_MAY_REPEAT_THE_REPORT", "TOTAL_AGREES_PARTS_DO_NOT", "NOTHING_TO_COMPARE", "ONLY_AN_ALERT")
SEVERITY = dict(CRITICAL="Critical", HIGH="High severity", MEDIUM="Medium severity", LOW="Low severity", INFO="No impact")
SUSPECT = dict(CONFIRMED="Cause", PLAUSIBLE="Possible", OPEN="Open", UNPLACED="Not on the map", NOT_TESTABLE="Could not be settled", SYMPTOM="Downstream", CLEARED="Ruled out")
OUTCOME = dict(SUPPORTS="speaks against it", CLEARED="rules it out", NOT_TESTABLE="could not tell", SYMPTOM="downstream of the fault")
RECORD = dict(change="A change", run="A run", metric="A measurement", replay="A replay on the copy", lineage="What a job wrote", order="The order of two runs",
              census="Who shares it", contract="The metric's definition", telemetry="Readings")
DECISION = dict(approve="Approved", reject="Rejected", send_back="Sent back")
TESTS = dict(
    T1="Did it happen before the alert?", T2="Does it feed the report?", T3="Does what it writes look unusual that day?", T3n="Is the error new?",
    T4="Do other jobs that share it fail the same way?", LINK="Does the change name what the error names?", T5="Does the number come back when it is undone on the copy?",
    T8="Does the number come back when what it wrote is repaired?", T9="Was its table read before it was written?", T7="Was it handed bad data by a step before it?",
    T7u="Were its inputs normal while its output was not?", T7c="Is it the first step whose output was off?", T10="Did its own measurements move before the first failure?",
    T1h="Did healthy runs follow it?", T6="Does it match a past incident?")
NAMED = ("ROOT_CAUSE", "LIKELY_CAUSE")
_MARKS = re.compile(r"^Court: |\s*\[E\d+(?:, ?E\d+)*\]")


def standing(court: dict, suspect: str, verdict: str) -> str:
    """What the table of suspects says about one of them. The answer as a whole decides what its first name may be called."""
    lead = court.get("band") == "LOW"
    if suspect == court.get("root"):
        return "Best lead" if lead else "Most likely" if court.get("verdict") == "LIKELY_CAUSE" else "Cause"
    if verdict == "CONFIRMED":
        return "Possible" if lead else "Cause"
    return "Needed as well" if suspect in (court.get("causes") or []) else SUSPECT.get(verdict, verdict)


_STRONGEST = ("T5", "T8", "T9", "LINK", "T4", "T10", "T7c", "T7u", "T3n", "T7", "T3", "T1h", "T2", "T1", "T6")
_SPOKE = dict(CLEARED="CLEARED", SYMPTOM="SYMPTOM", NOT_TESTABLE="NOT_TESTABLE", UNPLACED="NOT_TESTABLE")


def why(suspect: dict) -> str:
    """One sentence for a suspect's standing, taken from the strongest test that decided it."""
    verdict, tests, reasons = suspect.get("verdict"), suspect.get("tests") or {}, suspect.get("reasons") or {}
    if suspect.get("explained_by"):
        return f"A result of {suspect['explained_by']}, not a cause of its own"
    spoke = next((reasons[t] for t in _STRONGEST if tests.get(t) == _SPOKE.get(verdict, "SUPPORTS") and reasons.get(t)), "")
    start = dict(CONFIRMED="The cause", PLAUSIBLE="Possible, not shown", OPEN="Still open", UNPLACED="Not on the lineage map", NOT_TESTABLE="Could not be settled", SYMPTOM="A result of another fault", CLEARED="Ruled out").get(verdict, "Not judged")
    return f"{start}: {spoke}" if spoke else start


def finding(verdict: str, band: str) -> str:
    """How sure the answer may sound. Below medium confidence a named cause is a lead, whatever a single test said about it."""
    if verdict in NAMED and band == "LOW":
        return "Not settled, a lead only"
    if verdict == "FALSE_ALARM" and band == "LOW":
        return "No fault found, not proven"
    return "Cause found" if verdict == "ROOT_CAUSE" and band != "HIGH" else VERDICT.get(verdict, verdict)


def chance(p: float) -> str:
    """What was measured on a few hundred cases never honestly reads 0 or 100."""
    return "over 99%" if p >= 0.995 else "under 1%" if p < 0.005 else f"{round(100 * p)}%"


def amount(value: float | None) -> str:
    return "none" if value is None else f"{int(value):,}" if float(value).is_integer() else f"{value:,.2f}"


def some(names: list[str], most: int) -> str:
    """A long list of names ends in how many more there are."""
    return listed(names) if len(names) <= most else listed([*names[:most], f"{len(names) - most:,} more"])


def count(n: int, one: str) -> str:
    return f"{n:,} {one}{'' if n == 1 else 's'}"


def sentence(text: str | None) -> str:
    """Starts with a capital letter, but never touches a name such as raw_orders."""
    text = text or ""
    return text[:1].upper() + text[1:] if re.match(r"[a-z]+(?![\w:./-])", text) else text


def moment(at: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(at or "").replace(tzinfo=None)
    except ValueError:
        return None


def day(at: str | None) -> str:
    when = moment(at)
    return f"{when.day} {when:%B %Y}" if when else at or ""


def clock(at: str | None) -> str:
    when = moment(at)
    return f"{when.day} {when:%b, %H:%M}" if when else at or ""


def apart(at: str | None, alert: str | None) -> str:
    """'3 hours before the alert', with times as the platform wrote them."""
    if (when := moment(at)) is None or (fired := moment(alert)) is None or not (minutes := round((fired - when).total_seconds() / 60)):
        return ""
    size = abs(minutes)
    text = count(round(size / 1440), "day") if size >= 2880 else count(round(size / 60), "hour") if size >= 60 else count(size, "minute")
    return f"{text} {'before' if minutes > 0 else 'after'} the alert"


def kind(domain: str | None) -> str:
    """The class of the failure without its number, or nothing when no playbook knows it."""
    return "" if not domain or domain.startswith("unclassified") else re.sub(r"^\d+ ", "", domain)


def metric(called: str) -> str:
    return sentence(called.split(":")[-1].replace("_", " "))


class Names:
    """What to call each suspect. A commit that touched several files is told apart by the file."""

    def __init__(self, changes: dict[str, dict], suspects: Iterable[str] = ()) -> None:
        self.changes, self.ids = changes, sorted({*changes, *suspects}, key=len, reverse=True)

    def of(self, suspect: str) -> str:
        change = self.changes.get(suspect) or {}
        if not change.get("commit"):
            return name(suspect)
        several = sum(c.get("commit") == change["commit"] for c in self.changes.values()) > 1
        return f"commit {change['commit'][:10]}" + (f" in {change.get('file') or change['target']}" if several else "")

    def full(self, suspect: str, summary: str = "") -> str:
        """What it did and where, with the id at the end: a name a reader can work with."""
        change = self.changes.get(suspect) or {}
        said = " ".join(str(summary or change.get("summary") or "").split())
        said = said if len(said) <= 80 else f"{said[:77].rstrip()}..."
        where = f", {change['target']}" if change.get("target") and str(change["target"]) not in said else ""
        return f"{sentence(said)} ({self.of(suspect)}{where})" if change and said else sentence(self.of(suspect))

    def all(self, suspects: Iterable[str]) -> str:
        return listed(self.of(s) for s in suspects)

    def say(self, text: str | None) -> str:
        """The engine's sentences carry ids and evidence marks. The page cites with links and names a suspect the same way everywhere."""
        text = _MARKS.sub("", str(text or ""))
        for suspect in self.ids:
            text = text.replace(suspect, self.of(suspect)).replace(suspect.replace(":", " ", 1), self.of(suspect))
        return sentence(text)


__all__ = ["BAND", "DECISION", "NAMED", "Names", "OUTCOME", "RECORD", "SEVERITY", "SUSPECT", "TESTS", "VERDICT", "amount", "apart", "chance", "clock", "count", "day", "finding", "kind", "listed", "metric", "moment", "why", "sentence", "standing"]

"""Weigh what is left standing: one leading cause, a confidence earned from tests, and every cap that holds it down.

Nothing here is a model's opinion. Confidence starts low, rises with each strong independent test, and is capped whenever evidence
is missing, a rival is still open, or the only tie between change and fault is a reading of two texts."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import concerns
from .case import NOT_TESTABLE, SUPPORTS, Case, Suspect
from .explain import Reach
from .repair import AMBIGUOUS, PARTIAL, RESTORED, acts_on
from .say import listed, num

HIGH, MEDIUM = 0.75, 0.5
START, PER_STRONG, PER_WEAK, SECOND_CAUSE = 0.35, 0.2, 0.05, 0.25
LEAD, TIED_LEAD, NO_LEAD = 0.55, 0.35, 0.3
BELOW_MEDIUM, NOT_CLOSED, MODEL_LINK = 0.45, 0.7, 0.65
LEDGER, MECHANISM, REACH = "independent reference", "a recorded mechanism", "what "
_DID_NOT_RUN = ("does not run", "failed", "budget", "did not run")


@dataclass
class Finding:
    verdict: str
    root: Suspect | None
    confidence: float
    other_causes: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    caps: list[dict] = field(default_factory=list)
    open_reasons: list[str] = field(default_factory=list)

    @property
    def band(self) -> str:
        return "HIGH" if self.confidence >= HIGH else "MEDIUM" if self.confidence >= MEDIUM else "LOW"

    def cap(self, limit: float, why: str) -> None:
        if self.confidence > limit:
            self.confidence = limit
            self.caps.append(dict(limit=limit, why=why))


def _closeness(case: Case, s: Suspect) -> int:
    return min((case.b.depth(j) for j in case.target_jobs(s)), default=99)


def _missing_sources(case: Case) -> list[str]:
    b = case.b
    absent = [name for name, there in (("data-quality metrics", b.metrics), ("change history", b.changes), ("logs", b.logs)) if not there]
    return absent if case.has_ledger else [*absent, f"{LEDGER} for the expected value (ledger)"]


def decide(case: Case) -> Finding:
    finding = _pick(case)
    finding.missing = _missing_sources(case) + finding.missing
    if not case.court:
        finding.confidence = 0.8 if finding.verdict == "ROOT_CAUSE" else 0.5
        return finding
    _cap(case, finding)
    finding.confidence = round(max(0.05, min(finding.confidence, 0.95)), 2)
    return finding


def _pick(case: Case) -> Finding:
    """The most upstream confirmed cause; else the best-supported lead; else the least refuted suspect, named but not believed."""
    proposed = case.proposed
    confirmed = sorted(case.by_verdict("CONFIRMED"), key=lambda s: (s.cid not in proposed, s.kind == "rule", _closeness(case, s), -s.strong, s.kind != "change"))
    if confirmed:
        s = confirmed[0]
        proven = _proven_together(case)
        earned = START + PER_STRONG * min(s.strong + (s.id in proven), 2) + PER_WEAK * min(s.support - s.strong, 2)
        rivals = [o for o in confirmed if o.id not in proven] if s.id in proven else confirmed[1:]
        return Finding("ROOT_CAUSE", s, earned - (SECOND_CAUSE if rivals else 0), [o.id for o in confirmed[1:]])
    leads = sorted([*case.by_verdict("PLAUSIBLE"), *_measured(case)], key=lambda s: (
        s.turn is None, s.turn or 0, SUPPORTS not in (s.says("T5"), s.says("T8")), -s.has_mechanism, -s.bond, s.opposed, not _damaged(s), -s.moves_total, -_belief(case, s), *_unannounced(case, s),
        s.cid not in proposed, "T7u" not in s.tests, -s.strong, -s.support))
    if leads and (hidden := _behind_a_void_replay(case, leads[0])):
        finding = Finding("LIKELY_CAUSE", hidden, LEAD)
        finding.cap(BELOW_MEDIUM, "it could not be taken out on the copy, and nothing that could be explains half of the gap: a lead, not a cause")
        return finding
    if leads:
        s = leads[0]
        tied = len(leads) > 1 and (leads[1].strong, leads[1].support) == (s.strong, s.support)
        finding = Finding("LIKELY_CAUSE", s, TIED_LEAD if tied else LEAD)
        if case.court and s.kind == "change" and not s.has_mechanism:
            finding.cap(BELOW_MEDIUM, f"{_why_only_a_lead(case, s)}: a lead, not a cause")
        return finding
    # words that turned out to be no link, such as a quoted error, are the weakest reason of all to be named
    alive = sorted(case.by_verdict("OPEN", "NOT_TESTABLE", "SYMPTOM"), key=lambda s: (s.says("LINK") == NOT_TESTABLE, -s.support, _closeness(case, s)))
    return Finding("INSUFFICIENT_EVIDENCE", alive[0] if alive else None, NO_LEAD)


def _behind_a_void_replay(case: Case, lead: Suspect) -> Suspect | None:
    """The one edit on the way to the report whose replay could not be run, when the best lead was measured on the copy and closes less than half of the
    gap. What was measured and found too small is a worse answer than what could not be measured. With two such edits nothing tells them apart."""
    key = case.undo_of.get(lead.id)
    if not case.has_ledger or case.worlds is None or key not in case.worlds.loud or lead.kind != "change" or lead.has_mechanism:
        return None
    left = case.worlds.miss(case.worlds.total(((key, case.worlds.loud[key][0]),)))
    void = [s for s in case.by_verdict("NOT_TESTABLE") if s.kind == "change" and s.sub == "sql" and s.id not in case.undo_of and s.says("T2") == SUPPORTS and s.says("T1") == SUPPORTS
            and s.says("T5") == NOT_TESTABLE and "T1h" not in s.tests]
    return void[0] if len(void) == 1 and left > 0.5 * case.worlds.miss(case.now) else None


def _belief(case: Case, s: Suspect) -> float:
    """Several leads move the total and none is settled: the one that the likeliest repairs need comes first. In tenths, so that a hair's breadth decides nothing."""
    key = case.undo_of.get(s.id)
    return round(case.worlds.support(key), 1) if case.has_ledger and case.worlds is not None and key in case.worlds.loud else 0.0


def _damaged(s: Suspect) -> bool:
    """No undo of it could be tried (a later step stopped the replay), but what it wrote looks different from healthy days. That seen damage is
    then all there is to weigh, and it comes before a rival whose undo moves the total without telling fault from decision."""
    outcome, why = s.tests.get("T3", ("", ""))
    return outcome == SUPPORTS and "feeds the mismatched metric" not in why and "T5" not in s.tests and "T8" not in s.tests


def _measured(case: Case) -> list[Suspect]:
    """The alert says the number is wrong, no ledger says by how much, and undoing these changes on the copy moves it: they come before what merely sits nearby."""
    return [s for s in case.by_verdict("NOT_TESTABLE") if s.kind == "change" and s.moves_total] if case.known_wrong and not case.has_ledger else []


def _unannounced(case: Case, s: Suspect) -> tuple[int, bool]:
    """Without a ledger nothing tells a fault from a decision. A change that promised to alter nothing and moves the total comes first, one that announced it last."""
    if case.has_ledger or not s.moves_total or s.kind != "change":
        return 0, False
    return concerns.surprise(s.summary), case.repair is None or case.undo_of.get(s.id) not in case.repair.members


def _why_only_a_lead(case: Case, s: Suspect) -> str:
    if not s.moves_total:
        return f"right place and time, but {'a single shared word' if s.bond else 'nothing'} ties it to the fault"
    return f"undoing it moves the number, but {'does not explain the gap' if case.has_ledger else 'without a ledger nothing says which of the two numbers is right'}"


def _proven_together(case: Case) -> set[str]:
    """Recorded changes whose exact undo restores the ledger, each of them needed. Two of them are two causes, not two candidates."""
    if not case.repair or case.repair.status != RESTORED or not case.has_ledger:
        return set()
    needed = {s.id for s in case.suspects.values() if s.says("T5") == SUPPORTS and case.undo_of.get(s.id) in case.repair.members}
    loaders = {s.id: tables for s in case.suspects.values() if s.says("T8") == SUPPORTS and (tables := set(acts_on(case, s)) & set(case.repair.members))}
    whole = {case.undo_of[sid] for sid in needed}.union(*loaders.values()) == set(case.repair.members)  # a damaged table that was put right to the row belongs to the proof like an undone edit
    return needed | set(loaders) if whole and case.worlds.best_is_exact else set()


def _cap(case: Case, finding: Finding) -> None:
    root, settled = finding.root, case.model_may_settle and finding.root is not None and finding.root.cid in case.proposed
    unplaced = [s.id for s in case.by_verdict("UNPLACED") if s is not root]
    if root and unplaced and root.says("T5") != SUPPORTS and not settled:
        finding.cap(BELOW_MEDIUM, "another recorded change could still be the cause, and nothing here has weighed it")
        finding.missing.append(f"{REACH}{listed(unplaced[:5])} could reach: outside the lineage map and not ruled out")
    if root and root.turn is not None and not case.target_jobs(root):
        finding.missing.append(f"{REACH}{root.id} could reach: it is outside the lineage map, so only its time and its subject point to it")
    untested = [s.id for s in case.by_verdict("NOT_TESTABLE") if s.kind == "change" and s.sub == "sql" and s.says("T2") == SUPPORTS and "T1h" not in s.tests]
    # that usual rows in its table bring the usual number back is an estimate: it can't outweigh an edit before that job which nobody could try
    guessed = root is not None and root.kind == "job" and root.says("T5") != SUPPORTS and case.worlds is not None and not case.worlds.best_is_exact and any(
        case.b.ancestors(root.target) & set(case.target_jobs(case.suspects[u])) for u in untested)
    if root and untested and not root.has_mechanism and (guessed or SUPPORTS not in (root.says("T5"), root.says("T8"))):
        finding.cap(BELOW_MEDIUM, "a recorded edit of a query could not be replayed, so it is still in the running")
        finding.missing.append(f"{REACH}{listed(untested[:5])} did to the number: its query cannot be repeated on a copy")
    if root and root.model_link:
        rival = any(s is not root and s.kind == "change" and s.verdict in ("CONFIRMED", "PLAUSIBLE") and s.says("LINK") == SUPPORTS
                    for s in case.suspects.values())
        if rival:
            finding.cap(BELOW_MEDIUM, "matching words point at another change: two readings disagree, so neither settles it")
        finding.cap(MODEL_LINK if case.model_may_settle else BELOW_MEDIUM, "a model's reading of two texts is a lead; it never proves a cause")
        finding.missing.append(f"{MECHANISM}: a model, not matching evidence, tied this change to the error")
    if root and _only_an_unusual_day(case, root):
        finding.cap(BELOW_MEDIUM, "without a ledger, a table that looks different from other days can be real business")
    if root and root.id in case.time_conflict:
        finding.cap(BELOW_MEDIUM, case.time_conflict[root.id])
    if root and case.ledger_doubt:
        finding.cap(BELOW_MEDIUM, case.ledger_doubt)
    if any(not m.startswith((LEDGER, MECHANISM, REACH)) for m in finding.missing):
        finding.cap(BELOW_MEDIUM, "a whole evidence source is missing")
    elif any(m.startswith(LEDGER) for m in finding.missing):
        finding.cap(NOT_CLOSED, "without a ledger a cause can be shown, but not at HIGH")


def _only_an_unusual_day(case: Case, root: Suspect) -> bool:
    """All that speaks against this job is that usual rows in its table bring the usual total back, and nobody outside confirms that the day was wrong."""
    if case.has_ledger or root.kind != "job":
        return False
    speaks = {test for test, (outcome, _) in root.tests.items() if outcome == SUPPORTS}
    return speaks <= {"T1", "T2", "T3", "T7c"} or (speaks <= {"T1", "T2", "T8"} and case.worlds is not None and not case.worlds.best_is_exact)


def close(case: Case, finding: Finding, reach: dict[str, Reach], claims: list[dict]) -> None:
    """HIGH is allowed only when the investigation is closed: no rival left, no blind spot on the path, every claim verified."""
    b, root, reasons = case.b, finding.root, finding.open_reasons
    # with every part of the gap accounted for exactly, a reference table that has no days needs no comparison with other days
    explained = case.has_ledger and case.repair is not None and case.repair.status == RESTORED and case.worlds.best_is_exact
    if blind := sorted(t for j in case.path for t in b.jobs[j]["outputs"] if ":" not in t and t not in b.metrics and not (explained and b.has_no_days(t))):
        reasons.append(f"no measurements of {listed(blind[:4])}, on the way to the report")
    rivals = [s.id for s in case.suspects.values() if s is not root and s.verdict in ("OPEN", "PLAUSIBLE") and not (explained and s.says("T8") == SUPPORTS) and s.says("T2") == SUPPORTS and s.says("T1") == SUPPORTS]
    if rivals:
        reasons.append(f"not ruled out: {listed(rivals[:4])}")
    if root and root.id in reach and not reach[root.id].named:
        reasons.append("the failing jobs share this dependency, but no error names it")
    reasons += _replay_limits(case, root)
    if case.moved_on and (not root or root.says("T5") != SUPPORTS):
        reasons.append(f"the copy has changed since that night, so an edit up to {listed(case.moved_on)} can't be tried on it: neither proven nor cleared")
    if case.no_longer is not None:
        reasons.append(f"the copy is no longer as it was that night: run again it gives {num(case.no_longer)}, and the report showed {num(case.shown)}. "
                       "Rows, rates or a table have changed since, so no replay on it proves a change guilty or clears one")
    if any(c["status"] == "UNVERIFIED" for c in claims):
        reasons.append("a claim could not be verified against evidence")
    if b.ctx.over_budget:
        reasons.append("query budget reached before every test ran")
    if reasons:
        finding.cap(NOT_CLOSED, "the investigation is not closed")


def _replay_limits(case: Case, root: Suspect | None) -> list[str]:
    """What the undo test leaves open for this cause."""
    outcome, why = root.tests.get("T5", ("", "")) if root else ("", "")
    out = []
    if outcome == SUPPORTS and case.repair and case.repair.status == PARTIAL:
        out.append("undoing the tested changes does not restore the ledger, so part of the gap has another cause")
    if outcome == SUPPORTS and (still := _still_open(case)):
        out.append(still)
    if outcome == SUPPORTS and case.unreproducible:
        out.append(f"the query that ran cannot be repeated ({case.unreproducible}), so its own number was never reproduced")
    if "refused" in why:
        out.append("undoing it would write to a system, so it was never replayed")
    return out


def _still_open(case: Case) -> str | None:
    """Overdrive gap 3: more faults at once than the one number of the ledger can tell apart. Say who is named, what that explains and what it does not."""
    worlds, named = case.worlds, {key for sid, key in case.undo_of.items() if case.suspects[sid].verdict == "CONFIRMED"}
    if case.now is None or not case.has_ledger or not case.repair or case.repair.status != AMBIGUOUS:
        return None
    sure = tuple((k, ways[0]) for k, ways in worlds.loud.items() if k in named)
    value = worlds.total(sure) if sure else None
    if value is None or worlds.restores(sure):
        return None
    others = [k for k in case.repair.undecided if k not in named]
    return (f"{listed(sorted(named))} {'is' if len(named) == 1 else 'are'} named and bring{'s' * (len(named) == 1)} the total from {num(case.now)} to {num(value)}, against {num(case.expected)} in {case.truth}. "
            f"The other {num(abs(case.expected - value))} is still open" + (f": more than one mix of {listed(others[:8])} would explain it" if others else ""))


def tests_that_did_not_run(case: Case) -> list[str]:
    """A source that could not be read is missing evidence, never "healthy"."""
    return sorted({f"{s.id} {test}: {why}" for s in case.suspects.values() for test, (outcome, why) in s.tests.items()
                   if outcome == "NOT_TESTABLE" and any(w in why for w in _DID_NOT_RUN)})

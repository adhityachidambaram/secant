"""The Court: counterfactual falsification for data incidents. Every suspect faces the same tests, and only a deterministic
read-only test can convict. Read-only by construction: the snapshot is attached READ_ONLY and nothing outside the bundle is written."""
from __future__ import annotations

import hashlib
import platform
import re
import time
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

import duckdb

from guardrails.redactor import SemanticRedactor

from . import belief, claims, observe, package, signs
from .books import BOOKS, FALLBACK_DOMAIN, PLAYBOOK_DIR
from .bundle import Bundle
from .case import SUPPORTS, Case
from .census import take_census
from .context import BUDGET_SECONDS, RunContext
from .decide import Finding, close, decide, tests_that_did_not_run
from .explain import explain
from .next_step import next_checks, uncertainty
from .remedy import needed_causes
from .repair import attribute, taken_out
from .say import name
from .trial import Trial
from .verify import plan_checks
from .paths import calls_between
from .where import look, only_telemetry

VERSION = "1.0.0"
EVIDENCE_ID = re.compile(r"\[(E\d+)\]")
_ROOT = Path(__file__).resolve().parent.parent
_FILES_READ = 9


@lru_cache(maxsize=1)
def _fingerprint() -> str:
    """One hash over the engine, the guard rails and the playbooks: two runs with the same hash ran the same code, whatever line endings a checkout has."""
    digest = hashlib.sha256()
    files = [*(_ROOT / "secant_court").glob("*.py"), belief.FILE, signs.FILE, *(_ROOT / "guardrails").glob("*.py"), *(_ROOT / "config").glob("*.yaml"), *PLAYBOOK_DIR.glob("*.yaml")]
    for file in sorted(files):
        digest.update(file.name.encode() + file.read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()[:16]


def run_info(model_links: bool = False) -> dict:
    """Everything a reader needs to run this again and compare."""
    model = ("a model proposed change-to-error links, tested here and declared in usage.json" if model_links
             else "none (deterministic); a model, if added, is declared in usage.json")
    return dict(version=VERSION, code_config_sha256=_fingerprint(), playbooks=len(BOOKS.all()), model=model, seed="not used (no randomness)",
                python=platform.python_version(), duckdb=duckdb.__version__, budget_seconds=BUDGET_SECONDS)


def investigate(path: str | Path, court: bool = True, disable: frozenset = frozenset(), proposed: dict | None = None, model_may_settle: bool = False,
                redactor: SemanticRedactor | None = None, listen: Callable[[dict], None] | None = None) -> dict:
    """disable: names of tests switched off for the ablation study. LEDGER takes the independent number away.
    proposed: {change id: [error signatures]} a model thinks belong together. A proposal only stands in for the shared-word check;
    timing, reach, healthy output and every other test still apply. It only reorders leads at LOW, unless model_may_settle lets it reach MEDIUM."""
    started = time.perf_counter()
    with Bundle(path, redactor, RunContext(listen=listen)) as b:
        b.ctx.make_room_for(len(b.metrics))
        if "LEDGER" in disable:
            b.forget_the_ledger()
        case = Case(b, court, disable, proposed, model_may_settle)
        observe.find_reference(case)
        b.ctx.tell("observe", alert=case.alert["id"], node=case.node)
        quiet = observe.false_alarm(case)
        by_place = only_telemetry(case)
        pkg = _no_incident(case, quiet) if quiet else _point_to_the_place(case) if by_place else _hold_court(case)
        pkg.update(dict(calibrated_p=None, suspect_set=None) if by_place else belief.weigh(pkg), run=run_info(bool(proposed)), usage=_usage(b),
                   write_attempts=list(b.ctx.write_attempts), seconds=round(time.perf_counter() - started, 3))
        if DEPENDENCIES and (b.spans or b.logs or b.telemetry is not None):  # gap 5: who asks whom, each link marked by how sure it is
            from . import deps
            from .paths import moment
            a = case.alert
            try:
                pkg["dependencies"] = deps.dependency_map(b, moment(str(a.get("started_at") or a["fired_at"])) - (0 if a.get("started_at") else 1800))
            except Exception as why:  # the map is an aid to the reader; it never stops an answer
                pkg["dependencies"] = dict(links=[], unknown_pairs=None, note=f"not drawn: {type(why).__name__}")
        pkg["within_budget"] = pkg["seconds"] <= BUDGET_SECONDS
        b.ctx.tell("verdict", verdict=pkg["verdict"], root=pkg["root"], band=pkg["band"], causes=pkg.get("causes") or [])
        return pkg


def _usage(b: Bundle) -> dict:
    return dict(model_calls=0, tokens=0, read_queries=b.ctx.queries, scan_queries=b.scan_queries, bundle_files_read=_FILES_READ, replays=b.ctx.replays,
                tool_calls=b.ctx.queries + b.scan_queries + _FILES_READ, duplicate_queries_skipped=b.ctx.repeats, replays_stopped=b.ctx.stopped)


def _header(case: Case) -> dict:
    a = case.alert
    about = dict(day=case.day, report=case.node, metric=a.get("metric"), reported=a.get("observed"), kind=a["kind"], alerted_at=a["fired_at"])
    return dict(alert=a["id"], incident=about, injection_flags=case.b.flags, secrets_masked=case.b.masked,
                reference=dict(kind=case.reference, value=case.expected, within=round(case.allowed, 5)), replay_scope=package.REPLAY_SCOPE)


def _dismissed(case: Case) -> dict:
    """What a package says when there is no incident. Nothing in it may still point at a cause."""
    return dict(outcome="NO_CORRUPTION_FOUND", verdict="FALSE_ALARM", severity=dict(level="NONE", reason=f"no discrepancy against the {case.truth}"), **no_cause())


def no_cause() -> dict:
    return dict(root=None, root_summary=None, entry_point=None, claims=[], causal_chain=[], blast_radius=[], first_affected=None, others_confirmed=[], others_plausible=[],
                rebuild=[], causes=[], attribution=None, repair=None, uncertainty_bits=None, next_checks=[], verification=[], domain=FALLBACK_DOMAIN, draft_playbook=None)


def _no_incident(case: Case, closing: dict) -> dict:
    steps, head = package.trace_of(case, [])
    pkg = dict(_header(case), **_dismissed(case), **closing, suspects={}, hypotheses={}, evidence=claims.taint(case.b.evidence), timeline=package.timeline(case), missing_evidence=[],
               confidence_caps=[], closure=dict(passed=True, reasons=[]), tool_failures=[], loops=[], trace=steps, trace_head=head)
    return pkg | dict(claims=[claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)])


def _hold_court(case: Case) -> dict:
    b, odd = case.b, observe.spike_with_an_odd_table(case)
    take_census(case)
    Trial(case).run()
    reach = explain(case)
    finding = decide(case)
    b.ctx.tell("weighed", verdict=finding.verdict)
    attribution = attribute(case)
    pkg = _assemble(case, finding, reach, attribution)
    if odd and not any(s.says("T5") == SUPPORTS for s in case.suspects.values()):
        _real_business(case, pkg, odd)
    elif closing := observe.nothing_left(case):
        _dismiss(case, pkg, closing)
    if ALERT_ALONE and pkg.get("root") and _alert_alone(case):
        _nothing_behind_the_alert(case, pkg)
    if _only_the_page(case, pkg):
        _nothing_to_compare(case, pkg)
    proved = any(x.says("T5") == SUPPORTS for x in case.suspects.values()) or bool(case.bad_runs)
    if (case.parts or case.lone_witness) and (pkg.get("verdict") == "FALSE_ALARM" or not pkg.get("root") or not proved):
        _total_alone(case, pkg)  # review S2: a doubt from the parts alone names nothing; only proof (rows twice, a part made up) names the table
    if case.ledger_strong and pkg.get("verdict") != "FALSE_ALARM" and not any(s.says("T5") == SUPPORTS for s in case.suspects.values()):
        _cannot_tell(case, pkg)  # nothing undone on a copy brings the report to the ledger, and the ledger may be unfinished: which is wrong is open
    return pkg


ALERT_ALONE = True
DEPENDENCIES = True


def _alert_alone(case: Case) -> bool:
    """Reports 6 and 8: an alert and a map of who calls whom, and nothing that happened: no run, row, reading, request, log line or change."""
    b = case.b
    dated = b.has_snapshot and any(b.day_column(t, case.day) for t in b.tables())  # a table of rows for the day, not a map read in as a table
    return not (b.runs or dated or b.logs or b.changes or b.spans or any(b.metrics.values()) or (b.telemetry is not None and b.telemetry.series) or b.ledger)


def _nothing_behind_the_alert(case: Case, pkg: dict) -> None:
    claims.taint(case.b.evidence)
    pkg.update(no_cause(), outcome="ONLY_AN_ALERT", verdict="INSUFFICIENT_EVIDENCE", band="LOW", confidence=0.2,
               severity=dict(level="UNKNOWN", reason="only an alert and a map; nothing that happened"),
               next_checks=[_check(f"Collect the logs, readings or runs of {case.node} and its neighbours around the alert.", "the place can be judged", "nothing can be said beyond the alert")],
               why=f"Not enough evidence: there is only the alert on {case.node} and a map of who depends on whom. The alert says where trouble was seen, not where it began.")
    pkg["claims"] = [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)]


def _only_the_page(case: Case, pkg: dict) -> bool:
    """Report 7: no ledger, the number within its own usual range, nothing failed, and the one lead is that the page showing it looks unusual."""
    root = (pkg.get("suspects") or {}).get(pkg.get("root") or "") or {}
    tests = {t for t, x in (root.get("tests") or {}).items() if (x[0] if isinstance(x, (list, tuple)) else x) == SUPPORTS}
    return (NOTHING_TO_COMPARE and not case.has_ledger and case.matches_reference and not case.bad_runs and not case.parts and not case.lone_witness
            and pkg.get("root") == f"job:{case.node}" and pkg.get("band") == "LOW" and tests == {"T7c"})


def _nothing_to_compare(case: Case, pkg: dict) -> None:
    lead = pkg.get("root")
    claims.taint(case.b.evidence)
    pkg.update(no_cause(), outcome="NOTHING_TO_COMPARE", verdict="INSUFFICIENT_EVIDENCE", band="LOW", confidence=0.3,
               severity=dict(level="UNKNOWN", reason="no ledger to hold the number against"),
               next_checks=[_check(f"Compare the page that {lead} writes with the table it reads.", "the page is where the number went wrong", "the page shows its table as it is"),
                            _check("Find an independent total for the day: a ledger, or a count at the source.", "the number can be judged against it", "the day can't be judged")],
               why=f"Nothing to compare with: there is no ledger, the number is within its own usual range ({case.reference}), and nothing failed. "
                   f"The page that shows it looks unusual, which alone doesn't show a fault.")
    pkg["claims"] = [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)]


def _total_alone(case: Case, pkg: dict) -> None:
    """Report 7: the total agrees with the ledger, but its parts don't, or the ledger only repeats a report far from its past. Never "all is well"."""
    claims.taint(case.b.evidence)
    writers = case.b.producers(case.parts_table) if case.parts_table and case.parts_hard else []
    root = (f"job:{writers[0]}" if len(writers) == 1 else f"table:{case.parts_table}") if case.parts_table and case.parts_hard else None
    found = case.parts or case.lone_witness
    second = case.parts_second if root else None
    writers2 = case.b.producers(second) if second else []
    also = (f"job:{writers2[0]}" if len(writers2) == 1 else f"table:{second}") if second else None
    pkg.update(no_cause(), outcome="TOTAL_AGREES_PARTS_DO_NOT" if case.parts else "LEDGER_MAY_REPEAT_THE_REPORT", band="LOW", confidence=0.35 if root else 0.3,
               verdict="LIKELY_CAUSE" if root else "INSUFFICIENT_EVIDENCE", root=root,
               root_summary=f"{root} wrote {case.parts_table}, whose rows for the day don't add up to an honest day" if root else None,
               severity=dict(level="SEV2" if root else "UNKNOWN", reason=found),
               others_plausible=[also] if also else [],
               next_checks=[_check(f"Check the rows that came into {case.parts_table} today." if case.parts_table else "Check where the ledger's number comes from.",
                                   "the fault is found there", "the report may be right after all"),
                            *([_check(f"Check today's numbers in {second} against the day before.", "the second fault is found there",
                                      "the total was kept by something else; look again")] if second else [])],
               why=(("The total agrees with the ledger, but its parts don't: " if case.parts else "The ledger agrees, but that doesn't settle it: ") + found
                    + (f". Two faults that hide each other: {root} and {also}; both need fixing" if also else "")
                    + ("" if root else ". That can be an honest day; nothing here shows a fault, so I can't confirm the number either way")))
    pkg["claims"] = [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)]


NOTHING_TO_COMPARE = True


def _check(check: str, yes: str, no: str) -> dict:
    """A next check in the shape every reader of the package expects (report 8: a bare sentence stopped the approval page)."""
    return dict(check=check, if_yes=yes, if_no=no, bits=1.0)


def _cannot_tell(case: Case, pkg: dict) -> None:
    """Report and ledger disagree and the evidence does not settle which is wrong. Not "no incident", and no cause."""
    claims.taint(case.b.evidence)
    pkg.update(no_cause(), outcome="REPORT_AND_LEDGER_DISAGREE", verdict="INSUFFICIENT_EVIDENCE", band="LOW", confidence=0.3,
               severity=dict(level="UNKNOWN", reason=case.ledger_doubt), next_checks=[_check("Check that the ledger for the day is complete; then run this again.", "the report can be judged against it", "the report is the one to check")],
               why=f"Report and ledger disagree, and I can't tell which is wrong: {case.ledger_doubt}")
    pkg["claims"] = [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)]


def along_the_calls(order: list[str], root: str | None, edges: list[tuple[str, str, int]]) -> list[str]:
    """The chain from the named service out to those that wait on it: first its askers, then theirs, as the requests show who asks whom.
    Services that moved but are no asker of anything before them keep their order by time, after the others. Without requests the order stays by time."""
    if not root or not edges or root not in order:
        return order
    askers: dict[str, list[str]] = {}
    for a, b, _ in edges:
        askers.setdefault(b, []).append(a)
    chain, todo, moved = [root], [root], set(order)
    while todo:
        for a in askers.get(todo.pop(0), []):
            if a in moved and a not in chain:
                chain.append(a)
                todo.append(a)
    return chain + [n for n in order if n not in chain]


def _point_to_the_place(case: Case) -> dict:
    finding, order = look(case)
    pkg = _assemble(case, finding, {}, None)
    edges = calls_between(case.b.spans)
    graph = [dict(asker=a, asked=b, requests=n) for a, b, n in edges]
    order = along_the_calls(order, finding.root.target if finding.root else None, edges)
    return {**pkg, "causal_chain": order, "blast_radius": [n for n in order if finding.root and n != finding.root.target], "first_affected": order[0] if order else case.node, "dependency_graph": graph}


def _assemble(case: Case, finding: Finding, reach: dict, attribution: dict | None) -> dict:
    b, root = case.b, finding.root
    loops = [] if finding.verdict == "ROOT_CAUSE" else [dict(reason=f"no confirmed cause ({finding.verdict})", **package.widen(case))]
    steps, head = package.trace_of(case, loops)
    chain = package.causal_chain(case, root)
    if root and root.kind == "shared" and (users := case.target_jobs(root)):
        b.cite("census", dict(shared=root.id, called=name(root.id), used_by=len(users), stopped=len(case.failing_users(root)), jobs=sorted(case.failing_users(root))))
    if case.repair and case.repair.members and case.repair.value is not None and case.expected is not None:
        b.cite("replay", dict(taken_out=taken_out(case), before=None if case.now is None else round(case.now, 2), after=case.repair.value,
                              reference=round(case.expected, 2), unexplained=case.repair.residual, exact=case.repair.exact))
    pkg = dict(_header(case), verdict=finding.verdict, root=root and root.id, root_summary=root and root.summary, entry_point=package.entry_point(case, root), severity=observe.severity(case),
               evidence=claims.taint(b.evidence), causal_chain=chain, timeline=package.timeline(case),
               domain=package.domain(case, root), suspects=package.suspects(case),
               hypotheses=package.hypotheses(case), others_confirmed=finding.other_causes,
               others_plausible=[s.id for s in case.by_verdict("PLAUSIBLE") if s is not root], attribution=attribution,
               repair=case.repair.as_dict() if case.repair else None, uncertainty_bits=uncertainty(case),
               loops=loops, trace=steps, trace_head=head, draft_playbook=package.draft_playbook(case) if root else None)
    pkg["causes"] = needed_causes(pkg) if root else []
    causes = [case.suspects[c] for c in pkg["causes"]]
    rebuild = package.to_rebuild(case, causes)
    pkg.update(blast_radius=package.blast_radius(case, causes), rebuild=rebuild, first_affected=package.first_affected(case, rebuild or chain))
    close(case, finding, reach, [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)])
    pkg.update(confidence=finding.confidence, band=finding.band, confidence_caps=finding.caps)
    pkg["claims"] = [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)]  # again, now that it is settled how much may be said
    pkg.update(next_checks=next_checks(case, root, settled=finding.band != "LOW"), verification=plan_checks(b, pkg) if root else [])
    failures = tests_that_did_not_run(case)
    pkg.update(outcome=package.outcome(finding, attribution), closure=dict(passed=not finding.open_reasons, reasons=finding.open_reasons), tool_failures=failures,
               missing_evidence=finding.missing + (["results of tests that could not run"] if failures else []))
    return pkg


def _real_business(case: Case, pkg: dict, odd: dict[str, tuple[str, str]]) -> None:
    """The ledger agrees and nothing failed; one table looks unusual, but undoing no change moves the total."""
    e, (table, (job, why)) = observe.agreement(case), next(iter(odd.items()))
    case.b.cite("lineage", dict(job=job, writes=table, unlike_other_days=why))
    _dismiss(case, pkg, dict(confidence=0.6, band="MEDIUM", why="The ledger agrees and no job failed; one table looks unusual, but undoing no change moves the total, "
                                                                f"so this is most likely real business activity [{e}]"))


def _dismiss(case: Case, pkg: dict, closing: dict) -> None:
    claims.taint(case.b.evidence)
    pkg.update(_dismissed(case), **closing)
    pkg["claims"] = [claims.render(f, pkg["evidence"]) for f in claims.frames_for(pkg)]


def group_alerts(path: str | Path) -> dict:
    with Bundle(path) as b:
        return observe.group(b)


def verify_text(text: str, evidence: list[dict]) -> tuple[str, list[str]]:
    """Keep a model-written sentence only if it cites at least one evidence id that exists."""
    known = {e["id"] for e in evidence}
    kept, dropped = [], []
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        ids = EVIDENCE_ID.findall(sentence)
        (kept if ids and all(i in known for i in ids) else dropped).append(sentence)
    return " ".join(kept), dropped

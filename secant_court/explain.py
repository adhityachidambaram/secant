"""Separate causes from symptoms. A failure explained by a confirmed cause is a symptom, and a job handed bad input did not start
the fault. When nothing is left standing, walk upstream to the first place where good input became bad output."""
from __future__ import annotations

from dataclasses import dataclass

from . import concerns
from .case import CLEARED, NOT_TESTABLE, SHARED_BY, SUPPORTS, Case, Suspect
from .repair import CONVICT, acts_on, belief_in, judge_place
from .replay import final_job
from .say import listed, num
from .words import only_gives, shares_a_word

_UNPROVEN = ("NOT_TESTABLE", "OPEN", "PLAUSIBLE")
RIGHT_SINCE, LOOK_BACK = 3, 10


@dataclass(frozen=True)
class Reach:
    """A shared dependency's footprint: who failed on it, what share of its users that is, and whether an error names it."""

    hit: frozenset[str]
    cover: float
    named: bool


def explain(case: Case) -> dict[str, Reach]:
    reach = _measure_reach(case)
    if case.outdated:
        _read_too_early(case)
    if case.court and "T4" not in case.disable:
        _tightest_fit(case, reach)
        _scope(case)
    _confirmed_causes_explain_failures(case)
    if case.court and "LINK" not in case.disable:
        _named_changes_explain_failures(case, reach)
    if case.court and "T7" not in case.disable:
        _bad_inputs(case)
        _healthy_since(case)
        _unrecorded_fault(case)
        _writer_of_bad_input(case)
        _first_bad_step(case)
        _new_since_healthy(case, reach)
    case.only_one_that_fits()
    return reach


def _read_too_early(case: Case) -> None:
    """Rebuilt from today's rows the report is right, so the published number is an older build. When a job wrote its table only after the next
    job had read it, and on earlier days it was the other way round, that is why."""
    b, pairs = case.b, case.b.read_too_early(case.path, case.day)
    against = f"the {case.truth}'s number" if case.has_ledger else f"not the published {num(case.alert.get('observed'))}"
    rebuilt = f"rebuilt from today's rows the report gives {num(case.now)}, {against}, so the published one is an older build"
    if pairs:
        writer, reader, table = min(pairs, key=lambda p: (b.depth(p[0]), p))
        run = next(r for r in case.day_runs if r["job"] == writer)
        written, read = b.last_start(writer, case.day), b.last_start(reader, case.day)
        order = dict(job=writer, writes=table, written_at=written, reader=reader, read_at=read)
        _place(case, writer, f"wrote {table} only after {reader} had read it", b.cite("order", order), "T9",
               f"{reader} started at {read[11:16]}, {writer} wrote {table} at {written[11:16]}; on earlier days it came first", run["start"])
        s = case.suspects[f"job:{writer}"]
        s.verdict, s.strong, s.support = "CONFIRMED", 2, 2
    else:
        job = final_job(b) or case.node
        _place(case, job, "published an older build of the number", _wrote(case, job, listed(case.report_inputs), "an older build of the number"), "T5", rebuilt)
        s = case.suspects[f"job:{job}"]
    s.tests["T5"] = (SUPPORTS, rebuilt)


def _measure_reach(case: Case) -> dict[str, Reach]:
    out = {}
    for s in case.suspects.values():
        if s.kind == "shared":
            hit = frozenset(case.failing_users(s))
            named = any(str(s.target).lower() in r["error"].lower() for r in case.bad_runs if r["job"] in hit)
            out[s.id] = Reach(hit, len(hit) / max(len(case.target_jobs(s)), 1), named)
    return out


def _tightest_fit(case: Case, reach: dict[str, Reach]) -> None:
    """When the same failures share several dependencies, one with healthy users loses to one where every user fails."""
    for sid, r in reach.items():
        s = case.suspects[sid]
        better = next((k for k, other in reach.items() if other.hit == r.hit and other.cover > r.cover), None)
        if better and not r.named and str(s.family).startswith("sig:"):
            s.verdict = "CLEARED"
            s.tests["T4"] = (CLEARED, f"other jobs on {s.target} are healthy; {case.suspects[better].target} fits the failures better")


def _scope(case: Case) -> None:
    """A change to one job cannot explain an outside dependency failing the same way for jobs that change does not reach."""
    for dep in [s for s in case.by_verdict("CONFIRMED") if s.kind == "shared" and s.attr in ("api", "region")]:
        hit = case.failing_users(dep)
        for s in case.by_verdict("CONFIRMED"):
            if s.kind == "change" and s.target in hit and s.says("T5") != SUPPORTS:
                beyond = sorted(j for j in hit if j != s.target and s.target not in case.b.ancestors(j))
                if beyond:
                    s.verdict = "PLAUSIBLE"
                    s.tests["T4"] = (NOT_TESTABLE, f"{beyond[0]} fails the same way on {dep.target}, and this change does not reach it")


def _confirmed_causes_explain_failures(case: Case) -> None:
    confirmed = case.by_verdict("CONFIRMED")
    changes = [s for s in confirmed if s.kind == "change"]
    for s in confirmed:
        if s.kind == "shared":
            users, failing = set(case.target_jobs(s)), case.failing_users(s)
            for cause in changes:
                acts_on = set(case.target_jobs(cause))
                if (failing and failing <= acts_on) or (case.tied(cause, s.words, s.family) and acts_on & users):
                    s.symptom_of(cause.id)
        elif s.kind == "job":
            upstream = case.b.ancestors(s.target)
            for cause in confirmed:
                if cause.id != s.id and _causes(case, cause, s, upstream):
                    s.symptom_of(cause.id)


def _causes(case: Case, cause: Suspect, failed: Suspect, upstream: set[str]) -> bool:
    acts_on = case.target_jobs(cause)
    if any(j in upstream for j in acts_on):
        return True
    if failed.target not in acts_on:
        return False
    if cause.kind == "change":
        return bool(case.tied(cause, failed.summary, failed.sig))
    return cause.kind == "shared" and (failed.sig == cause.family or (failed.family is not None and failed.family == cause.family))


def _named_changes_explain_failures(case: Case, reach: dict[str, Reach]) -> None:
    """A failure whose error names an earlier change is explained by it, even when the change's own data looks healthy."""
    changes = sorted((s for s in case.suspects.values() if s.kind == "change" and s.says("T1") == SUPPORTS and s.says("LINK") == SUPPORTS), key=lambda s: -s.bond)
    explained: set[str] = set()
    for failed in [s for s in case.by_verdict("CONFIRMED") if s.kind == "job"]:
        names_it = lambda c, f=failed: c.linked_job == f.target or (f.target in case.target_jobs(c) and case.tied(c, f.summary, f.sig))
        cause = next((c for c in changes if (c.verdict in _UNPROVEN or c.id in explained) and names_it(c)), None)
        if cause:
            failed.symptom_of(cause.id)
            cause.verdict = "PLAUSIBLE"
            explained.add(cause.id)
    for shared in [s for s in case.by_verdict("CONFIRMED") if s.kind == "shared" and not reach[s.id].named]:
        hit = reach[shared.id].hit
        errors = [r["error"] for r in case.bad_runs if r["job"] in hit]
        cause = next((c for c in changes if c.verdict in _UNPROVEN and hit <= set(case.target_jobs(c)) and all(case.tied(c, e) for e in errors)), None)
        if cause:
            shared.symptom_of(cause.id)
            cause.verdict = "PLAUSIBLE"


def _first_abnormal(case: Case, tables: list[str]) -> tuple[str, str] | None:
    return next(((t, str(why)) for t in tables if (why := case.abnormal(t))), None)


def _bad_inputs(case: Case) -> None:
    for s in case.suspects.values():
        if s.kind == "job" and s.verdict == "CONFIRMED" and (bad := _first_abnormal(case, case.b.jobs[s.target]["inputs"])):
            s.symptom_of_input(*bad, f"its input {bad[0]} was already abnormal: {bad[1]}")
    for s in case.suspects.values():
        if s.kind == "change" and s.verdict == "PLAUSIBLE" and s.target in case.b.jobs and not s.moves_total:
            if bad := _first_abnormal(case, case.b.jobs[s.target]["inputs"]):
                s.symptom_of_input(*bad, f"the input {bad[0]} was already abnormal before this job ran: {bad[1]}")


def _healthy_since(case: Case) -> None:
    """Healthy runs since a change speak against it, unless a mechanism ties it to the fault (a latent bug can wait).
    Where a change outside the lineage map lands is not known, so the report itself must have been right, several times."""
    right = [case.b.clock(j, d) for j in case.b.producers(next(iter(case.report_inputs), "")) for d in _days_it_was_right(case)]
    for s in case.by_verdict("UNPLACED"):
        if (since := sum(at > s.at for at in right)) >= RIGHT_SINCE and s.says("LINK") != SUPPORTS:
            s.verdict, s.unplaced = "NOT_TESTABLE", False
            s.tests["T1h"] = (NOT_TESTABLE, f"the report was right {since} time(s) with this change in place")
    for s in case.by_verdict("PLAUSIBLE"):
        if s.kind == "change" and (s.reaches or s.target in case.b.jobs) and s.says("LINK") != SUPPORTS:
            since = sum(r["job"] in case.target_jobs(s)[:1] and r["status"] == "SUCCESS" and r["day"] < case.day and str(r["start"]) > s.at for r in case.b.runs)
            if since:
                s.verdict = "NOT_TESTABLE"
                s.tests["T1h"] = (NOT_TESTABLE, f"its job ran normally {since} time(s) between this change and the fault")


def _new_since_healthy(case: Case, reach: dict[str, Reach]) -> None:
    """What changed after the last healthy run? The first question an engineer asks. It is asked when a change is about the part that failed, or when changes
    are left that nothing could weigh.
    A change the failing jobs already ran normally with steps back behind one that came since and that every one of them can have felt, whatever words
    they use. When the error says which part of the platform failed, only changes to that part count, and an old one too if such a fault can wait.
    All this says when and where, not why, so it makes a lead and never a cause."""
    failed = {r["job"]: r["start"] for r in sorted(case.bad_runs, key=lambda r: r["start"] or "", reverse=True) if r["start"]}
    healthy = {j: times for j in failed if (times := [r["start"] for r in case.b.runs if r["job"] == j and r["status"] == "SUCCESS" and r["day"] < case.day and r["start"]])}
    changes = [s for s in case.suspects.values() if s.kind == "change" and s.verdict != "CLEARED" and s.says("T1") == SUPPORTS]
    if not healthy or any(s.says(t) == SUPPORTS for s in case.suspects.values() for t in ("T5", "T9")):
        return
    since = {s.id: max(sum(at > s.at for at in times) for times in healthy.values()) for s in changes}
    for s in changes:
        s.fine_since = since[s.id]
    errors = [r["error"] for r in case.bad_runs]
    about = concerns.of_errors(errors)
    shared = {s.id: sorted(about.keys() & concerns.of_change(f"{s.summary} {s.target}")) for s in changes}
    # one playbook covers a password and a certificate: where the error says which of them failed, that alone ties a change to nothing
    tied = [s for s in changes if s.linked and (s.model_link or shared[s.id] or not about or any(shares_a_word(s.summary, e) for e in errors))]
    if any(s.kind == "shared" and reach[s.id].named for s in case.by_verdict("CONFIRMED")) or any(not since[s.id] for s in tied):
        return
    can_wait = lambda s: any(about[name].late for name in shared[s.id])
    unweighed, uses = bool(case.by_verdict("UNPLACED")), [{case.b.jobs[j].get(attr) for attr in SHARED_BY} - {None} for j in failed]
    about_it = lambda s: bool(shared[s.id]) or all(s.target in used for used in uses) or (bool(s.reaches) and set(failed) <= {*s.reaches, *(j for j in failed if set(s.reaches) & case.b.ancestors(j))})
    # a text that quotes the error before it happened, or that hands out what the error says is missing, speaks of the part that failed and did not break it
    beside = lambda s: s.says("LINK") == NOT_TESTABLE or any(only_gives(s.summary, e) for e in errors)
    leads = [s for s in changes if s.at <= min(failed.values()) and _all_can_feel(case, s, set(failed)) and (not since[s.id] or can_wait(s))
             and (about_it(s) or (unweighed and not about)) and not beside(s)]
    if not leads:
        return
    for s in changes:
        if s not in leads and s.says("LINK") == SUPPORTS:
            ran = f"that job ran normally {since[s.id]} time(s) with this change in place" if since[s.id] else f"the error is about {listed(sorted(about))}, which this change does not touch"
            s.tests["LINK"] = (NOT_TESTABLE, f"its words are close to the error on {s.linked_job}, but {ran}")
    for s in case.by_verdict("CONFIRMED"):
        s.verdict = "PLAUSIBLE"
    for turn, s in enumerate(sorted(sorted(leads, key=lambda s: s.at, reverse=True), key=lambda s: (bool(since[s.id]), s.target not in failed, -s.bond))):
        s.verdict, s.unplaced, s.turn = "PLAUSIBLE", False, turn
        same = f"; it touches {listed(shared[s.id])}, which the error is about" if shared[s.id] else ""
        s.tests["T1h"] = ((NOT_TESTABLE, f"the failing jobs ran normally {since[s.id]} time(s) with it in place, but such a fault can wait{same}") if since[s.id] else
                          (SUPPORTS, f"no: every job that failed last ran normally before it, and {'its' if len(failed) == 1 else 'their'} next run failed{same}"))


def _all_can_feel(case: Case, s: Suspect, failed: set[str]) -> bool:
    """What a change outside the lineage map reaches is not known, so it may reach them all."""
    jobs = set(case.target_jobs(s))
    return s.verdict == "UNPLACED" or all(j in jobs or jobs & case.b.ancestors(j) for j in failed)


def _days_it_was_right(case: Case) -> list[str]:
    days = [d for d in case.b.ledger if d < case.day and case.b.ledger[d]] if case.has_ledger else []
    return [d for d in sorted(days)[-LOOK_BACK:] if (value := case.published(d)) is not None and abs(value / case.b.ledger[d] - 1) <= case.allowed]


def _unrecorded_fault(case: Case) -> None:
    """Mending one table restores the number, and nobody still under suspicion acts on it: its writer had a fault that nobody recorded."""
    held = {t for s in case.by_verdict("CONFIRMED", "PLAUSIBLE") for t in (*acts_on(case, s), case.undo_of.get(s.id))}
    for table in [t for t in case.options if t not in held and t not in case.suspects and belief_in(case, t) >= CONVICT]:
        for job in case.b.producers(table)[:1]:
            if case.suspects.get(f"job:{job}") is None and not any(case.abnormal(t) for t in case.b.jobs[job]["inputs"]):
                _place(case, job, f"wrote {table}, where the fault entered; no recorded change explains it",
                       _wrote(case, job, table, case.abnormal(table)), "T8", judge_place(case, table)[1])


def _writer_of_bad_input(case: Case) -> None:
    """Everything left is a symptom of a bad input: name the job that wrote it. It ran 'successfully', so the census never listed it."""
    b = case.b
    symptoms = [s for s in case.by_verdict("SYMPTOM") if s.bad_input]
    writers = {j for s in symptoms for j in b.producers(s.bad_input)}

    def rival(s: Suspect) -> bool:
        """It has a mechanism, or it sits elsewhere and its own output is abnormal too."""
        if s.verdict == "CONFIRMED" or s.has_mechanism:
            return True
        return s.target not in writers and (s.target not in b.jobs or any(case.abnormal(t) for t in b.jobs[s.target]["outputs"]))
    if any(rival(s) for s in case.by_verdict("CONFIRMED", "PLAUSIBLE", "OPEN", "NOT_TESTABLE")):
        return
    for s in symptoms:
        for job in b.producers(s.bad_input):
            known = case.suspects.get(f"job:{job}")
            if (known and known.verdict != "PLAUSIBLE") or any(case.abnormal(t) for t in b.jobs[job]["inputs"]):
                continue
            run = next((r for r in case.day_runs if r["job"] == job), None)
            _place(case, job, f"wrote {s.bad_input}, which was abnormal, while its own inputs were normal",
                   _wrote(case, job, s.bad_input, case.abnormal(s.bad_input)), "T7u", f"wrote {s.bad_input} ({s.explained_by.removeprefix('input:')}) from normal inputs", (run or {}).get("start"))


def _first_bad_step(case: Case) -> None:
    """Nothing survives that could have made the number wrong on its own. Name the most upstream job whose output is abnormal while its inputs are normal: an unrecorded change
    or fault most likely sits there. An input nobody measured is unknown, not normal, so it never convicts the job after it."""
    if any(not s.opposed for s in case.by_verdict("CONFIRMED", "PLAUSIBLE")):
        return
    b = case.b
    untested = {j for s in case.by_verdict("OPEN", "NOT_TESTABLE") if s.kind == "change" and "T1h" not in s.tests for j in case.target_jobs(s)}
    off = set() if case.current is None or not case.expected or case.matches_reference else set(case.report_inputs)
    published_wrong = case.gap is None or abs(case.gap) > 0.0005

    # a table can hide a fault inside its usual range: where the replay finds damage more likely than not, whatever reads it was handed bad input
    damaged = {t for t in case.options if belief_in(case, t) > 0.5}

    def odd(table: str) -> str | bool | None:
        return True if table in off or table in damaged else case.abnormal(table)
    not_first = {j for s in case.by_verdict("OPEN", "NOT_TESTABLE") if s.sub == "sql" for j in case.target_jobs(s)} | {j for t in damaged for j in b.producers(t)}
    found = []
    for job in sorted(j for j in case.path - untested if not not_first & b.ancestors(j)):
        bad = [t for t in b.jobs[job]["outputs"] if odd(t) or (job == case.node and not off and published_wrong)]
        if bad and all(odd(t) is False for t in b.jobs[job]["inputs"]):
            found += [(-belief_in(case, t), -b.depth(job), job, t) for t in bad]
    if found:
        _, _, job, table = sorted(found)[0]
        state = "probably damaged, going by the replay," if table in damaged and table not in off and not case.abnormal(table) else "abnormal"
        _place(case, job, f"output {table} {state} while its inputs were normal; no recorded change explains it", _wrote(case, job, table, case.abnormal(table)),
               "T7c", f"most upstream job whose output {table} is {state} from normal inputs; an unrecorded change likely sits here")
        if (outcome := judge_place(case, table)) and outcome[0] == SUPPORTS:
            case.suspects[f"job:{job}"].tests["T8"] = outcome


def _wrote(case: Case, job: str, table: str, odd: str | bool | None) -> str:
    """The record that this job wrote the table where the damage first shows, and what is unlike other days in it."""
    return case.b.cite("lineage", dict(job=job, writes=table, unlike_other_days=odd or "the report built from it is off"))


def _place(case: Case, job: str, summary: str, evidence: str, test: str, why: str, at: str | None = None) -> None:
    s = case.suspects.setdefault(f"job:{job}", Suspect(f"job:{job}", "job", job, at or case.alert["fired_at"], summary, evidence, strong=1, support=1))
    s.tests[test], s.verdict = (SUPPORTS, why), "PLAUSIBLE"

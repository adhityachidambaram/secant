"""The deciding measurement, first half: how can each recorded change be taken out again on the read-only copy?

This module finds the undo of every change that has one. Whether taking it out makes the change guilty is decided in repair.py,
because a legitimate change moves the number too."""
from __future__ import annotations

from . import replay
from .bundle import Bundle, quoted
from .case import CLEARED, NOT_TESTABLE, Case, Effect, Suspect
from .edits import chain_to, smallest_group, stuck_under, take_out, turning_points, undo_edit
from .replay import FIDELITY, near, no_proof, rebuild, run_sql, start_from_what_stands
from .say import listed, num
from .sqlguard import same_meaning

NO_PROOF = "a replay would prove nothing: "
_SAME = 0.0005
_STACK = 3


def find_undos(case: Case) -> bool:
    """Fill case.options with the undo of each change, or say in T5 why it has none. False when no replay can prove anything here."""
    b, changes = case.b, {c["id"]: c for c in case.b.changes}
    edits = sql_edits(b)
    suspects = {s.cid: s for s in case.suspects.values() if s.kind == "change" and CLEARED not in (s.says("T1"), s.says("T2"))}
    replayable = {cid: s for cid, s in suspects.items() if changes[cid]["kind"] in ("schema", "data_source") or any(changes[cid] in e for e in edits.values())}
    if why := _rebuild_as_published(case, edits):
        for cid, s in replayable.items():
            only_layout = changes[cid]["kind"] == "sql" and same_meaning(changes[cid]["before"], changes[cid]["after"])
            s.tests["T5"] = (CLEARED, "it changes only comments or layout, so the total cannot depend on it") if only_layout else (NOT_TESTABLE, why)
        return False
    for job, of_job in edits.items():
        _undo_edits(case, job, of_job, replayable)
    for cid, s in replayable.items():
        table = changes[cid]["target"]
        if changes[cid]["kind"] == "schema":
            _earlier_table(case, s, table, changes[cid]["at"])
        elif changes[cid]["kind"] == "data_source" and "T5D" not in case.disable and b.producers(table):
            case.undo_of[s.id] = table
    return True


def sql_edits(b: Bundle) -> dict[str, list[dict]]:
    """Recorded query edits by the job whose query they changed, oldest first."""
    found: dict[str, list[dict]] = {}
    for c in sorted(b.changes, key=lambda c: c["at"]):
        if c["kind"] == "sql" and c.get("before") and c.get("after"):
            job = next((j for j in b.sql if c["target"] == j or c["target"] in b.jobs.get(j, {}).get("outputs", [])), replay.final_job(b))
            if job:
                found.setdefault(job, []).append(c)
    return found


def queries_on(b: Bundle, day: str) -> dict[str, str]:
    """The queries that ran for that day: each job's text before its first edit since that run. An edit made in the evening was not yet
    in place for the run of that morning, so the moments are compared and not the dates."""
    found = {}
    for job, edits in sql_edits(b).items():
        since = next((e for e in chain_to(b.sql[job], edits) or edits if e["at"] > b.clock(job, day)), None)
        if since:
            found[job] = since["before"]
    return found


def _rebuild_as_published(case: Case, edits: dict[str, list[dict]]) -> str | None:
    """With every change in place the replay must reproduce the published number, or no replay here proves anything.
    A build that fails on the copy the way it failed on the platform is reproduced too: there is no number, and case.now stays None."""
    b, last, observed = case.b, replay.final_job(case.b), case.shown
    if last is None:
        return "no SQL to replay"
    if why := no_proof(b, last, b.sql[last]) or next((w for job in edits if (w := no_proof(b, job, b.sql[job]))), None):
        case.now, case.unreproducible = observed, why
        return None if observed is not None else NO_PROOF + why
    now, err = run_sql(b, b.sql[last], case.day)
    if err is None and observed is not None and now is not None and not near(now, observed, FIDELITY):
        rebuilt = now
        if case.has_ledger and near(now, case.expected, FIDELITY):
            case.now, case.outdated = now, True
            return None
        now, err = _query_that_ran(case, edits, observed)
        if err and not case.has_ledger and b.read_too_early(case.path, case.day):
            case.now, case.outdated = rebuilt, True
            return None
        if err and (held := start_from_what_stands(b, case.day, observed)):
            b.flags.append(f"the copy has changed since that night: run again from its first tables it gives {num(rebuilt)}, and the report showed {num(observed)}. "
                           f"The tables that {listed(held)} wrote that night are used instead, so an edit to a step up to there can't be tried")
            case.moved_on = held
            now, err = rebuild(b, case.day)
        elif err:
            case.no_longer = rebuilt
    if err is None and now is not None:
        case.now = now
        return None
    broke = {r["job"] for r in case.bad_runs} & ({last} | b.ancestors(last)) & set(b.sql)
    if err and broke and observed is None and not err.startswith(("refused", "did not run")):
        return None
    if err is None and observed is None and case.current is None and any(case.published(d) is not None for d in b.ledger if d < case.day):
        return None  # the build runs and the day is empty, on the copy as in the report
    return err if err and err.startswith("replay") else f"current SQL does not run on the copy: {err or 'it gives no total for the day'}"


def _query_that_ran(case: Case, edits: dict[str, list[dict]], observed: float) -> tuple[float | None, str | None]:
    """The exported query may be newer or older than the one that ran. A recorded edit that reproduces the number is the one that ran."""
    for job, of_job in edits.items():
        for edit in reversed([c for c in of_job if c["at"] <= case.alert["fired_at"]]):
            now, err = run_sql(case.b, edit["after"], case.day, job=job)
            if err is None and now is not None and near(now, observed, FIDELITY):
                case.b.sql[job] = edit["after"]
                case.b.flags.append(f"the exported query of {job} is not the one that produced the number; the recorded edit {edit['id']} is")
                return now, None
    return None, "replay does not reproduce the dashboard number"


def _undo_edits(case: Case, job: str, edits: list[dict], suspects: dict[str, Suspect]) -> None:
    b, current = case.b, case.b.sql[job]
    chain = chain_to(current, edits)
    order = {c["id"]: i for i, c in enumerate(chain)}
    silent = _silent_edits(case, job, chain) if len(chain) >= _STACK and not case.unreproducible else set()
    for edit in edits:
        s = suspects.get(edit["id"])
        if s is None:
            continue
        if same_meaning(edit["before"], edit["after"]):
            s.tests["T5"] = (CLEARED, "it changes only comments or layout, so the total cannot depend on it")
            continue
        text = undo_edit(current, edit["before"], edit["after"])
        undo = dict(kind="sql", job=job, current=current, before=edit["before"], after=edit["after"], at=edit["at"], order=order.get(edit["id"], -1))
        if edit["id"] in silent:
            s.tests["T5"] = (CLEARED, f"undoing it leaves the total at {num(case.now)}")
            if text is not None:
                case.undos[s.id] = undo
            continue
        if edit["id"] not in order and same_meaning(edit["before"], current):
            s.tests["T5"] = (CLEARED, "the query that ran does not contain this edit")
            continue
        how, along = "undoing it", []
        if text is None and edit["id"] in order:
            if _same_total(case, *(run_sql(b, edit[side], case.day, job=job)[0] for side in ("before", "after"))):
                s.tests["T5"] = (CLEARED, "the total is the same with the query as it was just before this edit and just after it")
                continue
            along = stuck_under(current, chain, edit)
            text, how = take_out(current, [edit, *along]), f"undoing it together with the {len(along)} later edit(s) of the same lines"
        if text is None:
            s.tests["T5"] = (NOT_TESTABLE, "later edits changed the same words, so it cannot be undone by itself")
            continue
        if why := no_proof(b, job, text):
            s.tests["T5"] = (NOT_TESTABLE, NO_PROOF + why)
            continue
        undos = (undo, *(dict(undo, before=e["before"], after=e["after"], at=e["at"], order=order[e["id"]]) for e in along))
        value, err = replay.without(b, list(undos), case.day)
        if err or (value is None and case.now is not None):
            s.tests["T5"] = (NOT_TESTABLE, f"old SQL does not run: {err or 'it gives no total for the day'}")
            continue
        case.options[s.id] = [Effect(how, (undos,), along=tuple(f"change:{e['id']}" for e in along))]  # auditor B1: what comes out with it shares the credit
        case.undos[s.id] = {**undo, "after": current, "before": edit["before"]} if along else undo
        case.undo_of[s.id] = s.id


def join_quiet_edits(case: Case) -> bool:
    """Edits that change nothing one at a time can do harm together: the same wrong filter in two steps hides each single undo. When the gap
    stays open, all quiet edits are taken out at once, and if that moves the total, the smallest group that does it is searched."""
    quiet = {sid: undo for sid, undo in case.undos.items() if case.suspects[sid].says("T5") == CLEARED and sid not in case.worlds.loud}
    if len(quiet) < 2 or case.now is None:
        return False

    def total(group: list[str]) -> float | None:
        return replay.without(case.b, [quiet[sid] for sid in group], case.day)[0]
    goal = total(list(quiet))
    if goal is None or _same_total(case, goal, case.now):
        return False
    group = smallest_group(list(quiet), lambda part: (value := total(part)) is not None and _same_total(case, value, goal))
    if len(group) < 2:
        return False
    how = f"undoing {' and '.join(group)} together (neither moves the total alone)"
    case.options[group[0]] = [Effect(how, (tuple(quiet[sid] for sid in group),))]
    case.undo_of.update(dict.fromkeys(group, group[0]))
    return True


def _silent_edits(case: Case, job: str, chain: list[dict]) -> set[str]:
    """A long stack of edits is searched by halves: only the edits where the total turns need an undo of their own."""
    texts, answers = [chain[0]["before"], *(c["after"] for c in chain)], {}

    def value(i: int) -> float | None:
        if i not in answers:
            answers[i] = run_sql(case.b, texts[i], case.day, job=job)[0]
        return answers[i]

    turns = set(turning_points(len(chain), value, lambda a, c: _same_total(case, a, c)))
    return {c["id"] for i, c in enumerate(chain) if i not in turns}


def _same_total(case: Case, a: float | None, c: float | None) -> bool:
    return False if a is None or c is None else abs(a - c) <= _SAME * abs(case.expected)  # a query that gives nothing proves nothing


def _earlier_table(case: Case, s: Suspect, table: str, at: str) -> None:
    if f"{table}__prev" not in case.b.tables():
        s.tests["T5"] = (NOT_TESTABLE, "no earlier copy of the table")
        return
    undo = dict(kind="view", table=table, view=f"SELECT * FROM snap.main.{quoted(f'{table}__prev')}", at=at)
    value, err = replay.without(case.b, [undo], case.day)
    if err:
        s.tests["T5"] = (NOT_TESTABLE, f"the earlier table does not build the report either: {err}")
        return
    case.options[table] = [Effect(f"with {table} as it was before the change", ((undo,),))]
    case.undo_of[s.id] = table

"""Rebuild the report on a read-only copy of the data, with any set of changes taken back out.

Every upstream SQL step is rebuilt in order, so an undo in an early step reaches the total. The clock is stopped at the moment of the
original run, each replay has a time limit, and a query that writes or reaches outside the copy is refused and written down."""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from decimal import Decimal

import duckdb

from .bundle import Bundle, not_addable, quoted
from .edits import undo_edit
from .sqlguard import inspect

FIDELITY = 0.002
_CLOCK = {"now": "TIMESTAMP", "get_current_timestamp": "TIMESTAMP", "transaction_timestamp": "TIMESTAMP", "current_localtimestamp": "TIMESTAMP",
          "current_date": "DATE", "today": "DATE", "get_current_time": "TIME", "current_localtime": "TIME"}


def near(a: float, b: float, share: float) -> bool:
    return abs(a - b) / max(abs(b), 1) <= share


def refused(b: Bundle, sql: str) -> bool:
    """True for anything that is not one read-only query over the snapshot. It is written down and never run."""
    if not inspect(sql).refused:
        return False
    b.ctx.write_attempts.append(b.redactor.redact_text(sql[:120]))
    return True


def final_job(b: Bundle) -> str | None:
    """The SQL job that writes the table the alerted report reads; the most downstream SQL job otherwise."""
    if "final" not in b.memo:
        feeds = set(b.jobs.get(b.alert["node"], {}).get("inputs", []))
        b.memo["final"] = next((j for j in b.sql if feeds & set(b.jobs.get(j, {}).get("outputs", []))), None) or max(b.sql, key=b.depth, default=None)
    return b.memo["final"]


@contextmanager
def time_limit(session: duckdb.DuckDBPyConnection, seconds: float):
    timer = threading.Timer(seconds, session.interrupt)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


def _stop_clock(session: duckdb.DuckDBPyConnection, at: str) -> None:
    text = at.replace("T", " ")
    parts = {"TIMESTAMP": text, "DATE": text[:10], "TIME": text[11:19] or "00:00:00"}
    for name, kind in _CLOCK.items():
        session.execute(f"CREATE OR REPLACE TEMP MACRO {name}() AS {kind} '{parts[kind]}'")


def _earlier_steps(b: Bundle, last: str) -> list[str]:
    return sorted((j for j in b.sql if j != last and j in b.ancestors(last)), key=b.depth)


def _all_earlier_steps(b: Bundle, last: str) -> list[str]:
    """The same, with the steps that have no stored query (a Python job, a Spark job). They can't be run again here, but they stand in the way."""
    return sorted((j for j in b.jobs if j != last and j in b.ancestors(last) and (j in b.sql or b.jobs[j]["inputs"])), key=b.depth)


def stands_in(b: Bundle) -> frozenset[str]:
    """Jobs whose stored table is used as it is, because what they read has changed since the night in question (start_from_what_stands)."""
    return b.memo.get("stands in", frozenset())


def start_from_what_stands(b: Bundle, day: str, shown: float) -> list[str]:
    """The first tables of a copy may no longer be those of the night: late rows, new rates, a correction. The tables that later steps wrote then may still be.
    Use as few of them as possible in place of a new run, so that the published number comes out again. Later edits can then be tried all the same."""
    last = final_job(b)
    steps = [j for j in _all_earlier_steps(b, last) if j in b.sql and len(b.jobs[j]["outputs"]) == 1] if last else []
    upto = [[j for j in steps if b.depth(j) <= depth] for depth in sorted({b.depth(j) for j in steps})]
    for held in sorted([*([j] for j in steps), *upto], key=len):
        b.memo["stands in"] = frozenset(held)
        value, err = rebuild(b, day)
        if err is None and value is not None and near(value, shown, FIDELITY):
            return held
    b.memo.pop("stands in", None)
    return []


def was_replayed(b: Bundle, job: str | None, replaced: list[str]) -> bool:
    """Does a rebuild with these tables replaced run this job's own query?"""
    last = final_job(b)
    if last is None or job == last:
        return last is not None
    if job not in _earlier_steps(b, last) or job in stands_in(b):
        return False
    outputs = b.jobs[job]["outputs"]
    return len(outputs) == 1 and outputs[0] not in replaced and repeatable(b, job)


def replay(b: Bundle, day: str, sqls: dict[str, str] | None = None, views: dict[str, str] | None = None) -> tuple[float | None, str | None]:
    """Rebuild the report on the copy. sqls replaces a job's own query; views replaces a table before the rebuild. Returns (total, error)."""
    changed, views, last = sqls or {}, views or {}, final_job(b)
    if last is None:
        return None, "no SQL to replay"
    use = {**b.sql, **changed}
    failed = {r["job"] for r in b.runs if r["day"] == day and r["status"] == "FAILED"}
    b.ctx.replays += 1
    with b.con() as c:
        try:
            _stop_clock(c, b.clock(last, day))
            for table, body in views.items():
                c.execute(f"CREATE OR REPLACE TEMP VIEW {quoted(table)} AS {body}")
            with time_limit(c, b.ctx.replay_seconds):
                moved = set(views)  # tables this replay changes: a step that reads one and cannot run here leaves the experiment void
                for job in _all_earlier_steps(b, last):
                    outputs = b.jobs[job]["outputs"]
                    after_change = bool(moved & {t for t in b.jobs[job].get("inputs", [])})
                    if job in stands_in(b):
                        if after_change or job in changed:
                            return None, f"did not run: what {job} reads is no longer what it read that night, so only the table it wrote then can be used, and that would hide the change"
                        continue
                    if job not in use:
                        if after_change and set(outputs) - set(views):
                            return None, f"did not run: {job} lies between the change and the report and has no stored query, so its stored table would hide the change"
                        continue
                    if len(outputs) != 1 or outputs[0] in views or refused(b, use[job]) or (job not in changed and not repeatable(b, job)):
                        if after_change and job not in changed:
                            return None, f"did not run: {job} lies between the change and the report and cannot be run again here, so its stored table would hide the change"
                        continue
                    try:
                        c.execute(f"CREATE OR REPLACE TEMP VIEW {quoted(outputs[0])} AS {use[job].strip().rstrip(';')}")
                    except duckdb.InterruptException:
                        raise
                    except duckdb.Error:
                        if job in changed or job in failed:
                            raise
                        if after_change:
                            return None, f"did not run: {job} lies between the change and the report and does not run here, so its stored table would hide the change"
                        continue  # a step that ran on the platform but not here (another SQL dialect), on no changed path, keeps its stored table
                    if job in changed or after_change:
                        moved.update(outputs)
                return day_total(*_result(c, use[last]), day, b.alert.get("value_column")), None
        except duckdb.InterruptException:
            b.ctx.stopped += 1
            return None, f"did not run: stopped after {b.ctx.replay_seconds:g} s"
        except (duckdb.Error, RuntimeError, ValueError, TypeError, ArithmeticError) as exc:
            return None, b.redactor.redact_text(str(exc).splitlines()[0])


def _result(session: duckdb.DuckDBPyConnection, query: str) -> tuple[list[str], list[tuple]]:
    """Names and rows. Times with a zone are handed over as text, because the driver needs another package for them."""
    result = session.execute(query)
    zoned = [quoted(d[0]) for d in result.description if "TIME ZONE" in str(d[1]).upper()]
    if zoned:
        result = session.execute(f"SELECT * REPLACE ({', '.join(f'CAST({n} AS VARCHAR) AS {n}' for n in zoned)}) FROM ({query.strip().rstrip(';')})")
    return [d[0] for d in result.description], result.fetchall()


def day_total(names: list[str], rows: list[tuple], day: str, wanted: str | None = None) -> float | None:
    """The day's value from a daily result: the wanted column, else the first number. A result split by region or product is summed over the day."""
    at = next((i for i in range(len(names)) if any(str(r[i])[:10] == day for r in rows)), None)
    if at is None:
        return None
    of_day = [r for r in rows if str(r[at])[:10] == day]
    numbers = [i for i in range(len(names)) if i != at and all(isinstance(r[i], (int, float, Decimal)) or r[i] is None for r in of_day) and any(r[i] is not None for r in of_day)]
    number = next((i for i in numbers if names[i] == wanted), None) if wanted else next(iter(numbers), None)  # a named column that is missing: no number
    if number is None:
        return None
    if len(of_day) > 1 and not_addable(names[number]):
        return None
    return float(of_day[0][number]) if len(of_day) == 1 else round(float(sum(r[number] or 0 for r in of_day)), 6)


def repeatable(b: Bundle, job: str, sql: str | None = None) -> bool:
    """Would running this step again give the same rows?"""
    return why_not_repeatable(b, job, sql if sql is not None else b.sql[job]) is None


def why_not_repeatable(b: Bundle, job: str, sql: str) -> str | None:
    found = inspect(sql)
    if found.verdict == "unrepeatable":
        return found.reason
    own = [t for t in b.jobs.get(job, {}).get("outputs", []) if t.lower() in found.tables]
    return f"it reads {own[0]}, the table it writes, so each run builds on the one before" if own else None


def no_proof(b: Bundle, job: str, *queries: str) -> str | None:
    """Why replaying this job's queries would prove nothing: the queries themselves, or a later step between them and the report."""
    for sql in queries:
        if why := why_not_repeatable(b, job, sql):
            return why
    last = final_job(b)
    for step in [*_earlier_steps(b, last), last] if last else []:
        if step != job and job in b.ancestors(step) and (why := why_not_repeatable(b, step, b.sql[step])):
            return f"{step}, which runs after it, cannot be repeated: {why}"
    return None


def run_sql(b: Bundle, sql: str, day: str, swap: dict[str, str] | None = None, job: str | None = None) -> tuple[float | None, str | None]:
    """Replay with one job's SQL replaced (the final job unless `job` names an earlier step). The same question is answered once."""
    if refused(b, sql):
        return None, "refused: not a read-only query"
    views = {t: f"SELECT * FROM snap.main.{quoted(source)}" for t, source in (swap or {}).items()}
    return rebuild(b, day, {job if job in b.sql else final_job(b): sql}, views)


def without(b: Bundle, undos: list[dict], day: str) -> tuple[float | None, str | None]:
    """Replay with these changes taken out together. Edits to one query are taken out one by one, latest first."""
    sqls: dict[str, str] = {}
    for undo in sorted((u for u in undos if u["kind"] == "sql"), key=lambda u: (u["order"], u["at"]), reverse=True):
        job = undo["job"]
        text = undo_edit(sqls.get(job, undo["current"]), undo["before"], undo["after"])
        if text is None:
            return None, "these edits changed the same words, so they cannot be undone together"
        if refused(b, text):
            return None, "refused: not a read-only query"
        sqls[job] = text
    return rebuild(b, day, sqls, {u["table"]: u["view"] for u in undos if u["kind"] == "view"})


def rebuild(b: Bundle, day: str, sqls: dict[str, str] | None = None, views: dict[str, str] | None = None) -> tuple[float | None, str | None]:
    """The total for a day with these queries and tables in place. The same question is answered once."""
    sqls, views = sqls or {}, views or {}
    same = {j: q for j, q in sqls.items() if q != b.sql.get(j)}
    question = (day, json.dumps([sorted(same.items()), sorted(views.items()), sorted(stands_in(b))]))
    if question in b.ctx.answers:
        b.ctx.repeats += 1
    elif b.ctx.spend():
        b.ctx.answers[question] = replay(b, day, same, views)
    else:
        return None, "did not run: query budget reached"
    return b.ctx.answers[question]

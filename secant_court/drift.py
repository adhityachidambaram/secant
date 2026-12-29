"""Do earlier days still rebuild to what was published then?

A reference table overwritten in place, or a query changed without a record, leaves no trace in the day's own rows. It does change how
earlier days rebuild: with the recorded edits taken out again, they no longer give the published numbers. The size of that difference is
the correction for the incident day, and the first step whose stored rows can no longer be rebuilt is the place."""
from __future__ import annotations

import duckdb

from .bundle import Bundle, day_of, is_number, quoted
from .case import Case, Effect
from .replay import FIDELITY, final_job, near, rebuild
from .say import num, percent
from .undo import queries_on

DAYS = 5
_SAME = 1e-4


def drift(case: Case) -> tuple[str, Effect] | None:
    """(the table where the difference first shows, the correction it asks for), or None when earlier days rebuild as published."""
    ratios = []
    for day in _published_days(case)[-DAYS:]:
        value, err = rebuild(case.b, day, queries_on(case.b, day))
        if err is None and value:
            ratios.append(case.published(day) / value)
    if not ratios or all(abs(r - 1) <= FIDELITY for r in ratios):
        return None
    middle = sum(ratios) / len(ratios)
    noise = (sum((r - middle) ** 2 for r in ratios) / len(ratios)) ** 0.5
    table = _first_changed_step(case, _published_days(case)[-1])
    return table, Effect(f"with {table} as it was before (earlier days, rebuilt now, give {percent(1 / middle - 1)} "
                         f"{'less' if middle > 1 else 'more'} than was published then)", (), noise, len(ratios), middle, direct=False)


def fails_the_placebo(case: Case) -> str | None:
    """The last healthy day, rebuilt with the queries of its time, must give what the dashboard published then. Otherwise the copy does
    not behave like the platform, and a repair found on it proves nothing."""
    days = _published_days(case)
    if not days:
        return None
    published, (value, err) = case.published(days[-1]), rebuild(case.b, days[-1], queries_on(case.b, days[-1]))
    if err is None and None not in (value, published) and not near(value, published, FIDELITY):
        return (f"the undone SQL does not reproduce the healthy day {days[-1]} ({num(value)} against {num(published)} as published); "
                "the replay model may be wrong")
    return None


def _published_days(case: Case) -> list[str]:
    if "published" not in case.b.memo:
        days = sorted({d for t in case.report_inputs for d in case.b.metrics.get(t) or {} if d < case.day})
        case.b.memo["published"] = [d for d in days[-DAYS:] if case.published(d)]
    return case.b.memo["published"]


def _first_changed_step(case: Case, day: str) -> str:
    """Rebuild each step for a healthy day from its stored inputs. The first one whose stored rows no longer come out has changed since."""
    b, last = case.b, final_job(case.b)
    steps = sorted((j for j in b.sql if j == last or j in b.ancestors(last)), key=b.depth)
    changed = next((j for j in steps if _differs(b, j, day)), last)
    undated = [t for t in b.jobs[changed]["inputs"] if t in b.tables() and not b.day_column(t, day)]
    return next((t for t in undated if case.abnormal(t)), b.jobs[changed]["outputs"][0])


def _differs(b: Bundle, job: str, day: str) -> bool:
    table = next(iter(b.jobs[job]["outputs"]), "")
    at, numbers = b.day_column(table, day), [n for n, kind in b.columns(table) if is_number(kind)]
    if not at or not numbers or not b.ctx.spend():
        return False
    sums = ", ".join(["COUNT(*)", *(f"SUM({quoted(n)})" for n in numbers)])
    query = queries_on(b, day).get(job, b.sql[job]).strip().rstrip(";")
    try:
        with b.con() as c:
            then, now = (c.execute(f"SELECT {sums} FROM {source} WHERE {day_of(at)} = ?", [day]).fetchone() for source in (quoted(table), f"({query})"))
    except duckdb.Error:
        return False
    return any(abs(float(x or 0) - float(y or 0)) > _SAME * max(abs(float(x or 0)), 1) for x, y in zip(then, now))

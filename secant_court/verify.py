"""After the fix: did it work, and did it break anything else? Read-only checks against a new export of the same platform.

The checks are planned with the diagnosis, before anybody touches anything, so the fix is judged by what was agreed and not by what came out.

python -m secant_court.verify --package outputs/x/approval_package.json --after exports/after_fix"""
from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

from . import health
from .bundle import Bundle, day_of, quoted
from .edits import undo_edit
from .repair import RESTORED
from .replay import near
from .say import listed, name, num, percent
from .sqlguard import same_meaning

PASS, FAIL, CANNOT_TELL = "PASS", "FAIL", "CANNOT_TELL"
FIXED, NOT_FIXED, OPEN = "FIXED", "NOT_FIXED", "CANNOT_TELL"
SHARE = 0.005
HISTORY = 5


def goal(pkg: dict) -> tuple[float, float, str] | None:
    """The number the day must show once it is repaired, how far off it may be, and where it comes from. The ledger says it. Without a ledger
    the copy does, when the causes could be taken out exactly, and without that only the usual level is left to hold it against."""
    ref = pkg.get("reference") or {}
    value, within = ref.get("value"), ref.get("within") or SHARE
    if value is None:
        return None
    if independent(pkg):
        return value, within, f"the ledger's {num(value)}"
    if (copied := _with_the_causes_out(pkg)) is not None:
        return copied, SHARE, f"{num(copied)}, the number the copy gave with the cause taken out"
    return value, within, f"its usual level {num(value)}"


def _with_the_causes_out(pkg: dict) -> float | None:
    repair, causes = pkg.get("repair") or {}, {pkg.get("root"), *pkg.get("others_confirmed", [])}
    if repair.get("exact") and repair.get("status") == RESTORED:
        return repair.get("value")
    return next((undo["total"] for undo in repair.get("alone") or [] if causes <= set(undo["suspects"]) and not undo["within_pct"]), None)


def independent(pkg: dict) -> bool:
    return str((pkg.get("reference") or {}).get("kind")).startswith("independent")


def plan_checks(b: Bundle, pkg: dict) -> list[dict]:
    """What must be true once the incident is over."""
    day, checks, reports = b.alert["day"], [], b.jobs[b.alert["node"]]["inputs"]
    if pkg.get("verdict") != "FALSE_ALARM" and (target := goal(pkg)):
        value, within, whose = target
        checks.append(dict(id="total", what=f"The report for {day} is within {percent(within)} of {whose}.", day=day, tables=reports, value=value, within=within))
    failed = sorted({r["job"] for r in b.runs if r["day"] == day and r["status"] not in ("SUCCESS", "SKIPPED")})
    if failed:
        checks.append(dict(id="runs", what=f"{listed(failed)} ran again without an error.", day=day, jobs=failed))
    chain = [t for j in pkg.get("causal_chain", []) for t in b.jobs.get(j, {}).get("outputs", [])]
    repaired = [t for t in (pkg.get("repair") or {}).get("members") or [] if t in b.metrics]
    odd = [t for t in dict.fromkeys([*repaired, *chain]) if t not in reports and health.abnormal(b, t, day)]
    if odd:
        checks.append(dict(id="tables", what=f"{listed(odd)} look{'s' if len(odd) == 1 else ''} like earlier days again.", day=day, tables=odd))
    guilty, legitimate = [pkg.get("root"), *pkg.get("others_confirmed", [])], list((pkg.get("repair") or {}).get("legitimate") or {})
    edits = {f"change:{c['id']}": c for c in b.changes if c["kind"] == "sql" and c.get("before") and c.get("after") and c["target"] in b.sql}
    for cid in (c for c in guilty if c in edits):
        checks.append(dict(id=f"gone:{cid}", what=f"The query no longer holds {name(cid)}.", job=edits[cid]["target"], before=edits[cid]["before"], after=edits[cid]["after"]))
    for cid in (c for c in legitimate if c in edits):
        checks.append(dict(id=f"kept:{cid}", what=f"The legitimate {name(cid)} is still in the query.", job=edits[cid]["target"], before=edits[cid]["before"], after=edits[cid]["after"]))
    history = {d: v for d in sorted({d for t in reports for d in b.metrics.get(t) or {} if d < day})[-HISTORY:] for t in reports if (v := b.day_total(t, d)) is not None}
    if history:
        checks.append(dict(id="history", what=f"The {len(history)} days before {day} still show the numbers they showed.", tables=reports, values=history))
    return checks


def _compare_rows(b: Bundle, reference: Bundle, check: dict) -> tuple[str, str]:
    """Compare whole row multisets for the same day, preserving duplicates and nulls."""
    day = check["day"]
    if (b.path / "snapshot.duckdb").samefile(reference.path / "snapshot.duckdb"):
        return CANNOT_TELL, "The reference must be a separate export."
    for table in check["tables"]:
        if table not in b.tables() or table not in reference.tables():
            return CANNOT_TELL, f"Missing table {table} in one export."
        column = b.day_column(table, day)
        if not column or column != reference.day_column(table, day) or b.columns(table) != reference.columns(table):
            return CANNOT_TELL, f"Cannot align columns of {table}."
        sql = f"SELECT * FROM {quoted(table)} WHERE {day_of(column)} = ? ORDER BY ALL"
        with b.con() as left, reference.con() as right:
            left.execute(sql, [day])
            right.execute(sql, [day])
            count = 0
            while True:
                a, z = left.fetchmany(1024), right.fetchmany(1024)
                if a != z:
                    return FAIL, f"Rows of {table} differ from the independent export."
                if not a:
                    break
                count += len(a)
            if not count:
                return CANNOT_TELL, f"No rows for {table} on the specified day."
    return PASS, "All checked rows match the operator-supplied reference export."


def verify(after: str | Path, checks: list[dict], *, reference: str | Path | None = None) -> dict:
    """Run the planned checks on the export taken after the fix."""
    with Bundle(after) as b, (Bundle(reference) if reference else nullcontext()) as ref:
        results = []
        for check in checks:
            result, why = _CHECKS[check["id"].split(":")[0]](b, check)
            if check["id"] == "tables" and ref is not None and result != FAIL:
                if not b.has_snapshot or not ref.has_snapshot or ref.alert["day"] != check["day"] or b.alert["day"] != check["day"]:
                    result, why = CANNOT_TELL, "Both snapshots must cover the planned business day."
                else:
                    result, why = _compare_rows(b, ref, check)
            results.append(dict(id=check["id"], what=check["what"], result=result, why=why))
    failed = [r["id"] for r in results if r["result"] == FAIL]
    decided = next((r["result"] for r in results if r["id"] == "total"), CANNOT_TELL)
    status = NOT_FIXED if failed else FIXED if decided == PASS and all(r["result"] == PASS for r in results) else OPEN
    return dict(status=status, failed=failed, checks=results)


def _published(b: Bundle, tables: list[str], day: str) -> float | None:
    return next((v for t in tables if (v := b.day_total(t, day)) is not None), None)


def _total(b: Bundle, c: dict) -> tuple[str, str]:
    value = _published(b, c["tables"], c["day"])
    if value is None:
        return CANNOT_TELL, "the export holds no number for the day"
    return PASS if near(value, c["value"], c.get("within", SHARE)) else FAIL, f"the report now shows {num(value)}"


def _runs(b: Bundle, c: dict) -> tuple[str, str]:
    last = {r["job"]: r for r in sorted((r for r in b.runs if r["day"] == c["day"]), key=lambda r: r["start"])}
    still = [f"{j}: {last[j]['status']}" if j in last else f"{j}: no run" for j in c["jobs"] if j not in last or last[j]["status"] != "SUCCESS"]
    return (FAIL, "; ".join(still)) if still else (PASS, "the last run of each succeeded")


def _tables(b: Bundle, c: dict) -> tuple[str, str]:
    states = {t: health.abnormal(b, t, c["day"]) for t in c["tables"]}
    if bad := [f"{t}: {why}" for t, why in states.items() if why]:
        return FAIL, "; ".join(bad)
    pending = [t for t, why in states.items() if why is None]
    if pending:
        missing = [t for t in pending if not (b.metrics.get(t) or {}).get(c["day"])]
        uncertain = [t for t in pending if t not in missing]
        reasons = []
        if missing:
            reasons.append("no measurements for " + ", ".join(missing))
        if uncertain:
            reasons.append("measurements inconclusive for " + ", ".join(uncertain) + ". Check against more healthy days or a trusted source export.")
        return CANNOT_TELL, " ".join(reasons)
    return PASS, "inside their usual range"


def _gone(b: Bundle, c: dict) -> tuple[str, str]:
    if c["job"] not in b.sql:
        return CANNOT_TELL, "the export holds no query for the job"
    held = same_meaning(b.sql[c["job"]], c["after"]) or (not same_meaning(b.sql[c["job"]], c["before"]) and undo_edit(b.sql[c["job"]], c["before"], c["after"]) is not None)
    return (FAIL, "the edit is still there") if held else (PASS, "the edit is gone")


def _kept(b: Bundle, c: dict) -> tuple[str, str]:
    outcome, _ = _gone(b, c)
    return {PASS: (FAIL, "the fix took this change out as well"), FAIL: (PASS, "still in place")}.get(outcome, (CANNOT_TELL, "the export holds no query for the job"))


def _history(b: Bundle, c: dict) -> tuple[str, str]:
    now = {d: _published(b, c["tables"], d) for d in c["values"]}
    if moved := [f"{d}: {num(v)} before, {num(now[d])} now" for d, v in c["values"].items() if now[d] is not None and not near(now[d], v, 0.0005)]:
        return FAIL, "; ".join(moved)
    return (CANNOT_TELL, "some of these days are missing from the export") if None in now.values() else (PASS, "unchanged")


_CHECKS: dict[str, Callable[[Bundle, dict], tuple[str, str]]] = dict(total=_total, runs=_runs, tables=_tables, gone=_gone, kept=_kept, history=_history)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--package", type=Path, required=True, help="the approval package, or the Court's own package, with the planned checks")
    ap.add_argument("--after", type=Path, required=True, help="an evidence folder exported after the fix")
    ap.add_argument("--reference", type=Path, help="Optional independently validated same-day evidence folder for row comparison")
    a = ap.parse_args()
    package = json.loads(a.package.read_text(encoding="utf-8"))
    checks = (package.get("court") or package).get("verification") or []
    if not checks:
        raise SystemExit("the package holds no planned checks")
    report = verify(a.after, checks, reference=a.reference)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["status"] == FIXED else 1)


if __name__ == "__main__":
    main()

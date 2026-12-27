"""Round 3, examiner report 3, weakness 3: one recorded time must not clear a guilty change.

From warehouse incidents built on an unused seed, keeps those whose cause is a recorded change to a job that ran on the day, and writes:
  plain        as built
  late_record  the guilty change's recorded time moved to after that job's run, before the alert, as when a change is logged late
  late_edit    as built, plus an edit of the report's own query recorded after its run, whose undo gives the ledger's number; the exported query
               with the edit reproduces the published number, so the data says the edit was in place and its time is wrong
  late_fix     as built, plus a fix of the report's query made after its run (the exported query holds it); the query without it reproduces the
               published number, so the data says it was not in place: it must not be named
In every version the cause stays the same.

  python make_h11.py --incidents /tmp/dw9316 --out /tmp/h11cases
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--incidents", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--code", type=Path, default=Path(__file__).resolve().parents[2])
    x = a.parse_args()
    sys.path.insert(0, str(x.code))
    from secant_court.bundle import Bundle
    from secant_court.replay import final_job, run_sql
    shutil.rmtree(x.out, ignore_errors=True)
    x.out.mkdir(parents=True)
    naive = lambda s: datetime.fromisoformat(s).replace(tzinfo=None)
    made = 0
    for key in sorted(x.incidents.glob("*.key.json")):
        k = json.loads(key.read_text())
        cause = str(k.get("cause") or "")
        if not cause.startswith("change:"):
            continue
        folder = x.incidents / key.name.removesuffix(".key.json")
        alert = json.loads((folder / "alert.json").read_text())
        raw = json.loads((folder / "changes.json").read_text())
        changes = raw if isinstance(raw, list) else raw.get("changes", [])
        ch = next((c for c in changes if f"change:{c['id']}" == cause), None)
        if ch is None:
            continue
        with Bundle(folder) as b:
            runs = [r for r in b.runs if r["job"] == ch["target"] and r["day"] == alert["day"] and r.get("start") and r["start"] <= alert["fired_at"]]
            last = final_job(b)
            late_ok = bool(last and alert.get("expected") and alert.get("observed") and alert.get("kind") == "value_mismatch" and not any(c["target"] == last for c in changes))
            now = run_sql(b, b.sql[last], alert["day"])[0] if late_ok else None
            report_runs = [r for r in b.runs if r["job"] == last and r["day"] == alert["day"] and r.get("start") and r["start"] <= alert["fired_at"]] if late_ok else []
            sql = b.sql[last].strip().rstrip(";") if late_ok else ""
        if not runs:
            continue
        variants = {"plain": changes}
        run_at = naive(max(r["start"] for r in runs))
        moved = (run_at + (naive(alert["fired_at"]) - run_at) / 2).isoformat(timespec="seconds")
        variants["late_record"] = [dict(c, at=moved) if c is ch else c for c in changes]
        if now and report_runs and " AS " in sql:
            col = sql.split("AS ")[-1].split()[0].strip(",")
            r_at = naive(max(r["start"] for r in report_runs))
            late = dict(id="late-edit", at=(r_at + (naive(alert["fired_at"]) - r_at) / 2).isoformat(timespec="seconds"), kind="sql", target=last,
                        summary="Tidy the report query and drop the old currency factor", before=f"SELECT * REPLACE ({col} * {round(alert['expected'] / now, 6)} AS {col}) FROM ({sql}) AS t", after=sql)
            variants["late_edit"] = [*changes, late]
            fix = dict(late, id="late-fix", summary="Apply the currency factor in the report query", before=sql, after=late["before"])
            variants["late_fix"] = [*changes, fix]
        for tag, listed in variants.items():
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if tag == "late_fix":  # the export holds the query as it is now, with the fix made after the run
                sqls = json.loads((out / "sql.json").read_text())
                sqls[last] = fix["after"]
                (out / "sql.json").write_text(json.dumps(sqls, indent=1))
            (out / "changes.json").write_text(json.dumps(listed if isinstance(raw, list) else {**raw, "changes": listed}, indent=1))
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, accepted=[y for y in (k.get("accept") or [k.get("cause"), k.get("also"), *k.get("located", [])]) if y],
                                                               cause=cause, variant=tag, kind=k.get("class")), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

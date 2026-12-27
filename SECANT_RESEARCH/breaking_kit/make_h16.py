"""Examiner report 4, weakness 2: an edit made after the report ran must not be blamed when the data has been repaired since.

From warehouse incidents whose cause is not an edit of the report's query, writes:
  late_fix             an edit of the report's query recorded after its run (a factor applied); the data as it was. The query without the edit
                       gives the published number, so the data shows it was not in place.
  late_fix_repaired    the same edit, and the report's input rows for the day repaired after the run, so that the query without the edit now
                       gives the ledger's number. Neither version of the query gives the published number any more: the data cannot tell, and
                       undoing the edit seems to fix the number. The edit came after the run, so it is not the cause.
  repaired             the repair alone, no edit
The cause stays the one recorded in each incident. Wordings of the edit vary.

  python make_h16.py --incidents /tmp/dw9404 --out /tmp/h16cases
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

WORDS = ["Apply the regional tax factor in the billing report", "Convert billed totals to the reporting currency",
         "Include the service fee in the daily total", "Report gross amounts instead of net", "Scale totals by the new price index"]


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--incidents", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--code", type=Path, default=Path(__file__).resolve().parents[2])
    x = a.parse_args()
    sys.path.insert(0, str(x.code))
    import duckdb
    from secant_court.bundle import Bundle
    from secant_court.replay import final_job, run_sql
    shutil.rmtree(x.out, ignore_errors=True)
    x.out.mkdir(parents=True)
    naive = lambda s: datetime.fromisoformat(s).replace(tzinfo=None)
    made = 0
    for i, key in enumerate(sorted(x.incidents.glob("*.key.json"))):
        k = json.loads(key.read_text())
        cause = str(k.get("cause") or "")
        folder = x.incidents / key.name.removesuffix(".key.json")
        alert = json.loads((folder / "alert.json").read_text())
        if not cause or alert.get("kind") != "value_mismatch" or not alert.get("expected") or not alert.get("observed"):
            continue
        with Bundle(folder) as b:
            last = final_job(b)
            if not last or any(f"change:{c['id']}" == cause and c.get("target") == last for c in b.changes):
                continue
            sql = b.sql[last].strip().rstrip(";")
            now = run_sql(b, b.sql[last], alert["day"])[0]
            runs = [r for r in b.runs if r["job"] == last and r["day"] == alert["day"] and r.get("start") and r["start"] <= alert["fired_at"]]
        m, f = re.search(r"SUM\(s\.(\w+)", sql), re.search(r"FROM (\w+) s\b", sql)
        g = re.search(r"^SELECT s\.(\w+) AS", sql)
        if not (m and f and g and now and runs and " AS " in sql) or abs(now - alert["observed"]) > 0.01 * abs(alert["observed"]):
            continue
        col, table, daycol = m.group(1), f.group(1), g.group(1)
        out_col = sql.split("AS ")[-1].split()[0].strip(",")
        factor = 1.08 + 0.02 * (i % 5)
        r_at = naive(max(r["start"] for r in runs))
        at = (r_at + (naive(alert["fired_at"]) - r_at) / 2).isoformat(timespec="seconds")
        edit = dict(id="late-fix", at=at, kind="sql", target=last, summary=WORDS[i % len(WORDS)], before=sql,
                    after=f"SELECT * REPLACE ({out_col} * {factor} AS {out_col}) FROM ({sql}) AS t")
        for tag in ("late_fix", "late_fix_repaired", "repaired"):
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if tag != "repaired":
                raw = json.loads((out / "changes.json").read_text())
                listed = [*(raw if isinstance(raw, list) else raw.get("changes", [])), edit]
                (out / "changes.json").write_text(json.dumps(listed if isinstance(raw, list) else {**raw, "changes": listed}, indent=1))
                sqls = json.loads((out / "sql.json").read_text())
                sqls[last] = edit["after"]
                (out / "sql.json").write_text(json.dumps(sqls, indent=1))
            if tag != "late_fix":
                con = duckdb.connect(str(out / "snapshot.duckdb"))
                con.execute(f'UPDATE "{table}" SET "{col}" = "{col}" * ? WHERE CAST("{daycol}" AS VARCHAR) = ?', [alert["expected"] / now, alert["day"]])
                con.close()
                with Bundle(out) as b2:
                    fixed = run_sql(b2, sql, alert["day"])[0]
                if fixed is None or abs(fixed - alert["expected"]) > 0.01 * abs(alert["expected"]):
                    shutil.rmtree(out)
                    continue
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, accepted=[y for y in (k.get("accept") or [cause, k.get("also"), *k.get("located", [])]) if y],
                                                               cause=cause, variant=tag, kind=k.get("class")), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

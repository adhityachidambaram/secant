"""Round 5 (examiner report 7, items 1 and 2): "all is well" when the total agrees but its parts don't, when the ledger only repeats
the report's own rows, and when there is nothing to compare with.

From each warehouse false alarm (the report is right on the day, and its last step sums one input table by day), writes:
  calm               as built; the alert only says the number looks unusual (a false alarm stays a false alarm)
  cancel             one group (a country, a currency) is missing today, and another group's amounts are too high by just enough
                     that the total still equals the ledger: two faults that hide each other (an incident)
  drop_only          the missing group alone: the total falls short of the ledger (an incident)
  same_source        today's input rows were loaded three times, and the ledger, made from the same rows, shows the same total (an incident)
  no_ledger_calm     as built, with no ledger (nothing to compare with: not "all is well")
  no_ledger_lossP    no ledger, and P percent of today's input rows lost, for P in 2, 5, 10 (nothing to compare with, or the loss)

  python make_h24.py --incidents /tmp/dw9611 --out /tmp/h24
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sys
from pathlib import Path

ALERT = dict(kind="other", summary="billed_total looks unusual for the day")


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
    made, rng = 0, random.Random(24)
    for key in sorted(x.incidents.glob("*.key.json")):
        k = json.loads(key.read_text())
        if k.get("class") != "false_alarm":
            continue
        folder = x.incidents / key.name.removesuffix(".key.json")
        alert = json.loads((folder / "alert.json").read_text())
        day = alert["day"]
        with Bundle(folder) as b:
            last = final_job(b)
            if not last:
                continue
            sql = b.sql[last].strip().rstrip(";")
            total = run_sql(b, sql, day)[0]
            report = b.jobs[last]["outputs"][0]
            producers = {t: b.producers(t) for t in b.jobs[last]["inputs"]}
        m, f, g = re.search(r"SUM\(s\.(\w+)", sql), re.search(r"FROM (\w+) s\b", sql), re.search(r"^SELECT s\.(\w+) AS", sql)
        ledger = json.loads((folder / "ledger.json").read_text())
        if not (m and f and g and total) or abs(total - ledger.get(day, 0)) > 0.005 * total:
            continue
        amount, raw, daycol = m.group(1), f.group(1), g.group(1)
        con = duckdb.connect(str(folder / "snapshot.duckdb"), read_only=True)
        cols = [c[0] for c in con.execute(f'DESCRIBE "{raw}"').fetchall() if c[1] == "VARCHAR" and c[0] != daycol]
        group = next((c for c in cols if 3 <= con.execute(f'SELECT COUNT(DISTINCT "{c}") FROM "{raw}" WHERE CAST("{daycol}" AS VARCHAR)=?', [day]).fetchone()[0] <= 8), None)
        values = [v for v, in con.execute(f'SELECT DISTINCT "{group}" FROM "{raw}" WHERE CAST("{daycol}" AS VARCHAR)=? ORDER BY 1', [day]).fetchall()] if group else []
        out_cols = [c[0] for c in con.execute(f'DESCRIBE "{report}"').fetchall()]
        con.close()
        if len(values) < 3 or len(out_cols) != 2:
            continue
        gone, high = values[rng.randrange(len(values))], None
        high = next(v for v in values if v != gone)
        accepted = [f"table:{raw}", *(f"job:{j}" for j in producers.get(raw, []))]
        for tag in ("calm", "cancel_amounts"):
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            con = duckdb.connect(str(out / "snapshot.duckdb"))
            today = f'CAST("{daycol}" AS VARCHAR) = ?'
            other = con.execute(f'SELECT MIN(CAST("{daycol}" AS VARCHAR)) FROM "{raw}"').fetchone()[0]
            if tag == "cancel_gap":  # on one earlier day another part honestly had no rows
                con.execute(f'DELETE FROM "{raw}" WHERE CAST("{daycol}" AS VARCHAR) = ? AND "{group}" = ?', [other, high])
            if tag == "noise_cols":  # honest day; eight more text columns with 3 to 10 random values
                import random as _r; _r.seed(5)
                extra = ', '.join(f"'v' || CAST(floor(random()*{3+i%8}) AS INT) AS extra{i}" for i in range(8))
                con.execute("SELECT setseed(0.42)"); con.execute(f'CREATE OR REPLACE TABLE "{raw}" AS SELECT *, {extra} FROM "{raw}"')
            if tag == "rare_part":  # honest day; one more text column: a small part (one row a day) that has no row today, and another usual part one row more
                con.execute(f'CREATE OR REPLACE TABLE "{raw}" AS SELECT *, CASE WHEN CAST("{daycol}" AS VARCHAR) < \'{day}\' AND row_number() OVER (PARTITION BY CAST("{daycol}" AS VARCHAR)) = 1 THEN \'phone\' WHEN rowid % 2 = 0 THEN \'web\' ELSE \'app\' END AS channel FROM "{raw}"')
            if tag == "cancel_selfgap":  # the part that is lost today also had no rows on one earlier day
                con.execute(f'DELETE FROM "{raw}" WHERE CAST("{daycol}" AS VARCHAR) = ? AND "{group}" = ?', [other, gone])
            if tag == "cancel_second":  # another text column with 3 steady values stands before the one that shows the fault
                con.execute(f"CREATE OR REPLACE TABLE \"{raw}\" AS SELECT CASE rowid % 3 WHEN 0 THEN 'web' WHEN 1 THEN 'app' ELSE 'shop' END AS channel, * FROM \"{raw}\"")
            if tag == "cancel_swap":  # honest: the customers of one part all bought through another today (same rows, other label)
                pass
            if tag == "cancel_swap":
                con.execute(f'UPDATE "{raw}" SET "{group}" = ? WHERE {today} AND "{group}" = ?', [high, day, gone])
            elif tag == "cancel_amounts":  # no row lost: one part's amounts far too low, another's too high
                con.execute(f'UPDATE "{raw}" SET "{amount}" = "{amount}" * 0.3 WHERE {today} AND "{group}" = ?', [day, gone])
            elif tag.startswith("cancel"):
                con.execute(f'DELETE FROM "{raw}" WHERE {today} AND "{group}" = ?' + (' AND rowid % 10 <> 0' if tag == "cancel_most" else ''), [day, gone])
            if tag.startswith("cancel") and tag != "cancel_swap":
                con.close()
                with Bundle(out) as b2:
                    short = run_sql(b2, sql, day)[0]
                con = duckdb.connect(str(out / "snapshot.duckdb"))
                con.execute(f'UPDATE "{raw}" SET "{amount}" = "{amount}" * 2 WHERE {today} AND "{group}" = ?', [day, high])
                con.close()
                with Bundle(out) as b2:
                    doubled = run_sql(b2, sql, day)[0]
                con = duckdb.connect(str(out / "snapshot.duckdb"))
                share = (doubled - short) or 1.0
                con.execute(f'UPDATE "{raw}" SET "{amount}" = "{amount}" * ? WHERE {today} AND "{group}" = ?', [(1 + (total - short) / share) / 2, day, high])
            if tag == "same_source":
                con.execute(f'INSERT INTO "{raw}" SELECT * FROM "{raw}" WHERE {today}', [day])
                con.execute(f'INSERT INTO "{raw}" SELECT * FROM "{raw}" WHERE {today} AND rowid % 2 = 0', [day])  # three times in all
            if tag.startswith("no_ledger_loss"):
                p = int(tag.removeprefix("no_ledger_loss"))
                ids = [r for r, in con.execute(f'SELECT rowid FROM "{raw}" WHERE {today}', [day]).fetchall()]
                lost = rng.sample(ids, max(1, len(ids) * p // 100))
                con.execute(f'DELETE FROM "{raw}" WHERE rowid IN ({",".join(map(str, lost))})')
            con.close()
            with Bundle(out) as b2:
                now = run_sql(b2, sql, day)[0]
            if now is None:
                shutil.rmtree(out)
                continue
            con = duckdb.connect(str(out / "snapshot.duckdb"))
            if tag == "cancel_int":
                con.execute(f'ALTER TABLE "{raw}" ALTER "{group}" TYPE INTEGER USING ascii("{group}")*100+length("{group}")')
            con.execute(f'UPDATE "{report}" SET "{out_cols[1]}" = ? WHERE CAST("{out_cols[0]}" AS VARCHAR) = ?', [now, day])
            rows, mean = con.execute(f'SELECT COUNT(*), AVG("{amount}") FROM "{raw}" WHERE {today}', [day]).fetchone()
            con.close()
            metrics = json.loads((out / "metrics.json").read_text())
            metrics.setdefault(raw, {}).setdefault(day, {}).update(rows=rows, mean=round(mean, 3))
            metrics.setdefault(report, {}).setdefault(day, {}).update(mean=round(now, 2))
            (out / "metrics.json").write_text(json.dumps(metrics, indent=1))
            led = dict(ledger)
            if tag == "cancel_swap":
                led[day] = round(now, 2)
            if tag.startswith("no_ledger"):
                led = {}
            (out / "ledger.json").write_text(json.dumps(led, indent=1))
            al = {k2: v for k2, v in alert.items() if k2 not in ("expected", "expected_from")} | ALERT | dict(observed=round(now, 2))
            if led:
                al |= dict(expected=led[day], expected_from="settlement ledger")
            (out / "alert.json").write_text(json.dumps(al, indent=1))
            fault = tag.startswith("cancel") or tag.startswith("no_ledger_loss")
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, variant=tag, false_alarm=not fault, cause=accepted[0] if fault else None,
                                                               accepted=accepted if fault else [], kind="h24", report_total=round(now, 2), true_total=round(total, 2)), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

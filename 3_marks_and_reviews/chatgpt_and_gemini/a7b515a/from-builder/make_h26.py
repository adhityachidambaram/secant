"""Report 9, item 5: two faults that cancel, each in its own table.

From each warehouse false alarm (the report is right, and its last step sums one input table by day while it reads a second input table
that also holds a row per group and day, such as a surcharge or a rate), writes:
  cross_cancel   one group is missing today from the summed table, and the second table's number for another group is too high by just
                 enough that the total still equals the ledger (an incident with two faults, in two tables written by two jobs)
  cross_honest   the same group honestly sells nothing, and the second table's number for another group honestly moves by an amount that has
                 nothing to do with it; the ledger agrees with the new total (a false alarm)

  python make_h26.py --incidents /tmp/dw9651 --out /tmp/h26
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
    made, rng = 0, random.Random(26)

    def total_of(folder: Path, sql: str, day: str) -> float | None:
        with Bundle(folder) as b2:
            return run_sql(b2, sql, day)[0]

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
            inputs = list(b.jobs[last]["inputs"])
            producers = {t: b.producers(t) for t in inputs}
        m, f, g = re.search(r"SUM\(s\.(\w+)", sql), re.search(r"FROM (\w+) s\b", sql), re.search(r"^SELECT s\.(\w+) AS", sql)
        ledger = json.loads((folder / "ledger.json").read_text())
        if not (m and f and g and total) or abs(total - ledger.get(day, 0)) > 0.005 * total:
            continue
        raw, daycol = f.group(1), g.group(1)
        con = duckdb.connect(str(folder / "snapshot.duckdb"), read_only=True)
        cols = [c[0] for c in con.execute(f'DESCRIBE "{raw}"').fetchall() if c[1] == "VARCHAR" and c[0] != daycol]
        group = next((c for c in cols if 3 <= con.execute(f'SELECT COUNT(DISTINCT "{c}") FROM "{raw}" WHERE CAST("{daycol}" AS VARCHAR)=?', [day]).fetchone()[0] <= 8), None)
        second = None
        for t in inputs:
            if t == raw or not producers.get(t):
                continue
            tc = con.execute(f'DESCRIBE "{t}"').fetchall()
            names = {c[0]: c[1] for c in tc}
            if daycol in names and group in names and any(v == "DOUBLE" for v in names.values()) and re.search(rf"\b\w+\.(\w+)\b", sql):
                number = next(c for c, v in names.items() if v == "DOUBLE" and re.search(rf"\.{c}\b", sql))
                if con.execute(f'SELECT COUNT(*) FROM "{t}" WHERE CAST("{daycol}" AS VARCHAR)=?', [day]).fetchone()[0]:
                    second = (t, number)
                    break
        values = [v for v, in con.execute(f'SELECT DISTINCT "{group}" FROM "{raw}" WHERE CAST("{daycol}" AS VARCHAR)=? ORDER BY 1', [day]).fetchall()] if group else []
        out_cols = [c[0] for c in con.execute(f'DESCRIBE "{report}"').fetchall()]
        con.close()
        if not second or len(values) < 3 or len(out_cols) != 2:
            continue
        t2, number = second
        gone = values[rng.randrange(len(values))]
        high = next(v for v in values if v != gone)
        for tag in ("cross_cancel", "cross_honest"):
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            con = duckdb.connect(str(out / "snapshot.duckdb"))
            today = f'CAST("{daycol}" AS VARCHAR) = ?'
            con.execute(f'DELETE FROM "{raw}" WHERE {today} AND "{group}" = ?', [day, gone])
            base = con.execute(f'SELECT "{number}" FROM "{t2}" WHERE {today} AND "{group}" = ?', [day, high]).fetchone()
            con.close()
            short = total_of(out, sql, day)
            if base is None or short is None or short >= total:
                shutil.rmtree(out)
                continue

            def put(v: float) -> float | None:
                c2 = duckdb.connect(str(out / "snapshot.duckdb"))
                c2.execute(f'UPDATE "{t2}" SET "{number}" = ? WHERE {today} AND "{group}" = ?', [v, day, high])
                c2.close()
                return total_of(out, sql, day)

            lo, hi, v = base[0], None, base[0]
            if tag == "cross_cancel":  # raise the second table's number until the total is back where it was (it grows with the number)
                step = max(abs(lo), 1.0)
                while hi is None and step < 1e7:
                    if (put(lo + step) or 0) >= total:
                        hi = lo + step
                    step *= 2
                if hi is None:
                    shutil.rmtree(out)
                    continue
                for _ in range(40):
                    v = (lo + hi) / 2
                    lo, hi = (v, hi) if (put(v) or 0) < total else (lo, v)
                now = put(round(hi, 4))
            else:  # an honest move of the second table: a different size, nothing to do with the group that sold nothing
                now = put(round(base[0] * rng.choice([0.6, 0.75, 1.3, 1.5]) + rng.uniform(0, 1), 4))
            if now is None:
                shutil.rmtree(out)
                continue
            con = duckdb.connect(str(out / "snapshot.duckdb"))
            con.execute(f'UPDATE "{report}" SET "{out_cols[1]}" = ? WHERE CAST("{out_cols[0]}" AS VARCHAR) = ?', [now, day])
            rows, mean = con.execute(f'SELECT COUNT(*), AVG("{m.group(1)}") FROM "{raw}" WHERE {today}', [day]).fetchone()
            con.close()
            metrics = json.loads((out / "metrics.json").read_text())
            metrics.setdefault(raw, {}).setdefault(day, {}).update(rows=rows, mean=round(mean, 3))
            metrics.setdefault(report, {}).setdefault(day, {}).update(mean=round(now, 2))
            (out / "metrics.json").write_text(json.dumps(metrics, indent=1))
            led = dict(ledger, **{day: round(now, 2)})
            (out / "ledger.json").write_text(json.dumps(led, indent=1))
            al = {k2: v2 for k2, v2 in alert.items() if k2 not in ("expected", "expected_from")} | ALERT | dict(observed=round(now, 2), expected=led[day], expected_from="settlement ledger")
            (out / "alert.json").write_text(json.dumps(al, indent=1))
            fault = tag == "cross_cancel"
            both = [[f"table:{raw}", *(f"job:{j}" for j in producers[raw])], [f"table:{t2}", *(f"job:{j}" for j in producers[t2])]]
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, variant=tag, false_alarm=not fault, cause=both[0][0] if fault else None,
                                                               accepted=[*both[0], *both[1]] if fault else [], both=both if fault else None, kind="h26",
                                                               report_total=round(now, 2), true_total=round(total, 2)), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

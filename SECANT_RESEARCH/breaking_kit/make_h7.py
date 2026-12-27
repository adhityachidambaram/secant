"""Round 3, examiner weakness 2: "all is well" when nothing was compared.

From warehouse incidents built on an unused seed, keeps those judged against a ledger (broken days and false alarms alike) and writes each
twice:
  plain    as built
  renamed  the alert names its number's column by a name the report's table does not have, and the table's first number column is now a
           batch count, as when a report's column is renamed in one place and not the other. Nothing can be compared with the ledger.
A broken day stays broken; a false alarm stays a day nothing is wrong with, but in `renamed` no one can tell that from the evidence.

  python make_h7.py --incidents /tmp/dw9314 --out /tmp/h7cases
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import duckdb


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--incidents", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--code", type=Path, default=Path(__file__).resolve().parents[2])
    x = a.parse_args()
    sys.path.insert(0, str(x.code))
    from secant_court.bundle import Bundle
    from secant_court.replay import final_job
    shutil.rmtree(x.out, ignore_errors=True)
    x.out.mkdir(parents=True)
    made = 0
    for key in sorted(x.incidents.glob("*.key.json")):
        k = json.loads(key.read_text())
        folder = x.incidents / key.name.removesuffix(".key.json")
        alert = json.loads((folder / "alert.json").read_text())
        if not (folder / "ledger.json").exists() or "expected" not in alert:
            continue
        alarm = k.get("type") == "false_alarm" or k.get("false_alarm") is True
        if not alarm and not k.get("cause"):
            continue
        with Bundle(folder) as b:
            last = final_job(b)
            if last is None or len(b.jobs[last]["outputs"]) != 1:
                continue
            table = b.jobs[last]["outputs"][0]
            if table not in b.tables():
                continue
        for tag in ("plain", "renamed"):
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if tag == "renamed":
                with duckdb.connect(str(out / "snapshot.duckdb")) as c:
                    c.execute(f'CREATE TABLE "{table}__new" AS SELECT 1 AS batch, * FROM "{table}"')
                    c.execute(f'DROP TABLE "{table}"')
                    c.execute(f'ALTER TABLE "{table}__new" RENAME TO "{table}"')
                sql = json.loads((out / "sql.json").read_text())
                sql[last] = f"SELECT 1 AS batch, * FROM ({sql[last].strip().rstrip(';')}) AS report"
                (out / "sql.json").write_text(json.dumps(sql, indent=1))
                (out / "alert.json").write_text(json.dumps({**alert, "value_column": "billed_total_usd"}, indent=1))
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, accepted=[x for x in (k.get("accept") or [k.get("cause"), k.get("also"), *k.get("located", [])]) if x], cause=None if alarm else k["cause"], false_alarm=alarm, variant=tag, kind=k.get("class")), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

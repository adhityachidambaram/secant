"""Round 2, outside claim 2: a change made after the run that wrote the number cannot be its cause.

From warehouse incidents built on a seed never used before (`python -m bench.suite build`), keeps those with an independent ledger whose cause is
not an edit of the report's own query, and adds one edit of that query, recorded after its last run and before the alert. Undoing the edit gives
the ledger's number exactly, so a replay alone would believe it. The cause stays what it was.

  python make_h6.py --incidents /tmp/dw9313 --out /tmp/h6cases
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime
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
    made = 0
    for key in sorted(x.incidents.glob("*.key.json")):
        k = json.loads(key.read_text())
        cause = str(k.get("cause") or "")
        folder = x.incidents / key.name.removesuffix(".key.json")
        alert = json.loads((folder / "alert.json").read_text())
        if not cause or alert.get("kind") != "value_mismatch" or not alert.get("expected") or not alert.get("observed"):
            continue
        with Bundle(folder) as b:
            last = final_job(b)
            if last is None:
                continue
            ran = [r for r in b.runs if r["job"] == last and r["day"] == alert["day"] and r.get("start") and r["start"] <= alert["fired_at"]]
            changes_to_last = [c for c in b.changes if c["target"] == last]
            if not ran or changes_to_last or cause in {f"change:{c['id']}" for c in b.changes if c["target"] == last}:
                continue
            now, err = run_sql(b, b.sql[last], alert["day"])
            sql = b.sql[last].strip().rstrip(";")
        if err or not now:
            continue
        factor = round(alert["expected"] / now, 6)
        run_at = max(r["start"] for r in ran)
        naive = lambda s: datetime.fromisoformat(s).replace(tzinfo=None)
        at = naive(run_at) + (naive(alert["fired_at"]) - naive(run_at)) / 2
        cols = sql.split("AS ")[-1].split()[0].strip(",") if " AS " in sql else None
        if not cols:
            continue
        before = f"SELECT * REPLACE ({cols} * {factor} AS {cols}) FROM ({sql}) AS t"
        out = x.out / folder.name
        shutil.copytree(folder, out)
        changes = json.loads((out / "changes.json").read_text())
        late = dict(id="late-edit", at=at.isoformat(timespec="seconds"), kind="sql", target=last, summary="Tidy the report query and drop the old currency factor",
                    before=before, after=sql)
        (out / "changes.json").write_text(json.dumps([*changes, late] if isinstance(changes, list) else {**changes, "changes": [*changes.get("changes", []), late]}, indent=1))
        (out / "expected.json").write_text(json.dumps(dict(case=out.name, accepted=[x for x in (k.get("accept") or [k.get("cause"), k.get("also"), *k.get("located", [])]) if x], cause=cause, variant="late_edit", step=last, late_edit_at=late["at"], last_run=run_at), indent=1))
        made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

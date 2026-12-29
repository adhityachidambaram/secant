"""Round 2, weak spot 3: a step that cannot be run again on the copy must not clear the change before it.

Takes warehouse incidents built by `python -m bench.suite build` on a seed never used before, keeps those caused by a recorded change that has a
later step between it and the report, and writes each one three times:
  plain    as built
  dialect  that later step is written in another SQL dialect (a function the copy lacks); on the platform it gives the same rows
  user     that later step checks the database user; the copy happens to pass the check
  user_rows that later step keeps only the billing account's rows, as row-level security does; the copy runs as another user and sees none
The stored tables are untouched, as on the platform. The cause stays the same in all three.

  python make_h3.py --incidents /tmp/dw9311 --out /tmp/h3cases
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

WRAP = dict(dialect="SELECT * FROM ({sql}) AS step WHERE SAFE_DIVIDE(1, 1) = 1",
            user="SELECT * FROM ({sql}) AS step WHERE CURRENT_USER IS NOT NULL",
            user_rows="SELECT * FROM ({sql}) AS step WHERE CURRENT_USER = 'svc_billing'")


def later_steps(jobs: dict, sql: dict, start: str) -> list[str]:
    """Jobs with a query that read, directly or not, what `start` writes."""
    made = {t for t in jobs[start]["outputs"]}
    found, grew = [], True
    while grew:
        grew = False
        for j, m in jobs.items():
            if j not in found and j != start and made & set(m.get("inputs", [])):
                found.append(j)
                made |= set(m["outputs"])
                grew = True
    return [j for j in found if j in sql]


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
        cause = str(k.get("cause") or "")
        if not cause.startswith("change:"):
            continue
        folder = x.incidents / key.name.removesuffix(".key.json")
        jobs, sql = json.loads((folder / "jobs.json").read_text()), json.loads((folder / "sql.json").read_text())
        changes = json.loads((folder / "changes.json").read_text())
        ch = next((c for c in (changes if isinstance(changes, list) else changes.get("changes", [])) if c.get("id") == cause.removeprefix("change:")), None)
        if ch is None:
            continue
        start = ch["target"] if ch["target"] in jobs else next((j for j, m in jobs.items() if ch["target"] in m["outputs"]), None)
        if start is None:
            continue
        with Bundle(folder) as b:
            last = final_job(b)
            ancestors = b.ancestors(last) if last else set()
        between = [j for j in later_steps(jobs, sql, start) if j != last and j in ancestors]
        if not between:
            continue
        step = between[0]
        for tag in ("plain", *WRAP):
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if tag != "plain":
                body = sql[step].strip().rstrip(";")
                (out / "sql.json").write_text(json.dumps({**sql, step: WRAP[tag].format(sql=body)}, indent=1))
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, accepted=[x for x in (k.get("accept") or [k.get("cause"), k.get("also"), *k.get("located", [])]) if x], cause=cause, variant=tag, step=step, change_job=start, kind=k.get("class")), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

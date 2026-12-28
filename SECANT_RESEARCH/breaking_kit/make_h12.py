"""Round 3: the ledger is evidence too, and can be unfinished (examiner report 1, weakness 4).

From warehouse incidents built on an unused seed, writes:
  From each false alarm (the report is right on the day):
    unfinished_said      the report's number is right and stays; finance's ledger holds only part of the day; a finance log line says so,
                         in one of five wordings written before any run (two of them use none of the words Secant looks for)
    unfinished_history   the same ledger, with its own past days and no log line
    unfinished_both      both
  From each real fault (the report is wrong):
    plain                as built
    history              the ledger's own past days added
    fault_note           as built, plus a finance line that the ledger is not final (the report is still wrong: the note must not clear it)

  python make_h12.py --incidents /tmp/dw9401 --out /tmp/h12cases
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from pathlib import Path

SAID = ["finance ledger for {day} is still closing: 2 of 5 settlement batches not loaded",
        "Settlement totals are provisional until the month-end close finishes",
        "ledger export ran early; late card settlements arrive tomorrow",
        "accounting: books for {day} are not closed yet",
        "recon: finance totals incomplete, waiting on the bank file"]


WORK = ["skipped 2 input files that were still being written", "settlement batch read twice after a retry", "partition for the day dropped: schema mismatch",
        "loaded 3 of 5 files; the rest arrive late", "duplicate rows from the replayed queue were kept"]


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
    made, rng = 0, random.Random(12)
    for i, key in enumerate(sorted(x.incidents.glob("*.key.json"))):
        k = json.loads(key.read_text())
        folder = x.incidents / key.name.removesuffix(".key.json")
        alert = json.loads((folder / "alert.json").read_text())
        if alert.get("kind") != "value_mismatch" or not alert.get("expected"):
            continue
        day = alert["day"]
        with Bundle(folder) as b:
            last = final_job(b)
            if not last:
                continue
            past = sorted({r["day"] for r in b.runs if r["day"] < day})[-14:]
            history = {d: v for d in past if (v := run_sql(b, b.sql[last], d)[0]) is not None}
            right = run_sql(b, b.sql[last], day)[0]
        if len(history) < 3:
            continue
        logs = [json.loads(l) for l in (folder / "logs.jsonl").read_text().splitlines() if l.strip()]
        last_job = next(iter(json.loads((folder / "jobs.json").read_text())), "loader")
        work = lambda n: dict(ts=f"{day}T01:40:00", node=last_job, level="WARN", msg=WORK[n % len(WORK)])
        note = lambda n: dict(ts=f"{day}T02:05:00", node="finance_close", level="WARN", msg=SAID[n % len(SAID)].format(day=day))
        false = k.get("type") == "false_alarm"
        if false:
            if right is None:
                continue
            part = round(right * rng.uniform(0.55, 0.85), 2)
            clean_logs = [l for l in logs if "partial data" not in l["msg"] and "rerun complete" not in l["msg"]]
            runs = [r for r in json.loads((folder / "runs.json").read_text()) if r.get("note") != "late rerun"]
            base = dict(alert=dict(alert, observed=right, expected=part), runs=runs, ledger={day: part})
            variants = {"unfinished_said": dict(base, logs=[*clean_logs, note(i)]),
                        "unfinished_history": dict(base, logs=clean_logs, ledger={**history, day: part}),
                        "unfinished_both": dict(base, logs=[*clean_logs, note(i)], ledger={**history, day: part}),
                        # report 5: a job on the way to the report says work was left out or done twice; until that is explained, no reassurance
                        "work_left": dict(base, logs=[*clean_logs, note(i), work(i)], ledger={**history, day: part})}
        else:
            variants = {"plain": {}, "history": dict(ledger={**history, day: alert["expected"]}), "fault_note": dict(logs=[*logs, note(i)])}
            if right is not None:  # report 8: a real fault on a day when the ledger is also unfinished and a line says so (the ledger short of the report)
                low = round(right * rng.uniform(0.55, 0.85), 2)
                variants["fault_both"] = dict(logs=[*logs, note(i)], ledger={**history, day: low}, alert=dict(alert, expected=low))
        for tag, v in variants.items():
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if "alert" in v:
                (out / "alert.json").write_text(json.dumps(v["alert"], indent=1))
            if "runs" in v:
                (out / "runs.json").write_text(json.dumps(v["runs"], indent=1))
            if "ledger" in v:
                (out / "ledger.json").write_text(json.dumps(v["ledger"], indent=1))
            if "logs" in v:
                (out / "logs.jsonl").write_text("".join(json.dumps(l) + "\n" for l in v["logs"]))
            cause = k.get("cause")
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, false_alarm=false, cause=cause, variant=tag, kind=k.get("class"), wording=i % len(SAID) if false or tag == "fault_note" else None,
                                                               accepted=[y for y in (k.get("accept") or [cause, k.get("also"), *k.get("located", [])]) if y]), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

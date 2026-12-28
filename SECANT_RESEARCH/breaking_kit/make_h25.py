"""Report 9: a healthy warehouse day whose evidence is missing or broken must not be blamed on a job with certainty.

From each warehouse false alarm (the report is right), writes eight states:
  no_ledger, no_runs, no_logs, no_metrics, no_changes, no_queries   one file emptied
  broken_logs                                                      half the log lines cut off in the middle
  short_history                                                    only the day itself and the day before kept in metrics

  python make_h25.py --incidents /tmp/dw9637 --out /tmp/h25
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

EMPTY = dict(no_ledger=("ledger.json", "{}"), no_runs=("runs.json", "[]"), no_logs=("logs.jsonl", ""), no_metrics=("metrics.json", "{}"),
             no_changes=("changes.json", "[]"), no_queries=("sql.json", "{}"))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--incidents", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    x = a.parse_args()
    shutil.rmtree(x.out, ignore_errors=True)
    x.out.mkdir(parents=True)
    made = 0
    for key in sorted(x.incidents.glob("*.key.json")):
        if json.loads(key.read_text()).get("class") != "false_alarm":
            continue
        folder = x.incidents / key.name.removesuffix(".key.json")
        day = json.loads((folder / "alert.json").read_text())["day"]
        for tag in [*EMPTY, "broken_logs", "short_history"]:
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if tag in EMPTY:
                name, text = EMPTY[tag]
                (out / name).write_text(text)
            elif tag == "broken_logs":
                lines = (out / "logs.jsonl").read_text().splitlines()
                (out / "logs.jsonl").write_text("".join((l[: len(l) // 2] if i % 2 else l) + "\n" for i, l in enumerate(lines)))
            else:
                m = json.loads((out / "metrics.json").read_text())
                keep = sorted({d for t in m.values() for d in t if d <= day})[-2:]
                (out / "metrics.json").write_text(json.dumps({t: {d: v for d, v in days.items() if d in keep} for t, days in m.items()}))
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, variant=tag, false_alarm=True, cause=None, accepted=[], kind="h25")))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

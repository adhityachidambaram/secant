"""Round 3, examiner weakness 5: thin history makes Secant too sure.

From warehouse incidents built on an unused seed, writes each twice:
  plain  as built
  thin   every other earlier day is gone from the table statistics, the ledger and the run history, as when an export kept only some days
The cause stays the same. With fewer healthy days to judge by, an answer may still be right, but it should be less sure.

  python make_h8.py --incidents /tmp/dw9315 --out /tmp/h8cases
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


MIN_DAYS = 3  # the bench keeps only a few earlier days; halving three or four still leaves the alert day's neighbour


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--incidents", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--code", type=Path, default=None)  # not needed: the files are cut, nothing is replayed
    x = a.parse_args()
    shutil.rmtree(x.out, ignore_errors=True)
    x.out.mkdir(parents=True)
    made = 0
    for key in sorted(x.incidents.glob("*.key.json")):
        k = json.loads(key.read_text())
        folder = x.incidents / key.name.removesuffix(".key.json")
        alarm = k.get("type") == "false_alarm" or k.get("false_alarm") is True
        if not alarm and not k.get("cause"):
            continue
        if not (folder / "metrics.json").exists():
            continue
        day = json.loads((folder / "alert.json").read_text())["day"]
        metrics = json.loads((folder / "metrics.json").read_text())
        days = sorted({d for t in metrics.values() for d in t if d < day})
        if len(days) < MIN_DAYS:  # thin history is judged against a fuller one
            continue
        gone = set(days[-2::-2])  # every other earlier day, counting back from the day before the alert, which stays
        for tag in ("plain", "thin"):
            out = x.out / f"{folder.name}__{tag}"
            shutil.copytree(folder, out)
            if tag == "thin":
                (out / "metrics.json").write_text(json.dumps({t: {d: v for d, v in m.items() if d not in gone} for t, m in metrics.items()}, indent=1))
                if (out / "ledger.json").exists():
                    ledger = json.loads((out / "ledger.json").read_text())
                    (out / "ledger.json").write_text(json.dumps({d: v for d, v in ledger.items() if d not in gone}, indent=1))
                if (out / "runs.json").exists():
                    runs = json.loads((out / "runs.json").read_text())
                    (out / "runs.json").write_text(json.dumps([r for r in runs if r.get("day") not in gone], indent=1))
            (out / "expected.json").write_text(json.dumps(dict(case=out.name, accepted=[x for x in (k.get("accept") or [k.get("cause"), k.get("also"), *k.get("located", [])]) if x], cause=None if alarm else k["cause"], false_alarm=alarm, variant=tag, kind=k.get("class"),
                                                               days_before=len(days), days_gone=len(gone) if tag == "thin" else 0), indent=1))
            made += 1
    print(made, "cases in", x.out)


if __name__ == "__main__":
    main()

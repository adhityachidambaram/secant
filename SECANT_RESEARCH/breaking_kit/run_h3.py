"""Score make_h6.py (and make_h3.py)'s cases with one version of Secant.

  right            the recorded cause is named
  kept open        nothing named, and the cause was not cleared
  cause cleared    the cause was ruled out (the trap)
  unsure wrong     something else named, not at HIGH
  sure and wrong   something else named at HIGH

  python run_h3.py --code /path/to/secant --cases /tmp/h3cases --out results.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def one(job: tuple[str, str]) -> dict:
    code, case = job
    sys.path[:0] = [code]
    from secant_court import court
    if os.environ.get("SWITCH_OFF") == "run_time":  # judge the run-time rule alone: put back the old timing test
        from secant_court import trial
        trial.Trial._after_its_run = lambda self, s, fired: None
    if os.environ.get("SWITCH_OFF") == "ledger_doubt":
        from secant_court import observe
        observe.LEDGER_DOUBT = False
    e = json.loads((Path(case) / "expected.json").read_text())
    try:
        a = court.investigate(case)
    except Exception as why:
        return dict(e, result="crashed", error=f"{type(why).__name__}: {why}"[:200])
    root, band = a.get("root"), str(a.get("band") or "").upper()
    if e.get("variant") == "renamed" and a.get("verdict") == "FALSE_ALARM":  # nothing could be compared, yet all is said to be well
        return dict(e, result="false comfort", named=root, band=band)
    if not e.get("false_alarm") and a.get("verdict") == "FALSE_ALARM":  # a fault, closed as "all is well"
        return dict(e, result="false comfort", named=root, band=band, verdict=a.get("verdict"), outcome=a.get("outcome"))
    if e.get("false_alarm"):
        no_ledger = not json.loads((Path(case) / "ledger.json").read_text() or "{}") if (Path(case) / "ledger.json").exists() else True
        compared = a.get("outcome") == "NOTHING_TO_COMPARE" and no_ledger  # report 7: with no ledger, "nothing to compare with" is the fair answer
        result = "right" if a.get("verdict") == "FALSE_ALARM" or compared else ("kept open" if not root or a.get("verdict") not in ("LIKELY_CAUSE", "ROOT_CAUSE") else
                                                                    "sure and wrong" if band in ("MEDIUM", "HIGH") else "unsure wrong")
        return dict(e, result=result, named=root, band=band, verdict=a.get("verdict"), outcome=a.get("outcome"))
    verdict = ((a.get("suspects") or {}).get(e["cause"]) or {}).get("verdict")
    if root and root in (e.get("accepted") or [e["cause"]]):  # the cause, or another answer the incident's own key accepts
        result = "right"
    elif root and a.get("verdict") in ("LIKELY_CAUSE", "ROOT_CAUSE"):
        result = "sure and wrong" if band in ("MEDIUM", "HIGH") else "unsure wrong"
    else:
        result = "cause cleared" if verdict == "CLEARED" else "kept open"
    if result in ("unsure wrong", "sure and wrong") and verdict == "CLEARED":
        result += ", cause cleared"
    if root in ("change:late-edit", "change:late-fix"):
        result += ", late edit named"
    return dict(e, result=result, named=root, band=band, cause_verdict=verdict, verdict=a.get("verdict"), outcome=a.get("outcome"))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--code", required=True)
    a.add_argument("--cases", type=Path, required=True)
    a.add_argument("--out", type=Path, required=True)
    x = a.parse_args()
    cases = sorted(str(p) for p in x.cases.iterdir() if (p / "expected.json").exists())
    with ProcessPoolExecutor(int(os.environ.get("KIT_WORKERS", "4"))) as pool:
        rows = list(pool.map(one, [(x.code, c) for c in cases]))
    by = {}
    for r in rows:
        by.setdefault(r["variant"], Counter())[r["result"]] += 1
    x.out.write_text(json.dumps(dict(code=x.code, summary={k: dict(v) for k, v in by.items()}, cases=rows), indent=1))
    for k, v in sorted(by.items()):
        print(f"{k:8s} {sum(v.values()):3d} " + ", ".join(f"{n} {c}" for c, n in sorted(v.items())))


if __name__ == "__main__":
    main()

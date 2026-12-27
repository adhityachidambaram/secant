"""Run the kit with only some of round 1's changes switched on, to judge each change alone against the same starting point.

python SECANT_RESEARCH/breaking_kit/ablate.py --keep late_alert --cases round1/cases --out results.json
--keep takes any of: late_alert busy_day callee_behind pod_names logs_only second_cause, or none, or all.
Every change not kept is switched off by putting back what Secant did before it, in this process only; nothing in Secant is changed.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHANGES = ("late_alert", "busy_day", "callee_behind", "pod_names", "logs_only", "second_cause")


def switch_off(keep: set[str]) -> None:
    from ingest.anything import assemble, spans
    from secant_court import where
    if "late_alert" not in keep:
        assemble._Reading._earlier = lambda self, alert, readings, began: None
    if "busy_day" not in keep:
        where._busy_day = lambda *a, **k: False
    if "callee_behind" not in keep:
        where._callee_behind = lambda *a, **k: None
    if "pod_names" not in keep:
        spans.as_services = lambda samples, services: (samples, {})
    if "logs_only" not in keep:
        assemble._Reading._about_services = lambda self, changes, rows: bool(self.found.spans or self.found.samples) and not (
            changes or rows or self.found.databases or self.found.tables or self.of.get("run") or self.commits)
    if "second_cause" not in keep:
        where._second_cause = lambda *a, **k: None


def one(job):
    code, case, keep = job
    sys.path[:0] = [code, str(HERE)]
    switch_off(set(keep))
    import run_kit
    return run_kit.one((code, case))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--keep", nargs="+", required=True)
    a.add_argument("--cases", default="cases")
    a.add_argument("--code", default=str(HERE.parents[1]))
    a.add_argument("--out", type=Path, required=True)
    x = a.parse_args()
    keep = set(CHANGES) if x.keep == ["all"] else set() if x.keep == ["none"] else set(x.keep)
    cases = sorted(str(c) for c in (HERE / x.cases).iterdir() if (c / "expected.json").exists())
    with ProcessPoolExecutor(int(os.environ.get("KIT_WORKERS", 3)), max_tasks_per_child=1) as pool:
        got = list(pool.map(one, [(x.code, c, sorted(keep)) for c in cases]))
    by = defaultdict(Counter)
    for r in got:
        by[r["gap"]][r["result"]] += 1
        by["ALL"][r["result"]] += 1
    x.out.write_text(json.dumps(dict(keep=sorted(keep), summary={g: dict(c) for g, c in sorted(by.items())}, cases=got), indent=1), encoding="utf-8")
    print(sorted(keep) or "none", dict(by["ALL"]))


if __name__ == "__main__":
    main()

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
ROUND2 = ("deploys_place", "change_cause", "pods_k8s", "second_place", "time_names")  # second_apart was tried and taken out (ROUND2_RESULT.md)  # round 2: find the place even with a deploy list; name a change made to it just before


def switch_off(keep: set[str], round_: int = 1) -> None:
    from ingest.anything import assemble, spans
    from secant_court import where
    if round_ == 2:  # round 1's kept changes stay on; only round 2's are switched
        if "deploys_place" not in keep:
            assemble._Reading._about_services = lambda self, changes, rows: bool(self.found.spans or self.found.samples) and not (
                changes or rows or self.found.databases or self.found.tables or self.of.get("run") or self.commits)
            where.only_telemetry = lambda case: (case.b.telemetry is not None or bool(case.b.logs) or bool(case.b.spans)) and not (case.b.runs or case.b.changes or case.b.has_snapshot)
            from secant_court import court
            court.only_telemetry = where.only_telemetry
        if "change_cause" not in keep:
            where.TRIGGER = -1
        if "second_place" not in keep:
            where.SECOND_FROM_PLACES = False
        if "time_names" not in keep:
            where.TIME_NAMES = False
        if "pods_k8s" not in keep:  # round 1's rule: a pod is renamed only when the requests name its service
            def old_rule(names, services):
                return {n: m.group(1) for n in set(names) - services if (m := spans._POD.match(n)) and m.group(1) in services}
            spans.pod_names = old_rule
        return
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
    code, case, keep, round_ = job
    sys.path[:0] = [code, str(HERE)]
    switch_off(set(keep), round_)
    import run_kit
    return run_kit.one((code, case))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--keep", nargs="+", required=True)
    a.add_argument("--cases", default="cases")
    a.add_argument("--code", default=str(HERE.parents[1]))
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--round", type=int, default=1)
    x = a.parse_args()
    names = ROUND2 if x.round == 2 else CHANGES
    keep = set(names) if x.keep == ["all"] else set() if x.keep == ["none"] else set(x.keep)
    cases = sorted(str(c) for c in (HERE / x.cases).iterdir() if (c / "expected.json").exists())
    with ProcessPoolExecutor(int(os.environ.get("KIT_WORKERS", 3)), max_tasks_per_child=1) as pool:
        got = list(pool.map(one, [(x.code, c, sorted(keep), x.round) for c in cases]))
    sys.path.insert(0, str(HERE))
    import run_kit
    summary = run_kit.summarize(got)
    x.out.write_text(json.dumps(dict(keep=sorted(keep), summary=summary, cases=got), indent=1), encoding="utf-8")
    print(sorted(keep) or "none")
    for g, s in summary.items():
        if g.startswith("ALL"):
            print(f"  {g:28s} {s}")


if __name__ == "__main__":
    main()

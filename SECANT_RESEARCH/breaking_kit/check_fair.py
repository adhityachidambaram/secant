"""Before Secant runs: can each case be solved from its own evidence? A plain, separate check, written apart from Secant.

For a case that expects a service, the bundle must show that service clearly in at least one way after the fault began:
  - failures that start at it (in a failed request, its failing span is the last one to begin), at least 5, or
  - its own spans take at least 1.5 times as long as before, or
  - one of its metrics moves at least 4 standard deviations from before (with a floor under the spread, so a metric that was flat
    does not count every small change), or its metrics thin out or stop after the fault began (a stopped or crashing service), or
  - at least 3 new error lines of its own in the logs,
and in each way of looking it must be among the two strongest services.
Where none of these holds, the case is not fair as it stands: its expected answer becomes "can't tell" (naming the service without
certainty still passes), and the change is written into expected.json with the reason. Cases that already expect "can't tell" are kept.

python SECANT_RESEARCH/breaking_kit/check_fair.py [--cases cases]
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
POD = re.compile(r"-[0-9a-f]{6}-\d{5,}$|-[bcdfghjklmnpqrstvwxz2456789]{6,10}-[bcdfghjklmnpqrstvwxz2456789]{5}$")  # a pod's own suffix, in the kit's and in Kubernetes' style


def spans(case: Path) -> list[tuple]:
    f = case / "otlp_export.json"
    if not f.exists():
        return []
    out = []
    for rs in json.loads(f.read_text(encoding="utf-8"))["resourceSpans"]:
        name = rs["resource"]["attributes"][0]["value"]["stringValue"]
        for ss in rs["scopeSpans"]:
            for s in ss["spans"]:
                code = int(s["attributes"][0]["value"]["intValue"])
                out.append((s["traceId"], name, int(s["startTimeUnixNano"]) / 1e9, (int(s["endTimeUnixNano"]) - int(s["startTimeUnixNano"])) / 1e9, code))
    return out


def metrics(case: Path) -> dict:
    f = case / "metrics.prom"
    found = defaultdict(list)
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r'(\w+)\{(?:service|pod)="([^"]+)"[^}]*\} (\S+) (\d+)', line)
            if m:
                found[(POD.sub("", m[2]), m[1])].append((int(m[4]) / 1000, float(m[3])))
    return found


def logs(case: Path) -> list[dict]:
    f = case / "logs.jsonl"
    rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
    return [dict(x, service=POD.sub("", str(x.get("service")))) for x in rows]


FLOOR = (("err", 0.5), ("latency", 0.005), ("duration", 5.0), ("cpu", 0.01), ("mem", 1e6), ("memory", 1e6), ("work", 1.0), ("request", 1.0), ("conn", 1.0), ("pool", 1.0))


def top2(scores: dict, least: float) -> list:
    return [k for k in sorted(scores, key=scores.get, reverse=True)[:2] if scores[k] >= least]


def shows(case: Path, on: float) -> dict[str, list[str]]:
    """What a careful person would see for each service. A service counts if it is among the two strongest in a way of looking."""
    seen: dict[str, list[str]] = defaultdict(list)
    sp = spans(case)
    by = defaultdict(list)
    for s in sp:
        by[s[0]].append(s)
    starts = Counter()
    for t in by.values():
        failed = [s for s in t if s[4] >= 400 and s[2] >= on]
        if failed:
            starts[max(failed, key=lambda s: s[2])[1]] += 1
    for n in top2(dict(starts), 5):
        seen[n].append(f"{starts[n]} failed requests start failing there")
    grew = {}
    for name in {s[1] for s in sp}:
        a = [s[3] for s in sp if s[1] == name and s[2] < on]
        b = [s[3] for s in sp if s[1] == name and s[2] >= on]
        if len(a) >= 5 and len(b) >= 5:
            grew[name] = statistics.fmean(b) / max(statistics.fmean(a), 1e-6)
    for n in top2(grew, 1.5):
        seen[n].append(f"its spans take {grew[n]:.1f} times as long")
    per_metric: dict[str, dict] = defaultdict(dict)
    silent = []
    found = metrics(case)
    for (name, metric), points in found.items():
        a = [v for t, v in points if t < on]
        b = [v for t, v in points if t >= on]
        if len(a) >= 5 and len(b) >= 3:
            floor = next((f for key, f in FLOOR if key in metric), 0.0)
            sd = max(statistics.pstdev(a), 0.05 * abs(statistics.fmean(a)), floor, 1e-9)
            per_metric[metric][name] = abs(statistics.fmean(b) - statistics.fmean(a)) / sd
        if len(a) >= 5 and len(b) < 0.5 * len(a) * max(1, (max(t for t, _ in points) - on)) / max(on - min(t for t, _ in points), 1):
            silent.append(name)
    for metric, z in per_metric.items():
        for n in top2(z, 4):
            seen[n].append(f"{metric} moved {z[n]:.0f} standard deviations")
    names = {n for n, _ in found}
    for n in sorted(set(silent)):
        if sum(1 for (m, _), pts in found.items() if m == n) and n in names:
            seen[n].append("its metrics thin out or stop after the fault began")
    errs = Counter(x["service"] for x in logs(case) if x["level"] == "ERROR" and x["time"] >= on) - Counter(x["service"] for x in logs(case) if x["level"] == "ERROR" and x["time"] < on)
    for n in top2(dict(errs), 3):
        seen[n].append(f"{errs[n]} new error lines")
    return seen


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--cases", default="cases")
    x = a.parse_args()
    changed = 0
    for case in sorted((HERE / x.cases).iterdir()):
        f = case / "expected.json"
        exp = json.loads(f.read_text(encoding="utf-8"))
        rec = HERE / exp["recording"] if "/" in exp["recording"] else HERE / ("recordings" if case.name.startswith("live_") else "base") / exp["recording"]
        on = json.loads((rec / "truth.json").read_text(encoding="utf-8"))["fault_on"]
        e = exp["expect"]
        found = shows(case, on)
        exp["fair_check"] = dict(signs={k: v for k, v in found.items()})
        if not e["cant_tell"]:
            hit = [n for n in e["services"] if n in found]
            exp["fair_check"]["solvable"] = bool(hit)
            if not hit:
                exp["fair_check"]["changed"] = "the bundle shows none of the expected services clearly, so the right answer is that it can't tell; naming one without certainty still passes"
                exp["expect"] = dict(services=[], also_ok_services=e["services"] + e.get("also_ok_services", []), cant_tell=True, both=False)
                changed += 1
        f.write_text(json.dumps(exp, indent=1), encoding="utf-8")
    print("changed to can't tell:", changed)


if __name__ == "__main__":
    main()

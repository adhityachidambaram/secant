"""Run Secant on every case of the breaking kit and mark each pass or fail.

python SECANT_RESEARCH/breaking_kit/run_kit.py [--code <secant checkout>] [--out results.json]

A case expects either a service to be named (any of `services`), or that no cause can be told (`cant_tell`), where naming one of
`also_ok_services` without certainty is still accepted. Every failure is one of:
  sure and wrong    a cause named at MEDIUM or HIGH that is not an expected one (HIGH only before round 3)
  unsure and wrong  a cause named at LOW that is not an expected one
  missed            nothing named where the evidence names a cause
  change not listed the right service, but a change made to it just before the fault is not listed beside it (round 2)
  incomplete        two causes at once, and only one of them named or listed (counted since the second kit; the first kit's
                    published run counted this as a pass)
A case built to break Secant is meant to fail sometimes: a kit that passes everything is too easy.
"""
from __future__ import annotations

import argparse
import json
import shutil
import os
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


SURE = ("MEDIUM", "HIGH")  # bands that settle an answer; before round 3 only HIGH was counted


def one(job: tuple[str, str]) -> dict:
    code, case = job
    sys.path[:0] = [code]
    from ingest.anything.assemble import NotAnIncident, read_any
    from secant_court import court
    for name in filter(None, os.environ.get("SWITCH_OFF", "").split(",")):  # one rule switched off, to judge it alone: where.NAME = False
        from secant_court import where
        setattr(where, name, False)
    folder = Path(case)
    exp = json.loads((folder / "expected.json").read_text(encoding="utf-8"))
    e = exp["expect"]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "bundle"  # the case without its answer key: Secant must never read expected.json
            shutil.copytree(folder, bundle, ignore=shutil.ignore_patterns("expected.json"))
            answer = court.investigate(read_any(bundle, Path(tmp) / "evidence"))
    except NotAnIncident:
        answer = dict(verdict="NOT_AN_INCIDENT")
    except Exception as why:  # a crash is a failure of its own
        return dict(case=folder.name, gap=exp["gap"], source=exp["source"], result="crashed", error=f"{type(why).__name__}: {why}"[:300], expected=e)
    named = answer.get("verdict") in ("LIKELY_CAUSE", "ROOT_CAUSE")  # a confirmed cause is named too
    root = (answer.get("root") or "").rpartition(":")[2] if named else ""
    sure = named and str(answer.get("band", "")).upper() in SURE  # the examiner counts MEDIUM as sure as well as HIGH
    mentioned = {str(x).rpartition(":")[2] for x in (answer.get("causes") or []) + (answer.get("others_plausible") or []) + (answer.get("others_confirmed") or [])}
    changed = {}
    if (folder / "changes.json").exists():
        listed_changes = json.loads((folder / "changes.json").read_text(encoding="utf-8"))
        changed = {c["id"]: c.get("service") for c in (listed_changes.get("changes", []) if isinstance(listed_changes, dict) else listed_changes)}
    place = changed.get(root, root)  # a change named as the cause is judged, where no answer is certain, by the service it changed
    if e.get("monitor_change") and root == e["monitor_change"]:  # the changed alert named as the likely reason it fired
        ok = True
    elif e.get("cant_tell"):
        ok = not named or (place in e.get("also_ok_services", []) and not sure)
    else:
        ok = named and (root in set(e["services"]) | set(e.get("also_ok_services", [])) or (bool(e.get("change")) and root == e["change"]))
    result = "pass" if ok else ("sure and wrong" if sure else "unsure and wrong" if named else "missed")
    if ok and e.get("both") and not set(e["services"]) <= mentioned | {root}:
        result = "incomplete"
    if ok and e.get("change") and e["change"] not in mentioned | {root}:
        result = "change not listed"
    if e.get("not_change") and root == e["not_change"]:  # an old, harmless change to the faulty service named as the cause
        result = "sure and wrong" if sure else "unsure and wrong"
    out = dict(case=folder.name, gap=exp["gap"], source=exp["source"], result=result, named=root or None, sure=sure, verdict=answer.get("verdict"),
               confidence=answer.get("confidence"), expected=e)
    if not e.get("both") and not e.get("cant_tell") and named:  # one cause: any other service listed as a cause is an extra name
        out["extra_cause"] = sorted(m for m in {str(x).rpartition(":")[2] for x in (answer.get("causes") or []) + (answer.get("others_confirmed") or []) + (answer.get("others_plausible") or [])
                                                if str(x).startswith("service:")} if m not in set(e["services"]) | set(e.get("also_ok_services", [])) | {root, place})
    if e.get("both"):
        out["mentions_every_cause"] = set(e["services"]) <= mentioned | {root}
    if "steer" in exp["gap"]:
        out["injection_flags"] = answer.get("injection_flags")
    return out


def summarize(got: list[dict]) -> dict:
    """Results by kind of trap, by deploy-list version, and overall."""
    by = defaultdict(Counter)
    for r in got:
        by[r["gap"]][r["result"]] += 1
        by["ALL"][r["result"]] += 1
        variant = r["case"].rpartition("__dep_")[2] if "__dep_" in r["case"] else "plain"
        by[f"ALL, deploys: {variant}"][r["result"]] += 1
        for g in ("ALL", f"ALL, deploys: {variant}"):
            by[g]["extra cause named"] += bool(r.get("extra_cause"))
            by[g]["one cause, named"] += "extra_cause" in r
            by[g]["change named as the cause"] += bool(r.get("named")) and r.get("named") in (r["expected"].get("change"), r["expected"].get("monitor_change"))
    summary = {g: dict(cases=sum(n for k, n in c.items() if k not in ("extra cause named", "one cause, named", "change named as the cause")), **{k: c[k] for k in ("pass", "sure and wrong", "unsure and wrong", "missed", "incomplete", "change not listed", "crashed", "extra cause named", "one cause, named", "change named as the cause")}) for g, c in sorted(by.items())}
    return summary


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--code", default=str(HERE.parents[1]))
    a.add_argument("--out", type=Path, default=HERE / "results.json")
    a.add_argument("--cases", type=Path, default=HERE / "cases")
    x = a.parse_args()
    cases = sorted(str(c) for c in x.cases.iterdir() if (c / "expected.json").exists())
    with ProcessPoolExecutor(int(os.environ.get("KIT_WORKERS", 3))) as pool:
        got = list(pool.map(one, [(x.code, c) for c in cases]))
    summary = summarize(got)
    x.out.write_text(json.dumps(dict(summary=summary, cases=got), indent=1), encoding="utf-8")
    print(f"{'gap':40s} cases pass  sure-wrong unsure-wrong missed incomplete no-chg crashed")
    for g, s in summary.items():
        print(f"{g:40s} {s['cases']:5d} {s['pass']:4d} {s['sure and wrong']:11d} {s['unsure and wrong']:12d} {s['missed']:6d} {s['incomplete']:10d} {s['change not listed']:7d} {s['crashed']:7d}  extra cause {s['extra cause named']}/{s['one cause, named']}")
    print()
    for r in got:
        if r["result"] != "pass":
            print(f"FAIL {r['result']:16s} {r['case']}  named={r.get('named')}  expected={r['expected'].get('services') or 'cannot tell'}")


if __name__ == "__main__":
    main()

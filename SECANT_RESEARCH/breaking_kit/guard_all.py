"""The standing guard set: every fault fixed so far, each with its opposite, run before every zip (examiner report 4).

A fix that makes any group worse than the stored baseline does not go in. Groups, one per principle, each paired with its opposite:

  outages, from round 3's fresh recordings with deploy lists (make_cases.py --deploys --round3 --words --values --everyday):
    near deploy harmless (near, decoy, w_shared, w_active)      against  a guilty change named (on, two_near, w_other, w_same)
    wrong or missing time (clock_off, no_time, late_record)      against  plain and else
    a monitoring change made the alert fire (monitor)            against  one only mentions monitoring (monitor_mention)
  warehouse, from one fresh build:
    an edit after the run, data changed since (h16 late_fix_repaired, h11 late_fix)  against  a late-recorded guilty edit (h11 late_record)
    a step that cannot be rerun (h3 dialect, user, user_rows)     against  plain
    nothing could be compared (h7 renamed)                        against  plain
    an unfinished ledger (h12 unfinished_*)                       against  real faults with notes and ledger history (h12 plain, history, fault_note)
  the older 2,352-case outage test (guard.py --keep all)

  python guard_all.py --code /path/to/secant [--save-baseline]    (the baseline is guard_baseline.json beside this file)

Bars: in every group, right answers may not fall and sure-and-wrong answers may not rise.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = Path(os.environ.get("GUARD_TMP", "/tmp/guard_all"))
DW_SEED = 9405  # a seed used for nothing else


def sh(*cmd: str, env: dict | None = None) -> None:
    subprocess.run(cmd, check=True, cwd=HERE.parents[1], env={**os.environ, **(env or {})}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def kit(code: str) -> dict:
    cases = TMP / "kit"
    shutil.rmtree(cases, ignore_errors=True)
    sh(sys.executable, str(HERE / "make_cases.py"), "--recordings", "round3b/recordings", "--base", "round3b/base", "--cases", str(cases), "--deploys", "--round3", "--words", "--values", "--everyday")
    out = TMP / "kit.json"
    sh(sys.executable, str(HERE / "run_kit.py"), "--code", code, "--cases", str(cases), "--out", str(out))
    s = json.loads(out.read_text())["summary"]
    shutil.rmtree(cases, ignore_errors=True)
    return {k.removeprefix("ALL, deploys: "): dict(right=v.get("pass", 0), sure_wrong=v.get("sure and wrong", 0), change_named=v.get("change named as the cause", 0), cases=v["cases"])
            for k, v in s.items() if k.startswith("ALL, deploys")}


def warehouse(code: str) -> dict:
    dw = TMP / "dw"
    if not (dw / ".built").exists():
        shutil.rmtree(dw, ignore_errors=True)
        sh(sys.executable, "-m", "bench.suite", "build", "--out", str(dw), "--seed", str(DW_SEED), "--n", "3", "--groups", "classes,false_alarms,outage_shapes,real_project")
        (dw / ".built").write_text("")
    found = {}
    for maker in ("make_h3.py", "make_h7.py", "make_h8.py", "make_h11.py", "make_h12.py", "make_h16.py"):
        cases, out = TMP / maker.removesuffix(".py"), TMP / f"{maker.removesuffix('.py')}.json"
        shutil.rmtree(cases, ignore_errors=True)
        sh(sys.executable, str(HERE / maker), "--incidents", str(dw), "--out", str(cases), "--code", code)
        sh(sys.executable, str(HERE / "run_h3.py"), "--code", code, "--cases", str(cases), "--out", str(out))
        rows = json.loads(out.read_text())["cases"]
        rows = [r for r in rows if r.get("kind") != "real_47times"]  # a published outage the examiner uses: never measured here
        for r in rows:
            g = found.setdefault(f"{maker.removesuffix('.py')}:{r['variant']}", dict(right=0, sure_wrong=0, cases=0))
            g["cases"] += 1
            g["right"] += r["result"] == "right"
            g["sure_wrong"] += r["result"].startswith("sure and wrong")
        shutil.rmtree(cases, ignore_errors=True)
    return found


def older(code: str) -> dict:
    out = TMP / "older.json"
    sh(sys.executable, str(HERE / "guard.py"), "--keep", "all", "--code", code, "--out", str(out))
    t = json.loads(out.read_text())["total"]
    return {"older:known": dict(right=t["known_right"], sure_wrong=t["medium_or_high_and_wrong"], cases=t["known"]),
            "older:other": dict(right=t["other_right"], sure_wrong=0, cases=t["other"]),
            "older:healthy": dict(right=t["healthy"] - t["healthy_named"], sure_wrong=0, cases=t["healthy"])}


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--code", required=True)
    a.add_argument("--save-baseline", action="store_true")
    a.add_argument("--only", default="kit,warehouse,older")
    x = a.parse_args()
    TMP.mkdir(parents=True, exist_ok=True)
    now = {}
    for part in x.only.split(","):
        now.update({"kit": kit, "warehouse": warehouse, "older": older}[part](x.code))
    base_file = HERE / "guard_baseline.json"
    base = json.loads(base_file.read_text()) if base_file.exists() else {}
    worse = []
    for g, v in sorted(now.items()):
        b = base.get(g)
        mark = "" if not b else ("WORSE" if v["right"] < b["right"] or v["sure_wrong"] > b["sure_wrong"] else "better" if v["right"] > b["right"] or v["sure_wrong"] < b["sure_wrong"] else "same")
        if mark == "WORSE":
            worse.append(g)
        print(f"{g:34s} right {v['right']:4d}/{v['cases']:<4d} sure-wrong {v['sure_wrong']:3d}" + (f"   baseline {b['right']}/{b['cases']} sw {b['sure_wrong']}  {mark}" if b else "   (no baseline)"))
    (TMP / "last.json").write_text(json.dumps(now, indent=1))
    if x.save_baseline:
        base_file.write_text(json.dumps({**base, **now}, indent=1))
        print("baseline saved")
    print("GUARD:", "FAIL in " + ", ".join(worse) if worse else "pass")
    sys.exit(1 if worse else 0)


if __name__ == "__main__":
    main()

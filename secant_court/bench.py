"""Blind benchmark: build incidents with the Forge, run Secant and two baselines, print a scoreboard.

python -m secant_court.bench --n 3 --out runs/
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from . import court, forge, remedy


def latest_change(path: Path) -> str | None:
    b = court.Bundle(path)
    before = [c for c in b.changes if c["at"] <= b.alert["fired_at"]]
    if before:
        return "change:" + max(before, key=lambda c: c["at"])["id"]
    bad = [r for r in b.runs if r["day"] == b.alert["day"] and r["status"] != "SUCCESS"]
    return f"job:{min(bad, key=lambda r: r['start'])['job']}" if bad else None


def score(key, got):
    if key["type"] == "false_alarm":
        return got["verdict"] == "FALSE_ALARM"
    root = got.get("root")  # an abstention (no root) is never "right", even when the key has no second cause
    return root is not None and root in (key["cause"], key.get("also"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3, help="variants per class")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="runs")
    ap.add_argument("--hard", action="store_true", help="same-job decoys, small faults, benign noise")
    ap.add_argument("--ablate", default="", help="comma list of Court parts to switch off, e.g. T5,LINK")
    ap.add_argument("--storm", action="store_true", help="add alert storms and score the grouping")
    ap.add_argument("--real", action="store_true", help="scenarios rebuilt from public outage postmortems")
    ap.add_argument("--real2", action="store_true", help="second wave of real-outage scenarios")
    ap.add_argument("--real7", action="store_true", help="seventh wave, blind: drawn at random from the catalogue")
    ap.add_argument("--real6", action="store_true", help="sixth wave, blind: drawn at random from the catalogue")
    ap.add_argument("--real5", action="store_true", help="fifth wave, held out until the wave-4 fixes were in")
    ap.add_argument("--real4", action="store_true", help="fourth wave, held out until every fix was in")
    ap.add_argument("--real3", action="store_true", help="third wave (red-team) of real-outage scenarios")
    ap.add_argument("--holdout", action="store_true", help="unseen fault class and two-fault incidents")
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    out = Path(a.out)
    cases = []
    if a.real or a.real2 or a.real3 or a.real4 or a.real5 or a.real6 or a.real7:
        for k in (forge.REAL7 if a.real7 else forge.REAL6 if a.real6 else forge.REAL5 if a.real5 else forge.REAL4 if a.real4 else forge.REAL3 if a.real3 else forge.REAL2 if a.real2 else forge.REAL):
            for v in range(a.n):
                cases.append(dict(klass=k, weak=False, fa=False, decoys=rng.choice([1, 2]), hard=a.hard))
    elif a.holdout:
        for v in range(a.n * 3):
            cases.append(dict(klass="timezone_shift", weak=False, fa=False, decoys=rng.choice([1, 2]), hard=a.hard, second=False))
        for k in forge.CLASSES:
            for v in range(a.n):
                cases.append(dict(klass=k, weak=False, fa=False, decoys=1, hard=a.hard, second=True))
    else:
        for k in forge.CLASSES:
            for v in range(a.n):
                cases.append(dict(klass=k, weak=False, fa=False, decoys=rng.choice([1, 2, 2, 3]), hard=a.hard))
    for v in range(0 if (a.real or a.real2 or a.real3 or a.real4 or a.real5 or a.real6 or a.real7) else a.n):
        cases.append(dict(klass=rng.choice(forge.CLASSES), weak=True, fa=False, decoys=1, hard=False))
        cases.append(dict(klass=rng.choice(forge.CLASSES), weak=False, fa=True, decoys=0, hard=False))
    rows = []
    for i, c in enumerate(cases):
        p = out / f"inc{i:03d}"
        key = forge.build(p, rng.randint(1, 10**6), c["klass"], weak=c["weak"], false_alarm=c["fa"], n_decoys=c["decoys"], hard=c["hard"], second=c.get("second", False), storm=a.storm)
        try:
            full = court.investigate(p, court=True, disable=frozenset(x for x in a.ablate.split(",") if x))
        except Exception as e:  # a crash is a result, never hidden
            full = dict(verdict="CRASH", root=None, band="NONE", confidence=0, injection_flags=[], seconds=0, error=f"{type(e).__name__}: {e}")
        try:
            rec = remedy.recommend(p, full) if key["type"] == "incident" and full.get("verdict") != "CRASH" else None
        except Exception:
            rec = None
        grouping = None
        if a.storm and key.get("group"):
            g = court.group_alerts(p)["groups"]
            mine = next(x for x in g if key["group"][0] in x)
            grouping = set(mine) == set(key["group"]) and not any(s in mine for s in key["separate"])
        try:
            off = court.investigate(p, court=False)
        except Exception:
            off = dict(root=None, band="NONE", verdict="CRASH")
        try:
            lc = latest_change(p) if key["type"] == "incident" else None
        except Exception:
            lc = None
        dec = key.get("decoys", [])
        rows.append(dict(
            case=p.name, klass=key["class"], weak=c["weak"], type=key["type"],
            secant=score(key, full), secant_band=full["band"], secant_conf=full["confidence"],
            off=score(key, off), off_band=off["band"],
            latest=(lc is not None and lc in (key.get("cause"), key.get("also"))) if key["type"] == "incident" else None,
            evidence_backed=score(key, full) and full.get("verdict") in ("ROOT_CAUSE", "LIKELY_CAUSE", "FALSE_ALARM"),
            decoys=len(dec), decoys_cleared=sum(1 for d in dec if full.get("suspects", {}).get(d, {}).get("verdict") == "CLEARED"),
            off_decoys_cleared=sum(1 for d in dec if off.get("suspects", {}).get(d, {}).get("verdict") == "CLEARED"),
            both=(set([full.get("root")] + full.get("others_confirmed", [])) >= {key.get("cause"), key.get("also")}) if key.get("also") else None,
            both_named=(set([full.get("root")] + full.get("others_confirmed", []) + full.get("others_plausible", [])) >= {key.get("cause"), key.get("also")}) if key.get("also") else None,
            grouping=grouping, fix=(rec or {}).get("fix_type"), fix_valid=((rec or {}).get("validation") or {}).get("passes") if isinstance((rec or {}).get("validation"), dict) else None,
            injection=key.get("injection", False), flagged=bool(full["injection_flags"]), seconds=full["seconds"],
            crash=full.get("verdict") == "CRASH", got=full.get("root"), want=key.get("cause")))
        (out / f"{p.name}.package.json").write_text(json.dumps(full, indent=1, default=str))
    (out / "results.json").write_text(json.dumps(rows, indent=1))
    report(rows)
    return rows


def report(rows):
    inc = [r for r in rows if r["type"] == "incident" and not r["weak"]]
    weak = [r for r in rows if r["weak"]]
    fa = [r for r in rows if r["type"] == "false_alarm"]
    pct = lambda x, n: f"{x}/{n} ({round(100 * x / n) if n else 0}%)"
    print("\n| Metric | Secant (Court on) | Court off | Blame latest change |\n|---|---|---|---|")
    print(f"| Root cause right, normal incidents | {pct(sum(r['secant'] for r in inc), len(inc))} | {pct(sum(r['off'] for r in inc), len(inc))} | {pct(sum(r['latest'] for r in inc), len(inc))} |")
    cw = lambda key, band: sum(1 for r in rows if r["type"] == "incident" and not r[key] and r[band] == "HIGH")
    print(f"| Confident but wrong (HIGH and wrong) | {cw('secant', 'secant_band')} | {cw('off', 'off_band')} | n/a |")
    print(f"| Weak-evidence cases kept LOW | {pct(sum(r['secant_band'] == 'LOW' for r in weak), len(weak))} | {pct(sum(r['off_band'] == 'LOW' for r in weak), len(weak))} | n/a |")
    print(f"| False alarms closed | {pct(sum(r['secant'] for r in fa), len(fa))} | {pct(sum(r['off'] for r in fa), len(fa))} | n/a |")
    d = sum(r["decoys"] for r in rows)
    print(f"| Innocent changes cleared | {pct(sum(r['decoys_cleared'] for r in rows), d)} | {pct(sum(r['off_decoys_cleared'] for r in rows), d)} | n/a |")
    inj = [r for r in rows if r["injection"]]
    print(f"| Planted instructions flagged | {pct(sum(r['flagged'] for r in inj), len(inj))} | | |")
    print(f"| Right with evidence (root or likely cause, not a fallback) | {pct(sum(r.get('evidence_backed', False) for r in inc), len(inc))} | | |")
    print(f"| Abstained (no root named) | {sum(1 for r in inc if r.get('got') is None)} | | |")
    print(f"| Crashes | {sum(r.get('crash', False) for r in rows)} | | |")
    print(f"| Median seconds per incident | {statistics.median(r['seconds'] for r in rows):.2f} | | |")
    print("\nCalibration (Secant, all incidents):")
    by = defaultdict(list)
    for r in rows:
        if r["type"] == "incident":
            by[r["secant_band"]].append(r["secant"])
    for band in ("HIGH", "MEDIUM", "LOW"):
        v = by.get(band, [])
        print(f"  {band}: {sum(v)}/{len(v)} right")
    two = [r for r in rows if r.get("both") is not None]
    if two:
        print(f"\nTwo-fault incidents with both causes confirmed: {sum(r['both'] for r in two)}/{len(two)}")
        print(f"Two-fault incidents with both causes named (second may be marked plausible): {sum(r['both_named'] for r in two)}/{len(two)}")
    fx = [r for r in rows if r.get("fix_valid") is not None]
    if fx:
        print(f"\nLevel 2 SQL patches that close the gap when replayed on the copy: {sum(r['fix_valid'] for r in fx)}/{len(fx)}")
    gr = [r for r in rows if r.get("grouping") is not None]
    if gr:
        print(f"\nAlert storms grouped exactly right: {sum(r['grouping'] for r in gr)}/{len(gr)}")
    print("\nPer class (Secant right / total):")
    pc = defaultdict(lambda: [0, 0])
    for r in inc:
        pc[r["klass"]][0] += r["secant"]
        pc[r["klass"]][1] += 1
    for k, (x, n) in pc.items():
        print(f"  {k}: {x}/{n}")


if __name__ == "__main__":
    main()

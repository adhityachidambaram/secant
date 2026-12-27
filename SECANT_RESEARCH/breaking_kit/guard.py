"""The older opened tests (third to eighth, and the cloud seventh to ninth), with and without an alert, run with only some of round 1's
changes switched on: the guard that no change makes known kinds, healthy systems or sure-and-wrong answers worse.

python SECANT_RESEARCH/breaking_kit/guard.py --keep busy_day --out guard_busy_day.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "benchmarking")]
import ablate  # noqa: E402
import third_test as tt  # noqa: E402

TESTS = dict(third=(3000, 3999, tt.THIRD, ("disk_full", "one_at_a_time", "storm", "wrong_reply")), fourth=(4000, 4999, tt.FOURTH, ("hangs_some",)),
             fifth=(5000, 5999, tt.FIFTH, ()), sixth=(6000, 6999, tt.SIXTH, tt.FOURTH), seventh=(7000, 7999, tt.SEVENTH, tt.FOURTH),
             eighth=(8000, 8999, tt.EIGHTH, tt.SEVENTH), cloud_seventh=(17000, 17999, tt.SEVENTH, tt.FOURTH),
             cloud_eighth=(18000, 18999, tt.CLOUD_EIGHTH, tt.MISSED_EARLIER), cloud_ninth=(19000, 19999, tt.CLOUD_NINTH, tt.MISSED_EARLIER))


def one(job):
    code, folder, test, keep = job
    sys.path[:0] = [code]
    ablate.switch_off(set(keep))
    return tt._one((code, folder, test))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--keep", nargs="+", required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--code", default=None, help="another checkout to test (main, an earlier round); the kit stays this one")
    x = a.parse_args()
    keep = set(ablate.CHANGES) if x.keep == ["all"] else set() if x.keep == ["none"] else set(x.keep)
    code = x.code or str(HERE.parents[1])
    jobs = []
    for name, (first, last, new, studied) in TESTS.items():
        for alert in (True, False):
            test = dict(first=first, last=last, new=new, studied=studied, alert=alert)
            tt.TEST.update(test)
            jobs += [(code, f, dict(test, name=f"{name}{'' if alert else '_noalert'}"), sorted(keep)) for f in tt.recordings()]
    with ProcessPoolExecutor(int(os.environ.get("KIT_WORKERS", 3)), max_tasks_per_child=1) as pool:
        found = list(pool.map(one, [(c, f, {k: v for k, v in t.items() if k != "name"}, k) for c, f, t, k in jobs]))
    for (c, f, t, k), r in zip(jobs, found):
        r["test"] = t["name"]
    total = dict(known_right=sum(r["right"] for r in found if r["group"] == "A known kinds"), known=sum(r["group"] == "A known kinds" for r in found),
                 other_right=sum(r["right"] for r in found if r["group"] in ("C brand-new kinds", "kinds studied after an earlier test")),
                 other=sum(r["group"] in ("C brand-new kinds", "kinds studied after an earlier test") for r in found),
                 healthy_named=sum(r["named"] for r in found if r["group"] == "healthy"), healthy=sum(r["group"] == "healthy" for r in found),
                 sure_and_wrong=sum(r["sure"] and not r["right"] for r in found),
                 medium_or_high_and_wrong=sum(r["named"] and (r.get("confidence") or 0) >= 0.5 and not r["right"] for r in found),  # as the examiner counts sure
                 named_and_wrong=sum(r["named"] and not r["right"] for r in found if r["group"] != "healthy"))
    x.out.write_text(json.dumps(dict(keep=sorted(keep), total=total, cases=found), indent=1), encoding="utf-8")
    print(sorted(keep) or "none", total)


if __name__ == "__main__":
    main()

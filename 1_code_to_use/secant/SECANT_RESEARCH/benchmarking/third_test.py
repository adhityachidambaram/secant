"""Scores the third final test (seeds 3000 on). Run once, after SECANT_RESEARCH/third_test_plan.md was written and the recording made.

  product  --code <repo> [--test fourth|fifth|sixth] [--no-alert]   each recording as a raw bundle through read_any and investigate, with the code of <repo> (this one, or the one before the change)
  rows     --rows <file>   the learned ranking alone, from `train_ranker.py look --final` rows, for every strategy of the plan

python SECANT_RESEARCH/benchmarking/third_test.py product --code . --out SECANT_RESEARCH/reports/third_test_product_chosen.json"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SYSTEMS = HERE / "reconstructed_incidents/systems"
THIRD = ("hangs_some", "big_reply", "slow_writes", "flapping")
FOURTH = ("gc_pauses", "creeping_delay", "fan_out", "connection_churn")
FIFTH = ("warm_up", "slow_lookup", "bad_rows", "thread_leak")
SIXTH = ("cpu_steal", "pool_shrink", "tail_spikes", "log_spam")
SEVENTH = ("poison_item", "memory_spike", "disk_slow", "cache_stampede")
EIGHTH = ("slow_replica", "growing_scan", "deadlocks", "cut_answers")
CLOUD_EIGHTH = ("hot_key", "bloated_request", "oom_restart", "write_errors")  # the cloud session's eighth test, recorded as seeds 8000 to 8139 and kept as 18000 to 18139
CLOUD_NINTH = ("lock_convoy", "stale_config", "cert_errors", "queue_overflow")  # the cloud session's ninth test, recorded as seeds 9000 to 9139 and kept as 19000 to 19139
MISSED_EARLIER = ("fan_out", "connection_churn", "bad_rows", "cache_stampede")
TEST = dict(first=3000, last=3999, new=THIRD, studied=("disk_full", "one_at_a_time", "storm", "wrong_reply"), alert=True)
LEARNED = HERE.parent.parent / "rows7/own_learn_v2.json"  # learning rows with the 55 signs, from `train_ranker.py look --part own`
SEEN_IN_TEST_2 = ("disk_full", "one_at_a_time", "storm", "wrong_reply")


def group(truth: dict) -> str:
    return "healthy" if not truth["node"] else "C brand-new kinds" if truth["kind"] in TEST["new"] else "kinds studied after an earlier test" if truth["kind"] in TEST["studied"] else "A known kinds"


def recordings() -> list[Path]:
    return [f for f in sorted(SYSTEMS.iterdir()) if (f / "truth.json").exists() and TEST["first"] <= json.loads((f / "truth.json").read_text(encoding="utf-8"))["seed"] <= TEST["last"]]


def _one(job: tuple) -> dict:
    code, folder, test = job
    TEST.update(test)
    sys.path[:0] = [code, str(Path(code) / "SECANT_RESEARCH/ingestion")]
    import formats
    from ingest.anything.assemble import NotAnIncident, read_any
    from secant_court import court
    truth = json.loads((folder / "truth.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        made = formats.write_all(folder, Path(tmp) / "made")["otlp"]
        if not TEST["alert"]:
            (made / "alertmanager.json").unlink()
        try:
            answer = court.investigate(read_any(made, Path(tmp) / "evidence"))
        except NotAnIncident:  # the product says that nothing happened, so nobody is named
            answer = dict(verdict="NOT_AN_INCIDENT")
    root = (answer.get("root") or "").rpartition(":")[2]
    sure = answer.get("verdict") == "LIKELY_CAUSE" and str(answer.get("band", "")).upper() == "HIGH"
    return dict(case=folder.name, kind=truth["kind"], group=group(truth), right=bool(truth["node"]) and root in {truth["node"], *truth["also"]}, named=answer.get("verdict") == "LIKELY_CAUSE",
                root=root, verdict=answer.get("verdict"), confidence=answer.get("confidence"), sure=sure, engine=court.run_info()["code_config_sha256"])


def product(code: str, out: Path) -> None:
    with ProcessPoolExecutor(int(os.environ.get("SCORE_WORKERS", 3))) as pool:
        found = list(pool.map(_one, [(str(Path(code).resolve()), f, dict(TEST)) for f in recordings()]))
    engine = {f.pop("engine") for f in found}
    result = {}
    for g in ("A known kinds", "kinds studied after an earlier test", "C brand-new kinds", "healthy"):
        mine = [f for f in found if f["group"] == g]
        result[g] = dict(cases=len(mine), right=sum(f["right"] for f in mine), named_and_wrong=sum(f["named"] and not f["right"] for f in mine), nothing_named=sum(not f["named"] for f in mine),
                         sure=sum(f["sure"] for f in mine), sure_and_wrong=sum(f["sure"] and not f["right"] for f in mine))
    kinds = defaultdict(Counter)
    for f in found:
        kinds[f["kind"]].update(cases=1, right=f["right"], named_and_wrong=f["named"] and not f["right"])
    result["by kind"] = {k: dict(v) for k, v in sorted(kinds.items())}
    out.write_text(json.dumps(dict(engine=", ".join(sorted(engine)), result=result, cases=found), indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


def rows(file: Path, out: Path) -> None:
    sys.path[:0] = [str(HERE.parent), str(HERE / "benchmarking")]
    import numpy as np
    import train_ranker as tr
    from secant_court.signs import NAMES, weights
    from strategies import GUARDS, familiar_patterns, guard, nearest, reach_of
    every = [r for r in json.loads(file.read_text(encoding="utf-8")) if r["source"] == "systems" and r["has"] == "all"]
    test = [r for r in every if int(r["case"][1:5]) >= 3000]
    learned = [r for r in json.loads(LEARNED.read_text(encoding="utf-8")) if r["speaks"] and r["right"] and r["has"] == "all"]
    seen, cloud = familiar_patterns(learned), nearest(learned)
    reach = reach_of(cloud)
    shipped = np.array(weights())
    variants = {"without the new signs": shipped, "with the new signs": np.array([tr.STARTING.get(n, w) for n, w in zip(NAMES, shipped)])}
    result = {}
    for vname, w in variants.items():
        for gname in GUARDS:
            c = defaultdict(Counter)
            for r in test:
                names, belief = tr.ranked(r, w)
                truth = json.loads((SYSTEMS / r["case"] / "truth.json").read_text(encoding="utf-8"))
                g, right = group(truth), bool(r["right"]) and tr.place(names, r["right"]) == 1
                sure = guard(gname, r, names, belief, seen, cloud, reach) if gname != "as shipped" else tr.certain(r, names, belief, 0.94)
                c[g].update(cases=1, right=right, sure=sure, sure_and_wrong=sure and not right)
            result[f"{vname}, {gname}"] = {g: dict(v) for g, v in sorted(c.items())}
    out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    for k, v in result.items():
        print(k, json.dumps(v))


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("step", choices=("product", "rows"))
    ask.add_argument("--code", default=".")
    ask.add_argument("--rows", type=Path)
    ask.add_argument("--out", type=Path, required=True)
    ask.add_argument("--test", choices=("learning", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "cloud_seventh", "cloud_eighth", "cloud_ninth"), default="third")
    ask.add_argument("--no-alert", action="store_true", help="take the Alertmanager webhook out of every bundle")
    a = ask.parse_args()
    if a.test == "fourth":
        TEST.update(first=4000, last=4999, new=FOURTH, studied=("hangs_some",))
    if a.test == "fifth":
        TEST.update(first=5000, last=5999, new=FIFTH, studied=())
    if a.test == "learning":  # the recordings a change may be designed on: seeds below 2000
        TEST.update(first=0, last=1999, new=(), studied=())
    if a.test == "cloud_seventh":  # the cloud session's seventh test, recorded as seeds 7000 to 7139 and kept as 17000 to 17139
        TEST.update(first=17000, last=17999, new=SEVENTH, studied=FOURTH)
    if a.test == "cloud_eighth":
        TEST.update(first=18000, last=18999, new=CLOUD_EIGHTH, studied=MISSED_EARLIER)
    if a.test == "cloud_ninth":
        TEST.update(first=19000, last=19999, new=CLOUD_NINTH, studied=MISSED_EARLIER)
    if a.test == "eighth":
        TEST.update(first=8000, last=8999, new=EIGHTH, studied=SEVENTH)
    if a.test == "seventh":
        TEST.update(first=7000, last=7999, new=SEVENTH, studied=FOURTH)
    if a.test == "sixth":
        TEST.update(first=6000, last=6999, new=SIXTH, studied=FOURTH)
    TEST["alert"] = not a.no_alert
    product(a.code, a.out) if a.step == "product" else rows(a.rows, a.out)


if __name__ == "__main__":
    main()

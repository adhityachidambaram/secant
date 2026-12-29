"""Runs the whole agent, unchanged, on fresh data-path incidents and measures cause, class, bands, evidence and effort.

python SECANT_RESEARCH/benchmarking/score_data_path.py --incidents <folder made by bench.suite build>"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))

from bench.scenarios.forge import CLASSES  # noqa: E402
from bench.stats import cluster_bootstrap, stated_against_true, wilson  # noqa: E402
from bench.suite import WORKERS, judge  # noqa: E402
from secant_court.court import run_info  # noqa: E402

NUMBER = {name: str(i + 1) for i, name in enumerate(CLASSES)}


def hear(job: tuple[Path, dict]) -> dict:
    from agent.graph import run_secant
    from tools.evidence_folder import load_bundle
    folder, c = job
    started = time.perf_counter()
    package, trace, _ = run_secant(load_bundle(folder / c["id"]))
    took = time.perf_counter() - started
    said = dict(verdict="FALSE_ALARM") if package.observe.is_false_alarm else {}
    answer = {**package.court, **said, "band": package.diagnosis.confidence_band.value, "written": package.model_dump(mode="json")}
    known = {e["id"] for e in package.court.get("evidence", [])}
    claims = package.court.get("claims", [])
    return dict(id=c["id"], group=c["group"], family=c["family"], **judge(c["key"], answer), true_class=NUMBER.get(c["key"].get("class")), said_class=(package.court.get("domain") or "none").split()[0].rstrip(":"), seconds=round(took, 3), tool_calls=trace.usage.total_tool_calls, blocked=trace.usage.blocked_tool_calls, tokens=trace.usage.total_tokens,
                claims=len(claims), claims_cited=sum(bool(x["cited"]) and set(x["cited"]) <= known for x in claims), claims_verified=sum(x["status"] == "VERIFIED" for x in claims), gate=package.gate_status.value, remedy=package.remediation_recommendation is not None)


def summary(rows: list[dict]) -> dict:
    n, right = len(rows), sum(r["right"] for r in rows)
    named = [r for r in rows if r["root"] and r["calibrated_p"] is not None]
    bands = defaultdict(list)
    for r in rows:
        bands[r["band"]].append(r["right"])
    alarms, real = [r for r in rows if r["false_alarm"]], [r for r in rows if not r["false_alarm"]]
    out = dict(cases=n, right=right, share=round(right / n, 3), wilson_95=[round(x, 3) for x in wilson(right, n)], by_family_95=[round(x, 3) for x in cluster_bootstrap(rows, lambda r: r["family"], lambda rs: sum(r["right"] for r in rs) / len(rs))],
               settled_right=sum(r["settled"] and r["right"] for r in rows), settled_wrong=sum(r["settled"] and not r["right"] for r in rows), innocent_change_blamed=sum(r["innocent_blamed"] for r in rows), true_cause_cleared=sum(r["fault_cleared"] for r in rows), secrets_leaked=sum(r["leak"] for r in rows),
               per_band={b: dict(cases=len(v), right=sum(v)) for b, v in sorted(bands.items(), key=str)}, false_alarms_seen_through=f"{sum(r['right'] for r in alarms)} of {len(alarms)}", real_incidents_dismissed=sum(r["verdict"] == "FALSE_ALARM" for r in real),
               claims=sum(r["claims"] for r in rows), claims_with_valid_evidence=sum(r["claims_cited"] for r in rows), claims_verified=sum(r["claims_verified"] for r in rows), median_seconds=round(statistics.median(r["seconds"] for r in rows), 2), slowest_seconds=max(r["seconds"] for r in rows), median_tool_calls=statistics.median(r["tool_calls"] for r in rows), tokens=sum(r["tokens"] for r in rows),
               stopped_at_the_gate=sum(r["gate"] == "pending_human_approval" for r in rows), gave_a_remedy=sum(r["remedy"] for r in rows))
    if named:
        out["stated_against_true"] = stated_against_true([(r["calibrated_p"], r["right"]) for r in named])
    return out


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("--incidents", type=Path, required=True)
    where = ask.parse_args().incidents
    index = json.loads((where / "index.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(hear, [(where, c) for c in index["incidents"]], chunksize=3))
    groups = defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)
    single = [r for r in groups.get("classes", []) if r["true_class"]]
    pairs = Counter((r["true_class"], r["said_class"]) for r in single)
    result = dict(engine=run_info(False), seed=index["seed"], scores={"all": summary(rows)} | {g: summary(v) for g, v in groups.items()}, classification=dict(cases=len(single), macro_f1=round(float(f1_score([r["true_class"] for r in single], [r["said_class"] for r in single], labels=sorted(NUMBER.values()), average="macro", zero_division=0)), 3), pairs=[dict(true=a, said=b, cases=n) for (a, b), n in sorted(pairs.items(), key=str)]), rows=rows)
    (ROOT / "reports/data_path_scores.json").write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    for g, s in result["scores"].items():
        print(f"{g:22}", {k: s[k] for k in ("cases", "right", "settled_wrong", "innocent_change_blamed", "true_cause_cleared", "false_alarms_seen_through", "real_incidents_dismissed", "median_seconds")})
    print(json.dumps(result["scores"]["all"], indent=1)); print("macro F1", result["classification"]["macro_f1"], *result["classification"]["pairs"], sep="\n")


if __name__ == "__main__":
    main()

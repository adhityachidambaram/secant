"""Blind test on real fault experiments: which service does Secant name, how soon does it see the fault, and does it stay quiet on healthy data?

Parts RE2-OB, RE2-TT and RE3 of RCAEval (Pham et al., CC BY 4.0) were never used while the rule in secant_court/telemetry.py was written. The
rule is imported as it stands. For the healthy test only readings from before the injection are used, cut in the middle: nothing happened there,
so every service with a clear rise is a false alarm.

python SECANT_RESEARCH/benchmarking/score_service_faults.py"""
from __future__ import annotations

import json
import statistics
import sys
from bisect import bisect_left
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent))

from bench.rcaeval import as_published, cases, load  # noqa: E402
from bench.stats import cluster_bootstrap, mcnemar, wilson  # noqa: E402
from bench.suite import WORKERS  # noqa: E402
from secant_court.court import run_info  # noqa: E402
from secant_court.telemetry import CLEAR_RISE, Telemetry, baro, levels, order  # noqa: E402

DATA = ROOT / "raw_datasets/benchmarks/rcaeval_hf"
KINDS = dict(cpu="resource", mem="resource", disk="resource", socket="resource", delay="network", loss="network")


def judge(case: tuple[Path, str, str]) -> dict:
    folder, service, fault = case
    readings, since = load(folder)
    moves = levels(readings, since)
    ranked = order(moves)
    names, published = [r.node for r in ranked], baro(as_published(readings, since), since)
    started = [m.since for found in moves.values() for m in found if m.since is not None]
    place = lambda found: found.index(service) + 1 if service in found else None
    cut = bisect_left(readings.times, since)
    calm = Telemetry(readings.times[:cut], {k: v[:cut] for k, v in readings.series.items()})
    quiet = order(levels(calm, calm.times[cut // 2])) if cut >= 40 else []
    return dict(suite=folder.name.split("_")[0], case=folder.name, service=service, fault=fault, services=len(names), secant=place(names), baro=place(published), clear=bool(ranked and ranked[0].rise >= CLEAR_RISE),
                delay=min(started) - since if started else None, healthy_checked=bool(quiet), healthy_alarm=bool(quiet and quiet[0].rise >= CLEAR_RISE))


def scores(rows: list[dict]) -> dict:
    n, out = len(rows), {}
    for method in ("secant", "baro"):
        hits = [sum((r[method] or 99) <= k for r in rows) for k in range(1, 6)]
        out[method] = dict(top1=round(hits[0] / n, 3), top3=round(hits[2] / n, 3), top5=round(hits[4] / n, 3), avg5=round(sum(hits) / 5 / n, 3), top1_95=[round(x, 3) for x in wilson(hits[0], n)],
                           top1_95_by_setting=[round(x, 3) for x in cluster_bootstrap(rows, lambda r: f"{r['suite']}/{r['service']}/{r['fault']}", lambda found: sum(r[method] == 1 for r in found) / len(found))])
    first = {m: [r[m] == 1 for r in rows] for m in ("secant", "baro")}
    a, b = (sum(x and not y for x, y in zip(first[p], first[q])) for p, q in (("secant", "baro"), ("baro", "secant")))
    seen, healthy = [r["delay"] for r in rows if r["delay"] is not None], [r for r in rows if r["healthy_checked"]]
    chance = sum(1 / r["services"] for r in rows if r["services"]) / n
    clear = [r for r in rows if r["clear"]]
    return dict(cases=n, **out, chance_top1=round(chance, 3), only_secant=a, only_baro=b, p_exact_mcnemar=round(mcnemar(b, a), 6), saw_a_change=len(seen), median_delay_seconds=statistics.median(seen) if seen else None,
                clear_rise=dict(cases=len(clear), top1=round(sum(r["secant"] == 1 for r in clear) / len(clear), 3) if clear else None), healthy_windows=len(healthy), healthy_false_alarms=sum(r["healthy_alarm"] for r in healthy))


def main() -> None:
    found = [c for c in cases(DATA) if c[0].name.split("_")[0] in ("re2ob", "re2tt", "re3ob", "re3ss", "re3tt")]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(judge, found, chunksize=2))
    groups = defaultdict(list)
    for r in rows:
        kind = KINDS.get(r["fault"], "code")
        for g in ("all", r["suite"], f"kind:{kind}", f"{r['suite']}:{r['fault']}"):
            groups[g].append(r)
    result = dict(data="RCAEval RE2-OB, RE2-TT, RE3-OB, RE3-SS, RE3-TT (metrics only)", source="https://huggingface.co/datasets/phamquiluan/RCAEval, the authors' mirror of https://zenodo.org/records/14590730", evidence_level=4,
                  engine=run_info(False), scores={g: scores(v) for g, v in sorted(groups.items())}, rows=rows)
    (ROOT / "reports/service_faults_blind.json").write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
    for g, s in result["scores"].items():
        print(f"{g:16} n={s['cases']:3} secant {s['secant']['top1']:.3f}/{s['secant']['top3']:.3f}/{s['secant']['top5']:.3f} baro {s['baro']['top1']:.3f}/{s['baro']['top3']:.3f}/{s['baro']['top5']:.3f} chance {s['chance_top1']} delay {s['median_delay_seconds']} healthy {s['healthy_false_alarms']}/{s['healthy_windows']} p {s['p_exact_mcnemar']}")


if __name__ == "__main__":
    main()
